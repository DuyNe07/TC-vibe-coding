"""Results of the business layer that the builders turn into DTOs, Excel files and mails."""

import datetime as dt

from backend.core.base import BaseValueObject
from backend.features.so_tasks.models.entities import (
    DateChange,
    Holiday,
    Member,
    Project,
    RecurringTask,
    Task,
    TaskStep,
)
from backend.features.so_tasks.models.enums import (
    Priority,
    ProjectStatus,
    TaskCategory,
    TaskGroup,
    TaskStatus,
)


class Workspace(BaseValueObject):
    """Everything the rules need, read once per call (small tables, served from RAM)."""

    members: list[Member] = []
    projects: list[Project] = []
    tasks: list[Task] = []
    changes: list[DateChange] = []
    steps: list[TaskStep] = []
    holidays: list[Holiday] = []


class NamedOption(BaseValueObject):
    id: str
    name: str
    username: str = ""
    is_lead: bool = False  # a member: Trưởng phòng / Trưởng team
    can_assign: bool = False  # a project: the viewer gives its tasks to others (BR-39)


class StepView(BaseValueObject):
    id: str
    title: str
    assignee_id: str | None
    assignee_name: str
    due_date: dt.date | None
    is_late: bool
    is_done: bool
    done_by: str
    done_at: dt.datetime | None


class StepSaving(BaseValueObject):
    """What to store after the changes of the steps of one task."""

    saved: list[TaskStep]
    removed: list[str]
    lines: list[str]  # for the progress log (BR-43)


class FormOptions(BaseValueObject):
    is_manager: bool
    is_member: bool
    my_member_id: str | None
    my_name: str
    members: list[NamedOption]
    projects: list[NamedOption]
    today: dt.date
    default_planned_date: dt.date


class TaskView(BaseValueObject):
    """One task with everything calculated for the person who looks at it."""

    id: str
    title: str
    description: str
    category: TaskCategory
    project_id: str | None
    project_name: str
    assignee_id: str
    assignee_name: str
    co_worker_ids: list[str]
    people_names: str  # "An, Bình, Chi", the person in charge first
    created_by_name: str
    planned_date: dt.date
    due_date: dt.date
    status: TaskStatus
    waiting_for: str
    priority: Priority
    estimated_hours: float | None
    completed_date: dt.date | None
    is_late: bool
    days_late: int
    plan_after_due: bool
    move_count: int
    is_mine: bool
    can_edit_all: bool
    can_edit_plan: bool
    can_cancel: bool
    step_count: int
    steps_done: int
    next_step: str  # the first one that is not done


class GroupView(BaseValueObject):
    code: TaskGroup
    label: str
    tasks: list[TaskView]


class WeekDay(BaseValueObject):
    date: dt.date
    label: str
    holiday_name: str
    is_today: bool


class WeekCell(BaseValueObject):
    date: dt.date
    hours: float
    overloaded: bool
    tasks: list[TaskView]


class WeekRow(BaseValueObject):
    member_id: str
    full_name: str
    cells: list[WeekCell]


class WeekView(BaseValueObject):
    monday: dt.date
    friday: dt.date
    is_this_week: bool
    days: list[WeekDay]
    rows: list[WeekRow]


class MonthDay(BaseValueObject):
    date: dt.date
    in_month: bool
    holiday_name: str
    is_today: bool
    tasks: list[TaskView]


class MonthView(BaseValueObject):
    first: dt.date
    is_this_month: bool
    weeks: list[list[MonthDay]]


class BoardSummary(BaseValueObject):
    late: int
    due_today: int
    waiting: int
    done: int


class PersonToday(BaseValueObject):
    member_id: str
    full_name: str
    hours: float
    limit_hours: float
    overloaded: bool
    late_count: int
    open_count: int
    tasks: list[TaskView]


class ProgressRow(BaseValueObject):
    task: TaskView
    weeks: list[bool]


class ProgressView(BaseValueObject):
    mondays: list[dt.date]
    this_monday: dt.date
    rows: list[ProgressRow]


class ProjectView(BaseValueObject):
    id: str
    name: str
    description: str
    start_date: dt.date
    end_date: dt.date
    status: ProjectStatus
    task_count: int
    late_count: int
    progress_percent: int
    done_count: int
    people: list[str]
    owner_id: str | None
    owner_name: str
    created_by_name: str
    can_plan: bool
    can_close: bool


class RecurringView(BaseValueObject):
    item: RecurringTask
    assignee_name: str
    next_due_date: dt.date | None


class Summary(BaseValueObject):
    """The numbers of BR-20 / BR-21 for one person or for the whole team."""

    full_name: str
    total: int
    done: int
    open: int
    late: int
    on_time_percent: float | None
    ad_hoc: int
    recurring: int
    project: int
    hours: float


class StatusCount(BaseValueObject):
    full_name: str
    status: TaskStatus
    count: int


class Overview(BaseValueObject):
    date_from: dt.date
    date_to: dt.date
    team: Summary
    members: list[Summary]
    by_member_status: list[StatusCount]
    tasks: list[TaskView]
    late_tasks: list[TaskView]


class PersonDay(BaseValueObject):
    """One line of the team summary mail (UC-18)."""

    full_name: str
    today_count: int
    late_count: int
    today_hours: float
