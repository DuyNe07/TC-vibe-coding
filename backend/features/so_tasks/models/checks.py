"""What the business rules look at (one value object per rule that needs more than one value)."""

import datetime as dt

from backend.core.base import BaseValueObject
from backend.features.so_tasks.models.emails import EmailTemplate, MailPart
from backend.features.so_tasks.models.entities import DateChange, Member, Overtime, Project, Task, TaskLink, TaskStep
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
    start_time: dt.time | None = None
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
    planned_date: dt.date | None = None
    start_time: dt.time | None = None
    estimated_hours: float | None = None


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
    latest: dict[str, str]  # step or task id -> id of its latest planned-date change that is not undone
    steps: dict[str, TaskStep] = {}  # every step of those tasks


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


class OvertimeValues(BaseValueObject):
    """What somebody typed for one day of overtime (UC-21), not checked yet; ``id`` None = a new one."""

    id: str | None = None
    member_id: str | None = None
    day: dt.date | None = None
    start_time: dt.time | None = None
    hours: float | None = None
    note: str = ""


class OvertimeAccess(BaseValueObject):
    viewer: Viewer
    member_id: str | None


class OvertimeDay(BaseValueObject):
    """The hours of one overtime on its day."""

    start_time: dt.time
    hours: float
    working_day: bool


class OvertimeLeave(BaseValueObject):
    """Taking the overtime of a day off away while tasks are left on that day."""

    overtime: Overtime
    left: int = 0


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


class PartMove(BaseValueObject):
    """A new day and start for one part of the calendar (BR-47): ``part_id`` = a step or a task without dated steps."""

    part_id: str
    new_date: dt.date | None = None
    new_start: dt.time | None = None


class RecurringStepValues(BaseValueObject):
    """One typed step of a declaration (BR-49), not checked yet."""

    title: str = ""
    working_day: int | None = None
    previous_day: int | None = None  # BR-58
    weekday: Weekday | None = None
    template_id: str | None = None  # BR-59
    start_time: dt.time | None = None
    estimated_hours: float | None = None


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
    start_time: dt.time | None = None
    steps: list[RecurringStepValues] = []


class TemplateAccess(BaseValueObject):
    viewer: Viewer
    template: EmailTemplate | None = None  # None = a new one


class TemplateValues(BaseValueObject):
    """The form of a prepared mail (UC-14), not checked yet."""

    id: str | None = None
    name: str = ""
    to: str = ""  # as typed: separated by ; , or new lines
    cc: str = ""
    subject: str = ""
    parts: list[MailPart] = []
    reply_days: int = 1
    is_active: bool = True


class EmailTyped(BaseValueObject):
    """What somebody typed for the mail of one period (UC-03), not checked yet."""

    to: str = ""
    cc: str = ""
    subject: str = ""
    parts: list[MailPart] = []
    values: dict[str, str] = {}
    tables: dict[str, list[list[str]]] = {}
    links: dict[str, str] = {}


class MemberRow(BaseValueObject):
    """One row of the member table (UC-20); None = an empty cell."""

    id: str | None = None
    username: str = ""
    full_name: str = ""
    email: str = ""
    receives_reminder: bool | None = None
    receives_summary: bool | None = None
    receives_weekly: bool | None = None
    is_lead: bool | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class HolidayRow(BaseValueObject):
    """One row of the holiday table (UC-21)."""

    id: str | None = None
    day: dt.date | None = None
    name: str = ""
