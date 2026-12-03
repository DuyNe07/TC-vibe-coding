"""Scheduled jobs: use cases that run by themselves on the server (daily / weekly / monthly at a time of day).

A feature only writes ``@scheduled(...)`` above a controller method (``from backend.core.jobs import scheduled``).

    schedule.py   the declaration and "is it due?" (pure)
    store.py      who switched a job on, every run, the lock that makes a run happen once
    scheduler.py  the clock thread: finds the jobs, runs the due ones as the app or as the user who switched it on
"""

from backend.core.jobs.schedule import Schedule, local_now, scheduled
from backend.core.jobs.scheduler import Scheduler, discover_jobs, jobs_of, start_scheduler
from backend.core.jobs.store import APP_RUNNER, Job, JobRun, JobStore, JobSwitch, RunStatus

__all__ = [
    "APP_RUNNER",
    "Job",
    "JobRun",
    "JobStore",
    "JobSwitch",
    "RunStatus",
    "Schedule",
    "Scheduler",
    "discover_jobs",
    "jobs_of",
    "local_now",
    "scheduled",
    "start_scheduler",
]
