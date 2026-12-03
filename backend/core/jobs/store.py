"""What is stored about scheduled jobs: who switched a job on (``core__job_switch``) and every run
(``core__job_run``). A job runs only for the switches that exist:

    app job (default)   ONE switch, set by an administrator of the app; the run has no user (system)
    per-user job        one switch per user, set by that user for THEMSELVES; the run acts as that user

Nobody switches a job on for somebody else: a mail never leaves under a name whose owner did not ask for it.
"""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from sqlalchemy import insert, update
from sqlalchemy.exc import IntegrityError

from backend.core import db
from backend.core.apps import ensure_registered
from backend.core.base import BaseController, BaseEntity, SqlRepository, utc_now
from backend.core.current_user import CurrentUser, get_current_user
from backend.core.exceptions import InvalidInputError, PermissionDeniedError
from backend.core.jobs.schedule import Schedule
from backend.core.logger import get_logger

APP_RUNNER = ""  # the runner of an app job: nobody (system)
MANUAL_SLOT = "manual"


@dataclass(frozen=True)
class Job:
    """One ``@scheduled`` use case of an app."""

    feature_key: str
    action: str
    controller: type[BaseController]
    schedule: Schedule

    @property
    def id(self) -> str:
        return f"{self.feature_key}.{self.action}"

    @property
    def title(self) -> str:
        doc = (getattr(self.controller, self.action).__doc__ or "").strip().splitlines()
        return self.schedule.title or (doc[0].rstrip(".") if doc else self.action)


class RunStatus(StrEnum):
    RUNNING = "running"
    OK = "ok"
    FAILED = "failed"


class JobSwitch(BaseEntity):
    job_id: str
    runner: str = APP_RUNNER  # "" = the app itself, else the username the job runs as
    enabled_by: str = ""


class JobRun(BaseEntity):
    job_id: str
    runner: str = APP_RUNNER
    slot: str  # the day it was due ("2026-12-03"), or "manual"
    status: RunStatus = RunStatus.RUNNING
    message: str = ""
    finished_at: datetime | None = None


class JobSwitchRepository(SqlRepository[JobSwitch]):
    table_name = "core__job_switch"


class JobRunRepository(SqlRepository[JobRun]):
    # ponytail: one row per job, runner and day, never removed (a few thousand a year); the clock never reads this
    # table, only the screens do. Past ~200k rows, archive old runs (needs the framework owner: stored data).
    table_name = "core__job_run"


class JobStore:
    def __init__(self, switches: JobSwitchRepository | None = None, runs: JobRunRepository | None = None) -> None:
        self.switches = switches or JobSwitchRepository()
        self.runs = runs or JobRunRepository()
        self.logger = get_logger(__name__)

    # ---- switches ----
    def switches_of(self, job: Job) -> list[JobSwitch]:
        return self.switches.find_by(job_id=job.id)

    def switch_of(self, job: Job, runner: str) -> JobSwitch | None:
        found = self.switches.find_by(job_id=job.id, runner=runner)
        return found[0] if found else None

    def switch_app_job(self, job: Job, on: bool) -> None:
        """An administrator of the app switches an app job on / off."""
        if job.schedule.per_user:
            raise InvalidInputError(f"Job '{job.id}' is switched on by each user for themselves.")
        ensure_registered(job.feature_key)
        user = get_current_user()
        if user is not None and not (user.is_admin and user.can_open_feature(job.feature_key)):
            raise PermissionDeniedError(f"Only an administrator of app '{job.feature_key}' switches its jobs.")
        self._set(job, APP_RUNNER, on, user.username if user else "")

    def switch_own(self, job: Job, on: bool) -> None:
        """The logged-in user switches a per-user job on / off for themselves (never for somebody else)."""
        user = get_current_user()
        if user is None:
            raise PermissionDeniedError("Log in to switch a job on for yourself.")
        if on and not self.may_run_as(job, user):
            raise PermissionDeniedError(f"User '{user.username}' may not switch job '{job.id}' on.")
        self._set(job, user.username.lower(), on, user.username)

    @staticmethod
    def may_run_as(job: Job, user: CurrentUser) -> bool:
        """A per-user job runs for users who may open the app and hold its role, when it names one."""
        role_ok = not job.schedule.role or job.schedule.role in user.roles_in(job.feature_key)
        return job.schedule.per_user and user.can_open_feature(job.feature_key) and role_ok

    def _set(self, job: Job, runner: str, on: bool, by: str) -> None:
        current = self.switch_of(job, runner)
        if on and current is None:
            self.switches.add(JobSwitch(job_id=job.id, runner=runner, enabled_by=by))
        elif not on and current is not None:
            self.switches.delete(current.id)  # soft delete; switching on again is a new row (new start time)
        self.logger.info("Job %s %s for %s by %s", job.id, "on" if on else "off", runner or "the app", by or "system")

    # ---- runs ----
    def claim(self, job: Job, runner: str, slot: str) -> JobRun | None:
        """Take the run of ``job`` for ``runner`` on ``slot``; None when another process already took it.
        The INSERT on the primary key is the lock: replicas (and any other checkout) share one database, and the
        repository's own ``add`` replaces rows, so it can not tell two takers apart."""
        key = f"{job.id}|{runner}|{slot}|{'' if slot != MANUAL_SLOT else utc_now().isoformat()}"
        run = JobRun(id=hashlib.sha256(key.encode()).hexdigest()[:32], job_id=job.id, runner=runner, slot=slot)
        try:
            db.run(self._execute(insert(self.runs.table), [{"id": run.id, "data": run.to_document()}]))
        except IntegrityError:
            return None
        return run

    def finish(self, run: JobRun, status: RunStatus, message: str = "") -> JobRun:
        done = run.model_copy(update={"status": status, "message": message[:1000], "finished_at": utc_now()})
        table = self.runs.table
        db.run(self._execute(update(table).where(table.c.id == run.id).values(data=done.to_document())))
        return done

    async def _execute(self, statement: object, rows: list[dict[str, object]] | None = None) -> None:
        await db.ensure_table(self.runs.table)
        try:
            async with db.engine().begin() as connection:
                await connection.execute(statement, rows or None)  # type: ignore[call-overload]
        finally:
            db.table_changed(self.runs.table.name)  # the screens read the runs through the repository's RAM cache

    def last_run(self, job: Job, runner: str) -> JobRun | None:
        runs = self.runs.find_by(job_id=job.id, runner=runner)
        return max(runs, key=lambda run: run.created_at) if runs else None
