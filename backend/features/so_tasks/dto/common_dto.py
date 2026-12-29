"""DTOs shared by several use cases, and the lists of values the pages show."""

import datetime as dt

from backend.core.base import BaseDTO, BaseResponseDTO
from backend.features.so_tasks.models.clock import DURATIONS, WorkSpan, duration_text, parse_day
from backend.features.so_tasks.models.enums import (
    DateKind,
    MoveMode,
    Priority,
    ProjectStatus,
    RoleCode,
    TaskCategory,
    TaskGroup,
    TaskStatus,
)

__all__ = [
    "DURATIONS",
    "DateKind",
    "FormOptionsDTO",
    "MemberOptionDTO",
    "MessageResponse",
    "MoveMode",
    "OvertimeDTO",
    "PersonTodayDTO",
    "Priority",
    "ProjectOptionDTO",
    "ProjectStatus",
    "RiskDTO",
    "RoleCode",
    "TaskCategory",
    "TaskGroup",
    "TaskRowDTO",
    "TaskStatus",
    "WorkSpan",
    "duration_text",
    "parse_day",
]


class MessageResponse(BaseResponseDTO):
    message: str
    count: int = 0


class MemberOptionDTO(BaseDTO):
    id: str
    username: str
    full_name: str
    is_lead: bool = False


class ProjectOptionDTO(BaseDTO):
    id: str
    name: str
    can_assign: bool = False  # BR-39: give its tasks to others


class OvertimeDTO(BaseDTO):
    """BR-53 one person, one day."""

    id: str
    member_id: str
    full_name: str
    date: dt.date
    start_time: dt.time
    hours: float
    time_text: str
    note: str = ""
    can_edit: bool = False
    data_stamp: str = ""  # goes back with the save request


class RiskDTO(BaseDTO):
    """BR-51 one line of "Dự kiến trễ"."""

    task_id: str
    title: str
    project_name: str
    people_names: str
    due_date: dt.date
    new_date: dt.date
    moved_by: str = ""
    moved_at: dt.datetime | None = None
    reason: str = ""


class FormOptionsDTO(BaseDTO):
    """Who is looking and what they may choose in the forms."""

    is_manager: bool
    is_member: bool
    my_member_id: str | None
    my_name: str
    members: list[MemberOptionDTO]
    projects: list[ProjectOptionDTO]
    today: dt.date
    default_planned_date: dt.date  # today, or the next working day (UC-02)
    overtime: list[OvertimeDTO] = []  # from today on


class TaskRowDTO(BaseDTO):
    id: str
    title: str
    description: str
    category: TaskCategory
    project_id: str | None
    project_name: str
    assignee_id: str
    assignee_name: str
    co_worker_ids: list[str] = []
    people_names: str = ""  # everybody, the person in charge first (BR-41)
    created_by_name: str
    planned_date: dt.date
    start_time: dt.time | None = None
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
    can_edit_all: bool  # BR-08 every field (a member never changes the assignee)
    can_edit_plan: bool  # planned date, status, waiting for
    can_cancel: bool  # BR-09
    step_count: int = 0  # BR-42
    steps_done: int = 0
    next_step: str = ""  # the first one that is not done
    # BR-46 the part shown: a dated step, or the task itself
    step_id: str | None = None
    part_title: str
    part_date: dt.date
    part_start: dt.time | None = None
    part_hours: float | None = None
    part_open: bool = True
    time_text: str = ""  # "8:30-11:30" (BR-45)
    clashes: bool = False  # BR-47
    has_step_hours: bool = False
    data_stamp: str = ""  # goes back with the save request


class PersonTodayDTO(BaseDTO):
    """One person today (BR-34)."""

    member_id: str
    full_name: str
    hours: float
    limit_hours: float
    overloaded: bool
    late_count: int
    open_count: int
    tasks: list[TaskRowDTO]  # late and today
