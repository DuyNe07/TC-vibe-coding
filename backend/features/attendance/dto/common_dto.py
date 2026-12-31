"""DTOs shared by several use cases."""

from datetime import date

from backend.core.base import BaseDTO
from backend.features.attendance.models.day_result import PeriodSummary
from backend.features.attendance.models.enums import DayStatus, FileKind

__all__ = ["ChangeDTO", "DayDTO", "DayStatus", "FileKind", "OptionDTO", "PeriodSummary", "PersonViewDTO", "TrendDTO"]


class OptionDTO(BaseDTO):
    key: str
    label: str


class ChangeDTO(BaseDTO):
    employee_code: str
    name: str
    day: date
    source: str
    before: str
    after: str
    data_day: str  # HR closed the figures in use on this day: "15/12"
    note: str


class DayDTO(BaseDTO):
    day: date
    weekday: str
    status: DayStatus
    label: str
    times: str  # "07:53 – 17:08"
    shift_times: str
    hours_text: str  # "Đi làm 4 giờ, Nghỉ phép 5 giờ"
    note: str  # a few words: "Bù phép", "Hụt phép"
    time_in: str  # "07:53", "--:--" when only the other punch exists, "" without punches
    time_out: str
    work_hours: float
    leave_hours: float  # paid by the company
    other_leave_hours: float  # social insurance, unpaid
    overtime_hours: float
    required_hours: float
    arrival: int | None  # minutes before (+) or after (-) the start of the shift
    needs_action: bool


class TrendDTO(BaseDTO):
    period: str
    credit_days: float
    leave_days: float
    action_days: int
    shortfall_minutes: int


class PersonViewDTO(BaseDTO):
    employee_code: str
    name: str
    team: str
    period: OptionDTO
    periods: list[OptionDTO]
    days: list[DayDTO]
    summary: PeriodSummary
    headline: str
    insights: list[str]
    trend: list[TrendDTO]
    hr_text: str  # the totals of HR in one sentence, "" when no summary file covers the period
    provisional: bool  # days with the machine file only
    no_machine: bool  # days with the file of HR only
