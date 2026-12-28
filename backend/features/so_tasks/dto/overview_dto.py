"""Input / output of the overview (UC-16, UC-17)."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, TaskRowDTO
from backend.features.so_tasks.models.enums import TaskCategory, TaskStatus


class OverviewRequest(BaseRequestDTO):
    date_from: dt.date | None = None  # None = first day of this month
    date_to: dt.date | None = None  # None = last day of this month
    member_id: str | None = None
    category: TaskCategory | None = None
    team_view: bool = False  # BR-37: ask to look only, open to every member; never for the Excel file


class CategoryCountDTO(BaseDTO):
    category: TaskCategory
    count: int


class MemberStatusCountDTO(BaseDTO):
    full_name: str  # "Tên (username)" when two members have the same name
    status: TaskStatus
    count: int


class MemberSummaryDTO(BaseDTO):
    full_name: str  # "Tên (username)" when two members have the same name
    total: int
    done: int
    open: int
    late: int
    on_time_percent: float | None
    ad_hoc: int
    recurring: int
    project: int
    hours: float
    overtime_hours: float = 0  # BR-53 declared for the days of the period


class OverviewResponse(BaseResponseDTO):
    options: FormOptionsDTO
    date_from: dt.date
    date_to: dt.date
    total: int
    done: int
    open: int
    late: int
    on_time_percent: float | None  # None is shown as "-"
    by_category: list[CategoryCountDTO]
    by_member_status: list[MemberStatusCountDTO]
    members: list[MemberSummaryDTO]  # the last row is "Cả team"
    late_tasks: list[TaskRowDTO]
