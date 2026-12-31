"""UC-06 and UC-08: one person in one pay period."""

from datetime import date

from backend.core.base import BaseRequestDTO, BaseResponseDTO
from backend.features.attendance.dto.common_dto import PersonViewDTO


class MyTimesheetRequest(BaseRequestDTO):
    """No employee code: it comes from the profile of the logged-in user."""

    period_key: str = ""  # "" = the newest one


class PersonTimesheetRequest(BaseRequestDTO):
    employee_code: str
    period_key: str = ""


class PersonTimesheetResponse(BaseResponseDTO):
    person: PersonViewDTO | None = None  # None: no attendance data for this code yet
    data_date: date | None = None  # HR closed the newest figures on this day, the same for everybody
