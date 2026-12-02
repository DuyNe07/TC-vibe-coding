"""DTOs of Screen 6: history import (UC-21..UC-23)."""

from datetime import date

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, EmptyRequest, FileDownloadDTO, UploadedFileDTO
from backend.features.daily_production_report.models.enums import HistoryFileKind, HistoryResult

__all__ = [
    "EmptyRequest",
    "FileDownloadDTO",
    "HistoryCommitResponse",
    "HistoryFileKind",
    "HistoryFileRequest",
    "HistoryPreviewResponse",
    "HistoryResult",
    "HistoryResultRowDTO",
    "UploadedFileDTO",
]


class HistoryFileRequest(BaseRequestDTO):
    file_kind: HistoryFileKind
    year: int = Field(default=2026, ge=2000, le=2100)  # only used by the legacy Knitting file (5.3)
    file: UploadedFileDTO


class HistoryResultRowDTO(BaseDTO):
    unit_name: str
    report_date: date | None = None
    result: str
    reason: str = ""


class HistoryPreviewResponse(BaseResponseDTO):
    rows: list[HistoryResultRowDTO] = Field(default_factory=list)
    total: int = 0
    new: int = 0
    overwrite: int = 0
    errors: int = 0
    date_from: date | None = None
    date_to: date | None = None


class HistoryCommitResponse(BaseResponseDTO):
    message: str
    created: int = 0
    overwritten: int = 0
    skipped: int = 0
