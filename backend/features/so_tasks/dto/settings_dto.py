"""Input / output of the settings (UC-19, UC-20, UC-21)."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO


class MemberDTO(BaseDTO):
    id: str
    username: str
    full_name: str
    email: str
    receives_reminder: bool
    receives_summary: bool
    receives_weekly: bool = False  # BR-57
    is_lead: bool = False
    sort_order: int
    is_active: bool


class HolidayDTO(BaseDTO):
    id: str
    date: dt.date
    name: str


class SettingsResponse(BaseResponseDTO):
    members: list[MemberDTO]
    holidays: list[HolidayDTO]
    members_stamp: str = ""  # each table goes back with its own save request
    holidays_stamp: str = ""


class MemberInputDTO(BaseDTO):
    id: str | None = None  # None = a new member
    username: str | None = None
    full_name: str | None = None
    email: str | None = None
    receives_reminder: bool | None = None
    receives_summary: bool | None = None
    receives_weekly: bool | None = None
    is_lead: bool | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class SaveMembersRequest(BaseRequestDTO):
    rows: list[MemberInputDTO] = []
    data_stamp: str = ""  # of the stored rows the table was merged with; refused when they are not the newest ones


class HolidayInputDTO(BaseDTO):
    id: str | None = None
    date: dt.date | None = None
    name: str | None = None


class OvertimeInputDTO(BaseDTO):
    id: str | None = None  # None = a new day
    member_id: str | None = None  # None = me
    date: dt.date | None = None
    start_time: dt.time | None = None
    hours: float | None = None
    note: str = ""
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class SaveHolidaysRequest(BaseRequestDTO):
    """Either the complete holiday list, or one day of overtime: the holidays are not touched then."""

    rows: list[HolidayInputDTO] = []  # the complete list: a stored day that is missing is removed
    overtime: OvertimeInputDTO | None = None  # BR-53 add or change this one
    removed_overtime: str | None = None  # BR-53 take this one away
    data_stamp: str = ""  # of the stored rows the table was merged with; refused when they are not the newest ones
