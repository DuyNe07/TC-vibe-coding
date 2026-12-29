"""Results of the business layer that the builders turn into DTOs, Excel files and mails."""

import datetime as dt
from decimal import Decimal

from backend.core.base import BaseValueObject
from backend.features.so_tasks.models.clock import WorkSpan
from backend.features.so_tasks.models.emails import EmailTemplate, FilledMail, MailPart, PeriodEmail
from backend.features.so_tasks.models.entities import (
    DateChange,
    Holiday,
    Member,
    Overtime,
    Project,
    RecurringTask,
    Task,
    TaskStep,
)
from backend.features.so_tasks.models.enums import (
    EmailStatus,
    Priority,
    ProjectStatus,
    RecurringAccess,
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
    overtime: list[Overtime] = []
    templates: list[EmailTemplate] = []
    emails: list[PeriodEmail] = []


class WorkPart(BaseValueObject):
    """One entry of the calendar (BR-46): a dated step, or a task none of whose steps has a date."""

    task: Task
    step: TaskStep | None = None
    date: dt.date
    start_time: dt.time | None = None
    hours: Decimal | None = None
    people: tuple[str, ...]
    is_open: bool
    label: str = ""  # BR-61 the name of a mail that several tasks share

    @property
    def email_id(self) -> str:
        return self.step.email_id if self.step else ""

    @property
    def id(self) -> str:
        return self.step.id if self.step else self.task.id

    @property
    def title(self) -> str:
        if self.label:
            return self.label
        return f"{self.task.title}: {self.step.title}" if self.step else self.task.title

    @property
    def span(self) -> WorkSpan | None:
        if self.start_time is None:
            return None
        return WorkSpan(start=self.start_time, hours=float(self.hours) if self.hours else None)


class Draft(BaseValueObject):
    """Tasks and steps that are about to be stored, in the order they were changed."""

    tasks: dict[str, Task] = {}
    steps: dict[str, TaskStep] = {}
    removed_steps: list[str] = []


class ClashView(BaseValueObject):
    """A part whose time is taken by what is being saved (BR-47), with the first free place for it."""

    part_id: str
    title: str
    people_names: str
    date: dt.date
    time_text: str
    hours: float | None
    due_date: dt.date
    can_edit: bool
    new_date: dt.date | None
    new_start: dt.time | None


class NamedOption(BaseValueObject):
    id: str
    name: str
    username: str = ""
    is_lead: bool = False  # a member: Trưởng phòng / Trưởng team
    can_assign: bool = False  # a project: the viewer gives its tasks to others (BR-39)


class OvertimeView(BaseValueObject):
    id: str
    member_id: str
    full_name: str
    date: dt.date
    start_time: dt.time
    hours: float
    time_text: str
    note: str
    can_edit: bool
    data_stamp: str = ""


class RiskView(BaseValueObject):
    """A task that is planned after its deadline (BR-51)."""

    task_id: str
    title: str
    project_name: str
    people_names: str
    due_date: dt.date
    new_date: dt.date
    moved_by: str
    moved_at: dt.datetime | None
    reason: str


class PushedView(BaseValueObject):
    """One move beyond the deadline, for the morning mail (BR-52)."""

    title: str
    project_name: str
    people_names: str
    due_date: dt.date
    new_date: dt.date
    moved_by: str
    reason: str


class GivenView(BaseValueObject):
    """A task somebody else gave since the last mail (BR-55)."""

    title: str
    by_name: str
    planned_date: dt.date
    due_date: dt.date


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
    planned_date: dt.date | None
    start_time: dt.time | None
    estimated_hours: float | None
    time_text: str
    is_email: bool = False  # BR-61 done by sending its mail, never by a tick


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
    overtime: list[OvertimeView] = []  # from today on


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
    start_time: dt.time | None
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
    # the part shown (BR-46): of a task with dated steps the next one, or the one of that day of the calendar
    step_id: str | None
    part_title: str
    part_date: dt.date
    part_start: dt.time | None
    part_hours: float | None
    part_open: bool
    time_text: str  # "8:30-11:30"
    clashes: bool  # BR-47
    has_step_hours: bool  # the hours are the sum of the steps
    data_stamp: str = ""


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
    limit_hours: float
    overtime_hours: float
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
    risk_count: int
    progress_percent: int
    done_count: int
    people: list[str]
    owner_id: str | None
    owner_name: str
    created_by_name: str
    can_plan: bool
    can_close: bool
    data_stamp: str = ""


class RecurringView(BaseValueObject):
    item: RecurringTask
    assignee_name: str
    next_due_date: dt.date | None
    access: RecurringAccess = RecurringAccess.NONE
    self_made: bool = False


class TemplateView(BaseValueObject):
    template: EmailTemplate
    can_edit: bool
    used_by: int  # declarations in use that send it
    preview_day: dt.date
    preview: FilledMail


class TaskEmailView(BaseValueObject):
    """The part "Email" of a task (BR-61, BR-62)."""

    template_name: str
    step_date: dt.date
    titles: list[str]  # the tasks that share it
    status: EmailStatus
    sent_by: str
    sent_at: dt.datetime | None
    can_send: bool
    to: list[str]
    cc: list[str]
    subject: str
    parts: list[MailPart]
    fields: list[tuple[str, str]]
    tables: dict[str, list[list[str]]]
    links: dict[str, str]
    is_edited: bool
    missing: list[str]
    preview: FilledMail | None
    previous_by: str
    previous_at: dt.datetime | None
    data_stamp: str = ""


class UnsentView(BaseValueObject):
    """A mail whose day has come and that nobody sent (BR-62)."""

    name: str
    date: dt.date
    task_count: int


class WeeklyPerson(BaseValueObject):
    full_name: str
    tasks_done: int
    steps_done: int
    planned_hours: float


class WeeklyView(BaseValueObject):
    """BR-57."""

    monday: dt.date  # of the week that begins
    people: list[WeeklyPerson]
    finished: list[TaskView]
    late: list[TaskView]
    planned: list[TaskView]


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
    overtime_hours: float = 0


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
