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


class MemberInputDTO(BaseDTO):
    id: str | None = None  # None = a new member
    username: str | None = None
    full_name: str | None = None
    email: str | None = None
    receives_reminder: bool | None = None
    receives_summary: bool | None = None
    is_lead: bool | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class SaveMembersRequest(BaseRequestDTO):
    rows: list[MemberInputDTO] = []


class HolidayInputDTO(BaseDTO):
    id: str | None = None
    date: dt.date | None = None
    name: str | None = None


class SaveHolidaysRequest(BaseRequestDTO):
    rows: list[HolidayInputDTO] = []  # the complete list: a stored day that is missing is removed
