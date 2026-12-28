"""Input / output of the recurring tasks (UC-13, UC-14, UC-15)."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, EmptyRequest
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO
from backend.features.so_tasks.models.enums import Priority, RepeatKind, Weekday


class ListRecurringRequest(EmptyRequest):
    team_view: bool = False  # BR-37: ask to look only, open to every member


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


class RecurringListResponse(BaseResponseDTO):
    options: FormOptionsDTO
    items: list[RecurringRowDTO]


class SaveRecurringRequest(BaseRequestDTO):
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
