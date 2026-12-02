"""DTOs of Screens 3 and 4: report, approval, mail, log, report days (UC-08, UC-10..UC-14, UC-24, UC-27)."""

from datetime import date, datetime

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, FileDownloadDTO
from backend.features.daily_production_report.dto.common_dto import ActionResponse, ReportDateRequest

__all__ = [
    "ActionLogResponse",
    "ActionLogRowDTO",
    "ActionResponse",
    "DailyReportResponse",
    "FileDownloadDTO",
    "ListReportDaysRequest",
    "MailContentResponse",
    "ReopenReportRequest",
    "ReportDateRequest",
    "ReportDayRowDTO",
    "ReportDaysResponse",
    "ReportSectionDTO",
    "ReportTableDTO",
    "SaveSectionNoteRequest",
]


class ReportTableDTO(BaseDTO):
    title: str = ""
    columns: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)


class ReportSectionDTO(BaseDTO):
    number: int
    name: str
    heading: str
    tables: list[ReportTableDTO] = Field(default_factory=list)
    note: str = ""
    note_edited: bool = False


class DailyReportResponse(BaseResponseDTO):
    report_date: date | None = None
    is_rest_day: bool = False
    status: str = ""
    subject: str = ""
    sections: list[ReportSectionDTO] = Field(default_factory=list)
    missing_units: list[str] = Field(default_factory=list)
    approved_by: str = ""
    approved_at: datetime | None = None
    reopen_reason: str = ""
    reopened_by: str = ""
    reopened_at: datetime | None = None
    viewable: bool = False
    message: str = ""


class SaveSectionNoteRequest(BaseRequestDTO):
    report_date: date
    section_number: int = Field(ge=1, le=6)
    text: str | None = None  # None = use the units' notes again (BR-55)


class ReopenReportRequest(BaseRequestDTO):
    report_date: date
    reason: str = ""


class MailContentResponse(BaseResponseDTO):
    subject: str = ""
    body: str = ""
    can_copy: bool = False
    message: str = ""


class ActionLogRowDTO(BaseDTO):
    at: datetime
    username: str = ""
    action: str
    unit_name: str = ""
    detail: str = ""


class ActionLogResponse(BaseResponseDTO):
    rows: list[ActionLogRowDTO] = Field(default_factory=list)


class ListReportDaysRequest(BaseRequestDTO):
    limit: int = Field(default=30, ge=1, le=366)


class ReportDayRowDTO(BaseDTO):
    report_date: date
    status: str
    approved_by: str = ""


class ReportDaysResponse(BaseResponseDTO):
    rows: list[ReportDayRowDTO] = Field(default_factory=list)
    latest_viewable: date | None = None
