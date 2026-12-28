"""What the business rules look at (one value object per rule that needs more than one value)."""

import datetime as dt

from backend.core.base import BaseValueObject
from backend.features.so_tasks.models.entities import DateChange, Member, Project, Task, TaskLink
from backend.features.so_tasks.models.enums import (
    Priority,
    ProjectStatus,
    RepeatKind,
    TaskCategory,
    TaskStatus,
    Weekday,
)


class Viewer(BaseValueObject):
    """Who is using the app: the account, its member row and whether it is a manager."""

    username: str = ""  # trimmed, lower case; empty = system code
    name: str = ""
    is_manager: bool = False
    member_id: str | None = None


class TaskValues(BaseValueObject):
    """What somebody typed for one task (UC-02, UC-03, UC-12), not checked yet."""

    title: str = ""
    description: str = ""
    category: TaskCategory = TaskCategory.AD_HOC
    project_id: str | None = None
    assignee_id: str | None = None
    co_worker_ids: list[str] | None = None  # None = not said by the caller: they stay as they are
    planned_date: dt.date | None = None
    due_date: dt.date | None = None
    priority: Priority = Priority.MEDIUM
    estimated_hours: float | None = None


class CategoryChoice(BaseValueObject):
    category: TaskCategory
    project: Project | None = None
    previous: TaskCategory | None = None  # None = a new task


class Assignment(BaseValueObject):
    viewer: Viewer
    assignee: Member | None = None
    foreign_project: bool = False  # the task goes into a project the viewer does not take part in
    plans_project: bool = False  # BR-39 the task is in a project the viewer made or is in charge of


class TeamChoice(BaseValueObject):
    """BR-41 the co-workers of one task."""

    viewer: Viewer
    assignee_id: str | None = None
    chosen: list[str] = []
    changed: list[Member | None] = []  # added or taken off (None = unknown id)
    plans_project: bool = False


class StepValues(BaseValueObject):
    """What somebody typed for one step (UC-03); ``id`` None = a new step."""

    id: str | None = None
    title: str = ""
    assignee_id: str | None = None
    due_date: dt.date | None = None
    position: int | None = None  # None = keep its place, a new one goes last


class StepChanges(BaseValueObject):
    edits: list[StepValues] = []
    removed: list[str] = []
    done: dict[str, bool] = {}  # step id -> ticked


class StepCheck(BaseValueObject):
    title: str
    knows_assignee: bool = True
    total: int = 1


class DateSpan(BaseValueObject):
    planned_date: dt.date
    due_date: dt.date
    reason: str = ""


class TaskAccess(BaseValueObject):
    viewer: Viewer
    task: Task
    joined_projects: frozenset[str] = frozenset()
    fields: frozenset[str] = frozenset()  # what is being changed (BR-08)
    plans_project: bool = False  # BR-39


class StatusChange(BaseValueObject):
    viewer: Viewer
    task: Task
    status: TaskStatus
    plans_project: bool = False  # BR-39


class LinkAccess(BaseValueObject):
    viewer: Viewer
    task: Task | None = None  # adding a link to this task
    link: TaskLink | None = None  # removing this link


class LinkCheck(BaseValueObject):
    name: str = ""
    address: str = ""
    existing: int = 0


class UndoCheck(BaseValueObject):
    changes: list[DateChange]  # the rows of the last move, empty = nothing to undo
    tasks: dict[str, Task]
    latest: dict[str, str]  # task id -> id of its latest planned-date change that is not undone


class ProjectCheck(BaseValueObject):
    name: str = ""
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    closing: bool = False
    open_tasks: int = 0
    name_taken: bool = False


class MemberCheck(BaseValueObject):
    username: str = ""
    full_name: str = ""
    email: str = ""
    sort_order: int = 1
    username_taken: bool = False


class LeaveCheck(BaseValueObject):
    full_name: str
    leaving: bool
    open_items: int = 0


class OwnerLeaveCheck(BaseValueObject):
    full_name: str
    leaving: bool  # no longer Trưởng phòng / Trưởng team, or no longer in the team
    projects: int = 0  # running projects this person is in charge of


class ProjectAccess(BaseValueObject):
    viewer: Viewer
    project: Project


class HolidayCheck(BaseValueObject):
    day: dt.date | None = None
    name: str = ""
    repeated: bool = False


class ProjectChange(BaseValueObject):
    """Values of the project form (UC-11)."""

    name: str
    description: str = ""
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    status: ProjectStatus = ProjectStatus.ACTIVE
    owner_id: str | None = None  # None = not said by the caller, "" = left empty on the screen


class PlanRow(BaseValueObject):
    """One row of the plan table of a project (UC-12)."""

    task_id: str | None = None
    values: TaskValues
    is_blank: bool = False


class RecurringValues(BaseValueObject):
    """Values of the form of a recurring task (UC-14), not checked yet."""

    title: str = ""
    description: str = ""
    assignee_id: str | None = None
    repeat: RepeatKind = RepeatKind.MONTHLY
    due_day: int | None = None
    due_working_day: int | None = None
    due_weekday: Weekday | None = None
    priority: Priority = Priority.MEDIUM
    estimated_hours: float | None = None
    is_active: bool = True


class MemberRow(BaseValueObject):
    """One row of the member table (UC-20); None = an empty cell."""

    id: str | None = None
    username: str = ""
    full_name: str = ""
    email: str = ""
    receives_reminder: bool | None = None
    receives_summary: bool | None = None
    is_lead: bool | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class HolidayRow(BaseValueObject):
    """One row of the holiday table (UC-21)."""

    id: str | None = None
    day: dt.date | None = None
    name: str = ""
