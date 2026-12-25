"""Stored entities (section 4 of the business document)."""

import datetime as dt
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity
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
    planned_date: dt.date
    due_date: dt.date
    status: TaskStatus = TaskStatus.TODO
    waiting_for: str = Field(default="", max_length=200)
    priority: Priority = Priority.MEDIUM
    estimated_hours: Decimal | None = Field(default=None, gt=0, le=200)
    completed_date: dt.date | None = None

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

    @property
    def kind(self) -> RepeatKind:
        if self.repeat == RepeatKind.MONTHLY and self.due_working_day is not None:
            return RepeatKind.WORKING_DAY
        return self.repeat


class Holiday(BaseEntity):
    date: dt.date
    name: str = Field(min_length=1, max_length=100)


class TaskLink(BaseEntity):
    task_id: str
    name: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=2000)
    added_by: str = ""  # username
    added_by_name: str = ""
    added_at: dt.datetime
