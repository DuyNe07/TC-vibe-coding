"""UC-06 and UC-08: one person in one pay period."""

from datetime import datetime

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
    updated_at: datetime | None = None  # last upload of HR, the same for everybody
