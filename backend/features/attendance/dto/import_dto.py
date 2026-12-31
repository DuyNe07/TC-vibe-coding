"""UC-01 .. UC-03: load the files of HR."""

from datetime import date, datetime

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.attendance.dto.common_dto import ChangeDTO


class ImportFilesRequest(BaseRequestDTO):
    files: list[UploadedFileDTO] = Field(min_length=1)
    data_date: date | None = None  # None: the last day of each file


class FileResultDTO(BaseDTO):
    filename: str
    kind: str = ""
    period: str = ""
    first_day: date | None = None
    last_day: date | None = None
    data_date: date | None = None
    employee_count: int = 0
    new_days: int = 0
    changed_days: int = 0
    same_days: int = 0
    older_days: int = 0
    clashes: int = 0  # days another file of this upload, closed on the same day, tells differently
    error: str = ""


class ImportFilesResponse(BaseResponseDTO):
    files: list[FileResultDTO]
    changes: list[ChangeDTO]  # at most CHANGES_SHOWN
    change_count: int


class ImportHistoryDTO(BaseDTO):
    uploaded_at: datetime
    uploaded_by: str
    kind: str
    filename: str
    first_day: date
    last_day: date
    data_date: date
    employee_count: int
    new_days: int
    changed_days: int
    older_days: int


class ImportHistoryResponse(BaseResponseDTO):
    items: list[ImportHistoryDTO]
