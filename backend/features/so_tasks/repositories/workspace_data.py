"""The data nearly every use case needs, and the clock of the app (Việt Nam time, never the server's zone)."""

import datetime as dt

from backend.core.jobs import local_now
from backend.features.so_tasks.models.views import Workspace
from backend.features.so_tasks.repositories.master_repositories import (
    EmailTemplateRepository,
    HolidayRepository,
    MemberRepository,
    OvertimeRepository,
    PeriodEmailRepository,
    ProjectRepository,
    RecurringTaskRepository,
)
from backend.features.so_tasks.repositories.task_repositories import (
    DateChangeRepository,
    TaskRepository,
    TaskStepRepository,
)

# Every use case that changes the board runs alone (``exclusive``) and reads it fresh: it changes only what the person
# touched, so two people never undo each other. The mails have their own lock (UpdateTaskService).
BOARD_TABLES = (
    TaskRepository,
    TaskStepRepository,
    DateChangeRepository,
    ProjectRepository,
    MemberRepository,
    RecurringTaskRepository,
    EmailTemplateRepository,
    HolidayRepository,
    OvertimeRepository,
)


def load_workspace() -> Workspace:
    return Workspace(
        members=MemberRepository().list_all(),
        projects=ProjectRepository().list_all(),
        tasks=TaskRepository().list_all(),
        changes=DateChangeRepository().list_all(),
        steps=TaskStepRepository().list_all(),
        holidays=HolidayRepository().list_all(),
        overtime=OvertimeRepository().list_all(),
        templates=EmailTemplateRepository().list_all(),
        emails=PeriodEmailRepository().list_all(),
    )


def vietnam_today() -> dt.date:
    return local_now().date()


def moment_on(day: dt.date) -> dt.datetime:
    """The current Việt Nam time, on ``day`` (= now, except when a test chose another day)."""
    now = local_now()
    return dt.datetime.combine(day, now.time(), tzinfo=now.tzinfo)


def day_start(day: dt.date) -> dt.datetime:
    """0:00 of ``day`` in Việt Nam."""
    return dt.datetime.combine(day, dt.time(), tzinfo=local_now().tzinfo)


def mail_time(day: dt.date) -> dt.datetime:
    """07:30 of ``day`` in Việt Nam: from one morning mail to the next (UC-18)."""
    return dt.datetime.combine(day, dt.time(7, 30), tzinfo=local_now().tzinfo)
