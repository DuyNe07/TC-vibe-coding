"""Input / output of the use cases on tasks (UC-01 .. UC-08, UC-22, UC-23).

Requests carry no limits of their own: the business rules answer with the Vietnamese message."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, PersonTodayDTO, TaskRowDTO
from backend.features.so_tasks.models.enums import (
    DateKind,
    MoveMode,
    Priority,
    TaskCategory,
    TaskGroup,
    TaskStatus,
)


class ListMyTasksRequest(BaseRequestDTO):
    category: TaskCategory | None = None
    status: TaskStatus | None = None
    keyword: str = ""
    whole_team: bool = False  # BR-30: only counts for a manager, a member always gets their own tasks
    member_id: str | None = None  # with whole_team: one person only
    team_view: bool = False  # BR-37: also give everybody's day, to every member


class BoardSummaryDTO(BaseDTO):
    """BR-32, whatever the category and the keyword."""

    late: int = 0
    due_today: int = 0
    waiting: int = 0
    done: int = 0


class TaskGroupDTO(BaseDTO):
    code: TaskGroup
    label: str
    count: int
    tasks: list[TaskRowDTO]


class MyTasksResponse(BaseResponseDTO):
    options: FormOptionsDTO
    notice: str = ""  # filled when the user is not in the member list
    groups: list[TaskGroupDTO]
    tasks: list[TaskRowDTO] = []  # the tasks of every group in one list, in the order of BR-35
    summary: BoardSummaryDTO = BoardSummaryDTO()
    people: list[PersonTodayDTO] = []  # whole_team only


class AddTaskRequest(BaseRequestDTO):
    title: str = ""
    description: str = ""
    category: TaskCategory
    project_id: str | None = None
    assignee_id: str | None = None  # None = me
    planned_date: dt.date | None
    due_date: dt.date | None
    priority: Priority = Priority.MEDIUM
    estimated_hours: float | None = None


class UpdateTaskRequest(BaseRequestDTO):
    task_id: str
    title: str
    description: str = ""
    category: TaskCategory
    project_id: str | None = None
    assignee_id: str | None
    planned_date: dt.date | None
    due_date: dt.date | None
    priority: Priority
    estimated_hours: float | None = None
    reason: str = ""


class ChangeStatusRequest(BaseRequestDTO):
    task_ids: list[str]
    status: TaskStatus
    waiting_for: str = ""


class TaskDateDTO(BaseDTO):
    task_id: str
    new_date: dt.date | None


class MoveTasksRequest(BaseRequestDTO):
    mode: MoveMode
    task_ids: list[str] = []
    target_date: dt.date | None = None  # PICK_DATE
    items: list[TaskDateDTO] = []  # EACH
    reason: str = ""


class MoveTasksResponse(BaseResponseDTO):
    message: str
    moved: int
    after_due: int
    first_new_date: dt.date | None = None


class AddNoteRequest(BaseRequestDTO):
    task_id: str
    content: str = ""


class GetTaskRequest(BaseRequestDTO):
    task_id: str
    team_view: bool = False  # BR-37: opened from a screen of the whole team, to look only


class NoteDTO(BaseDTO):
    author: str
    written_at: dt.datetime
    content: str


class DateChangeDTO(BaseDTO):
    changed_at: dt.datetime
    changed_by: str
    kind: DateKind
    old_date: dt.date
    new_date: dt.date
    reason: str
    is_undone: bool


class LinkDTO(BaseDTO):
    id: str
    name: str
    address: str
    is_web: bool
    added_by: str
    added_at: dt.datetime
    can_remove: bool


class TaskDetailResponse(BaseResponseDTO):
    options: FormOptionsDTO
    task: TaskRowDTO
    can_add_link: bool
    can_add_note: bool = True
    notes: list[NoteDTO]
    history: list[DateChangeDTO]
    links: list[LinkDTO]


class AddLinkRequest(BaseRequestDTO):
    task_id: str
    name: str = ""
    address: str = ""


class RemoveLinkRequest(BaseRequestDTO):
    link_id: str
