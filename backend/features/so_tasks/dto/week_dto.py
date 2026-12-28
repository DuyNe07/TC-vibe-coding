"""Input / output of the week table (UC-09)."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, OvertimeDTO, TaskRowDTO
from backend.features.so_tasks.models.enums import TaskCategory


class GetWeekRequest(BaseRequestDTO):
    any_day: dt.date | None = None  # any day of the week, None = today
    category: TaskCategory | None = None
    member_id: str | None = None  # managers only
    month: dt.date | None = None  # any day of a month: the answer also carries that month (BR-33)
    overtime_month: dt.date | None = None  # any day of a month: also the overtime of the team in it (BR-53)


class WeekDayDTO(BaseDTO):
    date: dt.date
    label: str
    holiday_name: str
    is_today: bool


class WeekCellDTO(BaseDTO):
    date: dt.date
    hours: float  # the whole day of the person, whatever the category filter
    overloaded: bool
    tasks: list[TaskRowDTO]
    limit_hours: float = 8  # BR-54
    overtime_hours: float = 0


class WeekRowDTO(BaseDTO):
    member_id: str
    full_name: str
    cells: list[WeekCellDTO]


class MonthDayDTO(BaseDTO):
    date: dt.date
    in_month: bool
    holiday_name: str
    is_today: bool
    tasks: list[TaskRowDTO]


class MonthDTO(BaseDTO):
    first: dt.date
    is_this_month: bool
    weeks: list[list[MonthDayDTO]]  # Monday to Friday, to Sunday when somebody works then (BR-54)
    task_count: int


class WeekResponse(BaseResponseDTO):
    options: FormOptionsDTO
    notice: str = ""
    monday: dt.date
    friday: dt.date
    is_this_week: bool
    days: list[WeekDayDTO]
    rows: list[WeekRowDTO]
    month: MonthDTO | None = None
    overtime: list[OvertimeDTO] = []
    task_count: int
