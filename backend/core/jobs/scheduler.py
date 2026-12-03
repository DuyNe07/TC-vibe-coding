"""The clock: finds the ``@scheduled`` use cases of every registered app and runs the ones that are due.

One background thread per server process (``start_scheduler``, only where ``APP_JOBS_ENABLED`` is true). Several
processes share the database: each run is taken with ``JobStore.claim``, so it happens exactly once per day, runner
and job. A run that fails is recorded and NOT repeated (a second try could send the same mail twice): an
administrator, or the user for their own job, runs it again by hand.
"""

import importlib
import threading
from collections.abc import Sequence
from datetime import datetime
from functools import cache

from backend.core.access import AccessManager
from backend.core.apps import registered_apps
from backend.core.base import BaseController, EmptyRequest
from backend.core.config import get_settings
from backend.core.current_user import CurrentUser, get_current_user, set_current_user
from backend.core.exceptions import AppError, ConflictError, PermissionDeniedError
from backend.core.gateway import gateway
from backend.core.jobs.schedule import local_now
from backend.core.jobs.store import APP_RUNNER, MANUAL_SLOT, Job, JobRun, JobStore, RunStatus
from backend.core.logger import get_logger

_logger = get_logger(__name__)
_lock = threading.Lock()
_started = False


@cache
def discover_jobs() -> tuple[Job, ...]:
    """Every ``@scheduled`` method of the controller each registered app exports (once per process)."""
    jobs: list[Job] = []
    for key in registered_apps():
        try:
            module = importlib.import_module(f"backend.features.{key}")
        except Exception:
            _logger.exception("Jobs of app %s not loaded: the app does not import", key)
            continue
        for controller in vars(module).values():
            if isinstance(controller, type) and issubclass(controller, BaseController) and controller.feature_key():
                jobs += jobs_of(controller)
    return tuple(jobs)


def jobs_of(controller: type[BaseController]) -> list[Job]:
    key = controller.feature_key() or ""
    return [
        Job(key, name, controller, m.schedule) for name, m in controller.actions().items() if hasattr(m, "schedule")
    ]


class Scheduler:
    def __init__(self, jobs: Sequence[Job] | None = None, store: JobStore | None = None) -> None:
        self._jobs = jobs
        self.store = store or JobStore()
        self._tried: set[tuple[str, str, str]] = set()  # runs this process already claimed or lost (no re-INSERT)

    @property
    def jobs(self) -> Sequence[Job]:
        return discover_jobs() if self._jobs is None else self._jobs

    def tick(self, now: datetime | None = None) -> list[JobRun]:
        """Run every job that is due at ``now`` and not taken yet. Returns the runs this process made."""
        now = now or local_now()
        today = now.date().isoformat()
        self._tried = {tried for tried in self._tried if tried[2] == today}
        done: list[JobRun] = []
        for job in self.jobs:
            slot = job.schedule.due_slot(now)
            if slot is None:
                continue
            for switch in self.store.switches_of(job):
                tried = (job.id, switch.runner, today)
                # a job switched on after today's time starts tomorrow: switching on never fires a mail by itself
                if tried in self._tried or switch.created_at > slot:
                    continue
                self._tried.add(tried)
                run = self.store.claim(job, switch.runner, today)
                if run is not None:
                    done.append(self._execute(job, run))
        return done

    def run_now(self, job: Job, runner: str = APP_RUNNER) -> JobRun:
        """Run a job by hand, exactly as the clock would: an administrator of the app for an app job, a user for
        their own per-user job."""
        user = get_current_user()
        if user is not None:
            own = runner != APP_RUNNER and runner == user.username.lower() and self.store.may_run_as(job, user)
            admin = runner == APP_RUNNER and user.is_admin and user.can_open_feature(job.feature_key)
            if not (own or admin):
                raise PermissionDeniedError(f"User '{user.username}' may not run job '{job.id}' by hand.")
        run = self.store.claim(job, runner, MANUAL_SLOT)
        if run is None:
            raise ConflictError(f"Job '{job.id}' is already being run by hand: try again in a moment.")
        result: list[JobRun] = []
        # its own thread: the run must not inherit the person who clicked (an app job runs as nobody)
        thread = threading.Thread(target=lambda: result.append(self._execute(job, run)), name="tc-job-manual")
        thread.start()
        thread.join()
        return result[0]

    def _execute(self, job: Job, run: JobRun) -> JobRun:
        _logger.info("Job %s started (%s, %s)", job.id, run.runner or "app", run.slot)
        try:
            set_current_user(self._runner(job, run.runner))
            getattr(gateway.open(job.controller), job.action)(EmptyRequest())
        except AppError as exc:
            _logger.warning("Job %s failed (%s): %s", job.id, run.runner or "app", exc.message)
            return self.store.finish(run, RunStatus.FAILED, exc.message)
        except Exception as exc:  # a crash in one job must not stop the clock: recorded, logged, shown on /admin
            _logger.exception("Job %s crashed (%s)", job.id, run.runner or "app")
            return self.store.finish(run, RunStatus.FAILED, f"{type(exc).__name__}: {exc}")
        finally:
            set_current_user(None)  # the next job never inherits this runner
        _logger.info("Job %s done (%s)", job.id, run.runner or "app")
        return self.store.finish(run, RunStatus.OK)

    def _runner(self, job: Job, runner: str) -> CurrentUser | None:
        """The user a run acts as (None for an app job), with today's rights."""
        if runner == APP_RUNNER:
            return None
        user = AccessManager().refresh(runner)
        if user is None:
            raise PermissionDeniedError(f"Account '{runner}' no longer exists or is locked.")
        if not self.store.may_run_as(job, user):
            raise PermissionDeniedError(f"Account '{runner}' may no longer run job '{job.id}'.")
        return user


def start_scheduler() -> None:
    """Start the clock once per process, only where jobs are enabled (later calls do nothing)."""
    global _started
    settings = get_settings()
    if not settings.jobs_enabled:
        return
    with _lock:
        if _started:
            return
        _started = True
    if not settings.public_url:
        _logger.warning("APP_PUBLIC_URL is empty: scheduled mails can not be sent (they need the app's address)")
    threading.Thread(target=_run_forever, name="tc-scheduler", daemon=True).start()
    _logger.info("Scheduler started (every %s s)", settings.jobs_poll_seconds)


def _run_forever() -> None:
    scheduler, wake = Scheduler(), threading.Event()
    while True:
        try:
            scheduler.tick()
        except Exception:
            _logger.exception("Scheduler tick failed (retried on the next tick)")
        wake.wait(max(get_settings().jobs_poll_seconds, 5))
