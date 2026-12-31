"""UC-04 and UC-05: the employee code + e-mail of the logged-in user."""

from backend.core.base import BaseRequestDTO, BaseResponseDTO


class MyProfileResponse(BaseResponseDTO):
    complete: bool
    employee_code: str = ""
    email: str = ""
    suggested_email: str = ""


class SaveMyProfileRequest(BaseRequestDTO):
    employee_code: str = ""
    email: str = ""
    accept_unknown: bool = False  # save a code no file contains yet


class SaveMyProfileResponse(BaseResponseDTO):
    saved: bool
    employee_code: str
    email: str
    name: str = ""
    team: str = ""
