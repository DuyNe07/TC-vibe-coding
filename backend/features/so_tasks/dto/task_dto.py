"""Input / output of the use cases on tasks (UC-01 .. UC-08, UC-22, UC-23).

Requests carry no limits of their own: the business rules answer with the Vietnamese message."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, PersonTodayDTO, RiskDTO, TaskRowDTO
from backend.features.so_tasks.dto.email_dto import EmailActionDTO, TaskEmailDTO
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
    risks: list[RiskDTO] = []  # of the whole team, together with ``people``


class PartMoveDTO(BaseDTO):
    part_id: str  # a step, or a task without dated steps
    new_date: dt.date | None = None
    new_start: dt.time | None = None


class StepInputDTO(BaseDTO):
    id: str | None = None  # None = a new step
    title: str = ""
    assignee_id: str | None = None
    due_date: dt.date | None = None
    position: int | None = None  # None = keep its place, a new one goes last
    planned_date: dt.date | None = None  # BR-46
    start_time: dt.time | None = None
    estimated_hours: float | None = None


class AddTaskRequest(BaseRequestDTO):
    title: str = ""
    description: str = ""
    category: TaskCategory
    project_id: str | None = None
    assignee_id: str | None = None  # None = me
    co_worker_ids: list[str] | None = None  # BR-41, None = not said: they stay as they are
    planned_date: dt.date | None
    due_date: dt.date | None
    priority: Priority = Priority.MEDIUM
    estimated_hours: float | None = None
    start_time: dt.time | None = None
    steps: list[StepInputDTO] = []  # BR-42
    reason: str = ""  # BR-13, for the steps and the adjustments
    adjustments: list[PartMoveDTO] = []  # BR-47 new times of the other tasks in the way
    allow_clash: bool = False  # BR-47 "Vẫn để trùng"


class UpdateTaskRequest(BaseRequestDTO):
    """With ``email``: only the mail of the task (BR-61, BR-62), the other values are not looked at."""

    task_id: str
    email: EmailActionDTO | None = None
    title: str
    description: str = ""
    category: TaskCategory
    project_id: str | None = None
    assignee_id: str | None
    planned_date: dt.date | None
    due_date: dt.date | None
    priority: Priority
    estimated_hours: float | None = None
    co_worker_ids: list[str] | None = None  # BR-41, None = not said: they stay as they are
    reason: str = ""
    steps: list[StepInputDTO] = []  # BR-42 only the steps to add or change
    removed_steps: list[str] = []
    steps_done: dict[str, bool] = {}  # step id -> ticked
    start_time: dt.time | None = None
    adjustments: list[PartMoveDTO] = []  # BR-47 new times of the other tasks in the way
    allow_clash: bool = False  # BR-47 "Vẫn để trùng"
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between
    steps_stamp: str = ""  # the same for the steps, when their table or form is saved


class ChangeStatusRequest(BaseRequestDTO):
    task_ids: list[str]
    status: TaskStatus
    waiting_for: str = ""
    leave_steps: bool = False  # BR-42: finish although some steps are not done


class TaskDateDTO(BaseDTO):
    task_id: str
    new_date: dt.date | None


class MoveTasksRequest(BaseRequestDTO):
    mode: MoveMode
    task_ids: list[str] = []
    step_ids: list[str] = []  # BR-48
    target_date: dt.date | None = None  # PICK_DATE
    change_time: bool = False  # PICK_DATE: also give them ``target_time`` (None = no start any more)
    target_time: dt.time | None = None
    target_hours: float | None = None  # BR-50 for a task that has no duration yet
    items: list[TaskDateDTO] = []  # EACH
    reason: str = ""
    adjustments: list[PartMoveDTO] = []  # BR-47 new times of the other tasks in the way
    allow_clash: bool = False  # BR-47 "Vẫn để trùng"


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
    is_auto: bool = False


class StepDTO(BaseDTO):
    id: str
    title: str
    assignee_id: str | None
    assignee_name: str
    due_date: dt.date | None
    is_late: bool
    is_done: bool
    done_by: str
    done_at: dt.datetime | None
    planned_date: dt.date | None = None
    start_time: dt.time | None = None
    estimated_hours: float | None = None
    time_text: str = ""
    is_email: bool = False  # BR-61


class DateChangeDTO(BaseDTO):
    changed_at: dt.datetime
    changed_by: str
    kind: DateKind
    old_date: dt.date
    new_date: dt.date
    reason: str
    is_undone: bool
    step_title: str = ""
    old_time: dt.time | None = None
    new_time: dt.time | None = None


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
    can_edit_steps: bool = False
    steps: list[StepDTO] = []
    unplanned_hours: float = 0  # BR-46 of the steps left that have no day
    notes: list[NoteDTO]
    history: list[DateChangeDTO]
    links: list[LinkDTO]
    email: TaskEmailDTO | None = None  # the part "Email", when a step sends one
    steps_stamp: str = ""  # goes back when the steps are saved


class AddLinkRequest(BaseRequestDTO):
    task_id: str
    name: str = ""
    address: str = ""


class RemoveLinkRequest(BaseRequestDTO):
    link_id: str
