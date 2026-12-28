"""Stored entities (section 4 of the business document)."""

import datetime as dt
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.so_tasks.models.enums import (
    DateKind,
    Priority,
    ProjectStatus,
    RepeatKind,
    TaskCategory,
    TaskStatus,
    Weekday,
)


class Member(BaseEntity):
    username: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=1, max_length=100)
    email: str = Field(default="", max_length=200)
    receives_reminder: bool = True
    receives_summary: bool = False
    receives_weekly: bool = False  # BR-57
    is_lead: bool = False  # Trưởng phòng / Trưởng team (BR-40), not the role QUAN_LY
    sort_order: int = Field(default=1, ge=1, le=999)
    is_active: bool = True

    @property
    def login(self) -> str:
        """Username as compared with the account: trimmed, case-insensitive."""
        return self.username.strip().casefold()


class Project(BaseEntity):
    name: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=2000)
    start_date: dt.date
    end_date: dt.date
    status: ProjectStatus = ProjectStatus.ACTIVE
    owner_id: str | None = None  # member in charge (BR-40), None on projects made before 2026-12-25
    created_by: str = ""  # username (BR-39)
    created_by_name: str = ""


class Given(BaseValueObject):
    """When somebody else gave the task to this person (BR-55)."""

    member_id: str
    at: dt.datetime
    by_name: str = ""


class Task(BaseEntity):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=2000)
    category: TaskCategory
    project_id: str | None = None
    recurring_id: str | None = None
    period: str = ""  # "YYYY-MM" (monthly) or "YYYY-Www" (weekly) of a recurring task
    assignee_id: str
    co_worker_ids: list[str] = []  # BR-41, only in the category Dự án
    created_by: str = ""  # username; empty = created by the app (recurring) or by system code
    created_by_name: str = ""
    planned_date: dt.date  # follows the dated steps, when there are any (BR-46)
    start_time: dt.time | None = None  # BR-45, not used while steps have a date
    due_date: dt.date
    status: TaskStatus = TaskStatus.TODO
    waiting_for: str = Field(default="", max_length=200)
    priority: Priority = Priority.MEDIUM
    estimated_hours: Decimal | None = Field(default=None, gt=0, le=200)
    completed_date: dt.date | None = None
    given: list[Given] = []
    declared_by: str = ""  # username of who declared this recurring task for themselves (BR-56)

    @property
    def people(self) -> tuple[str, ...]:
        """BR-41 everybody who does this task, the person in charge first."""
        return (self.assignee_id, *self.co_worker_ids)

    @property
    def is_open(self) -> bool:
        return self.status in (TaskStatus.TODO, TaskStatus.DOING, TaskStatus.WAITING)

    @property
    def is_cancelled(self) -> bool:
        return self.status == TaskStatus.CANCELLED


class TaskNote(BaseEntity):
    task_id: str
    author: str  # name shown on screen
    author_username: str = ""
    written_at: dt.datetime
    content: str = Field(min_length=1, max_length=2000)
    is_auto: bool = False  # written by the app when a step is ticked or unticked (BR-43)


class TaskStep(BaseEntity):
    """One step of a task (BR-42)."""

    task_id: str
    title: str = Field(min_length=2, max_length=200)
    position: int = 1
    assignee_id: str | None = None
    due_date: dt.date | None = None
    done_at: dt.datetime | None = None  # None = not done yet
    done_by: str = ""  # name shown on screen
    planned_date: dt.date | None = None  # BR-46 the day it is worked on
    start_time: dt.time | None = None
    estimated_hours: Decimal | None = Field(default=None, gt=0, le=200)
    template_id: str | None = None  # BR-59 this step sends the mail of this template
    email_id: str = ""  # BR-61 the same for all steps done by one mail

    @property
    def is_done(self) -> bool:
        return self.done_at is not None


class DateChange(BaseEntity):
    task_id: str
    kind: DateKind
    old_date: dt.date
    new_date: dt.date
    reason: str = Field(default="", max_length=500)
    changed_by: str = ""  # username
    changed_by_name: str = ""
    changed_at: dt.datetime
    batch: str  # one code for every change of one click (UC-06)
    is_undone: bool = False
    step_id: str | None = None  # BR-48 the step that was moved, None = the whole task
    old_time: dt.time | None = None
    new_time: dt.time | None = None


class RecurringStep(BaseValueObject):
    """One step every task of a declaration starts with (BR-49)."""

    title: str = Field(min_length=2, max_length=200)
    working_day: int | None = Field(default=None, ge=1, le=20)  # monthly: the N-th working day of the month
    weekday: Weekday | None = None  # weekly
    previous_day: int | None = Field(default=None, ge=1, le=31)  # monthly: day of the month before (BR-58)
    template_id: str | None = None  # BR-59 the step sends this mail
    start_time: dt.time | None = None
    estimated_hours: Decimal | None = Field(default=None, gt=0, le=200)


class RecurringTask(BaseEntity):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=2000)
    assignee_id: str
    repeat: RepeatKind = RepeatKind.MONTHLY
    due_day: int = Field(ge=1, le=31)  # monthly; a weekly one keeps a valid number for older versions of the app
    due_weekday: Weekday | None = None  # weekly
    # BR-44: such a row is stored as monthly with this number, so that older versions of the app still read it
    due_working_day: int | None = Field(default=None, ge=1, le=20)
    priority: Priority = Priority.MEDIUM
    estimated_hours: Decimal | None = Field(default=None, gt=0, le=200)
    is_active: bool = True
    start_time: dt.time | None = None  # BR-45, not used with steps
    steps: list[RecurringStep] = []
    created_by: str = ""  # username (BR-56), empty on those declared before 2026-12-27: by a manager
    created_by_name: str = ""

    @property
    def kind(self) -> RepeatKind:
        if self.repeat == RepeatKind.MONTHLY and self.due_working_day is not None:
            return RepeatKind.WORKING_DAY
        return self.repeat


class Holiday(BaseEntity):
    date: dt.date
    name: str = Field(min_length=1, max_length=100)


class Overtime(BaseEntity):
    """Extra hours one person plans for one day (BR-53)."""

    member_id: str
    date: dt.date
    start_time: dt.time
    hours: Decimal = Field(gt=0, le=16)
    note: str = Field(default="", max_length=200)
    declared_by: str = ""  # name shown on screen


class TaskLink(BaseEntity):
    task_id: str
    name: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=2000)
    added_by: str = ""  # username
    added_by_name: str = ""
    added_at: dt.datetime
