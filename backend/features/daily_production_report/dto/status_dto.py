"""DTOs of Screen 2: submission status and return (UC-07, UC-09)."""

from datetime import date, datetime

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.daily_production_report.dto.common_dto import ActionResponse, ReportDateRequest

__all__ = ["ActionResponse", "ReportDateRequest", "ReturnEntryRequest", "SubmissionRowDTO", "SubmissionStatusResponse"]


class SubmissionRowDTO(BaseDTO):
    unit_code: str
    unit_name: str
    status_label: str
    first_submitted_at: datetime | None = None
    last_edited_at: datetime | None = None
    last_edited_by: str = ""
    has_breach: bool = False
    return_reason: str = ""


class SubmissionStatusResponse(BaseResponseDTO):
    report_date: date
    is_rest_day: bool = False
    deadline: datetime | None = None
    report_status: str = ""
    counts: dict[str, int] = Field(default_factory=dict)
    rows: list[SubmissionRowDTO] = Field(default_factory=list)
    message: str = ""


class ReturnEntryRequest(BaseRequestDTO):
    report_date: date
    unit_code: str
    reason: str = ""
