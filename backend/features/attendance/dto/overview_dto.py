"""UC-07 and UC-09: everybody in one pay period."""

from datetime import date

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.attendance.dto.common_dto import ChangeDTO, OptionDTO


class OverviewRequest(BaseRequestDTO):
    period_key: str = ""  # "" = the newest one
    team: str = ""  # path of a unit, "" = everybody


class PersonRowDTO(BaseDTO):
    employee_code: str
    name: str
    team: str
    credit_days: float
    expected_days: float
    hr_paid_days: float | None
    leave_days: float
    missing_punch_days: int  # one punch missing, or no punch and no leave
    short_days: int
    shortfall_minutes: int
    late_days: int
    overtime_hours: float
    action_days: int
    active: bool


class DailyIssueDTO(BaseDTO):
    day: date
    missing_punch: int
    short: int


class TeamIssueDTO(BaseDTO):
    team: str
    people: int
    missing_punch: int
    short: int


class ArrivalDTO(BaseDTO):
    label: str
    count: int


class OverviewResponse(BaseResponseDTO):
    period: OptionDTO | None = None  # None: nothing uploaded yet
    periods: list[OptionDTO] = []
    teams: list[OptionDTO] = []
    people: list[PersonRowDTO] = []
    daily: list[DailyIssueDTO] = []
    team_issues: list[TeamIssueDTO] = []
    arrivals: list[ArrivalDTO] = []
    changes: list[ChangeDTO] = []
    data_date: date | None = None  # HR closed the newest figures on this day
