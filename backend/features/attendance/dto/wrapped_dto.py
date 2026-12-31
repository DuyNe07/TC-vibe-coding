"""UC-10, UC-11: the Wrapped of the logged-in user."""

from datetime import date
from typing import Any

from backend.core.base import BaseResponseDTO


class MyWrappedResponse(BaseResponseDTO):
    employee_code: str = ""  # "" = the account has no employee code yet
    data: dict[str, Any] | None = None  # None: not created yet
    data_date: date | None = None
    outdated: bool = False  # HR closed newer figures since
