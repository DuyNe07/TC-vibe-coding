"""DTOs shared by several use cases."""

from datetime import date

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO


class ReportDateRequest(BaseRequestDTO):
    """A report date; None = the default date (BR-05)."""

    report_date: date | None = None


class ActionResponse(BaseResponseDTO):
    message: str


class UnitOptionDTO(BaseDTO):
    code: str
    name: str
