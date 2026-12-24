"""Input / output of the recurring tasks (UC-13, UC-14, UC-15)."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO
from backend.features.so_tasks.models.enums import Priority


class RecurringRowDTO(BaseDTO):
    id: str
    title: str
    description: str
    assignee_id: str
    assignee_name: str
    due_day: int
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
    due_day: int | None = None
    priority: Priority = Priority.MEDIUM
    estimated_hours: float | None = None
    is_active: bool = True
