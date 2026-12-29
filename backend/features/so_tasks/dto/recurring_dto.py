"""Input / output of the recurring tasks (UC-13, UC-14, UC-15)."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, EmptyRequest
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO
from backend.features.so_tasks.dto.email_dto import EmailTemplateDTO, EmailTemplateInputDTO
from backend.features.so_tasks.models.enums import Priority, RecurringAccess, RepeatKind, Weekday


class ListRecurringRequest(EmptyRequest):
    team_view: bool = False  # BR-37: ask to look only, open to every member


class RecurringStepDTO(BaseDTO):
    """One step of a declaration (BR-49)."""

    title: str = ""
    working_day: int | None = None  # monthly
    previous_day: int | None = None  # monthly: this day of the month before (BR-58)
    weekday: Weekday | None = None  # weekly
    template_id: str | None = None  # BR-59 the step sends this mail
    start_time: dt.time | None = None
    estimated_hours: float | None = None


class RecurringRowDTO(BaseDTO):
    id: str
    title: str
    description: str
    assignee_id: str
    assignee_name: str
    repeat: RepeatKind = RepeatKind.MONTHLY
    due_day: int
    due_working_day: int | None = None
    due_weekday: Weekday | None = None
    next_due_date: dt.date | None = None
    priority: Priority
    estimated_hours: float | None
    is_active: bool
    start_time: dt.time | None = None
    steps: list[RecurringStepDTO] = []
    total_hours: float | None = None  # of the steps, else ``estimated_hours``
    created_by_name: str = ""
    self_made: bool = False  # declared by who does it (BR-56)
    access: RecurringAccess = RecurringAccess.NONE
    data_stamp: str = ""  # goes back with the save request


class RecurringListResponse(BaseResponseDTO):
    options: FormOptionsDTO
    items: list[RecurringRowDTO]
    templates: list[EmailTemplateDTO] = []  # BR-59


class SaveRecurringRequest(BaseRequestDTO):
    """A declaration, or one prepared mail: no declaration is touched then."""

    template: EmailTemplateInputDTO | None = None  # BR-59
    recurring_id: str | None = None
    title: str = ""
    description: str = ""
    assignee_id: str | None = None
    repeat: RepeatKind = RepeatKind.MONTHLY
    due_day: int | None = None  # monthly
    due_working_day: int | None = None  # the N-th working day of the month (BR-44)
    due_weekday: Weekday | None = None  # weekly
    priority: Priority = Priority.MEDIUM
    estimated_hours: float | None = None
    is_active: bool = True
    start_time: dt.time | None = None
    steps: list[RecurringStepDTO] = []
    own: bool = False  # BR-56 a member saves their own declaration; without it only managers may
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between
