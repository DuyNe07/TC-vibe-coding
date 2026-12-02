"""DTOs of Screen 1: entry form (UC-01..UC-06, UC-25)."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, FileDownloadDTO, UploadedFileDTO
from backend.features.daily_production_report.dto.common_dto import ActionResponse, UnitOptionDTO

__all__ = [
    "ActionResponse",
    "DyeingPlanDTO",
    "EntryFormResponse",
    "EntryRowDTO",
    "FileDownloadDTO",
    "NoProductionRequest",
    "OpenEntryFormRequest",
    "PreviewEntryRequest",
    "PreviewEntryResponse",
    "ReadSewingFileRequest",
    "ReadSewingFileResponse",
    "SaveDyeingPlanRequest",
    "SewingTemplateRequest",
    "SubmitEntryRequest",
    "UnitOptionDTO",
    "UploadedFileDTO",
]


class OpenEntryFormRequest(BaseRequestDTO):
    unit_code: str | None = None
    report_date: date | None = None


class EntryRowDTO(BaseDTO):
    """One row of the entry table: a cell to fill (editable) or a calculated row (read-only)."""

    field: str
    label: str
    group: str = ""
    actual: Decimal | None = None
    target: Decimal | None = None
    percent: Decimal | None = None
    unit: str = ""
    editable: bool = True
    breach: bool = False
    decimals: int = 0
    is_percent: bool = False
    required: bool = True


class DyeingPlanDTO(BaseDTO):
    month: str
    dyeing_total_kg: Decimal
    presetting_total_kg: Decimal
    finishing_total_kg: Decimal
    inbound_total_kg: Decimal
    working_days: Decimal
    daily_dyeing_kg: Decimal | None = None
    daily_presetting_kg: Decimal | None = None
    daily_finishing_kg: Decimal | None = None
    daily_inbound_kg: Decimal | None = None


class EntryFormResponse(BaseResponseDTO):
    allowed_units: list[UnitOptionDTO] = Field(default_factory=list)
    unit_code: str | None = None
    unit_name: str = ""
    report_date: date | None = None
    is_rest_day: bool = False
    deadline: datetime | None = None
    status: str = ""
    status_label: str = ""
    is_late: bool = False
    first_submitted_at: datetime | None = None
    last_edited_at: datetime | None = None
    last_edited_by: str = ""
    report_status: str = ""
    locked: bool = False
    return_reason: str = ""
    no_production_reason: str = ""
    rows: list[EntryRowDTO] = Field(default_factory=list)
    note: str = ""
    note_templates: list[str] = Field(default_factory=list)
    selected_templates: list[str] = Field(default_factory=list)
    extra_note: str = ""
    breaches: list[str] = Field(default_factory=list)
    is_sewing: bool = False
    is_dyeing_hcm: bool = False
    dyeing_plan: DyeingPlanDTO | None = None
    message: str = ""
    already_submitted: bool = False  # True -> the send button reads "Lưu thay đổi"


class PreviewEntryRequest(BaseRequestDTO):
    unit_code: str
    report_date: date
    values: dict[str, Decimal | None] = Field(default_factory=dict)


class PreviewEntryResponse(BaseResponseDTO):
    rows: list[EntryRowDTO] = Field(default_factory=list)
    breaches: list[str] = Field(default_factory=list)


class SubmitEntryRequest(BaseRequestDTO):
    unit_code: str
    report_date: date
    values: dict[str, Decimal | None] = Field(default_factory=dict)
    selected_templates: list[str] = Field(default_factory=list)
    extra_note: str = ""
    from_file: bool = False


class NoProductionRequest(BaseRequestDTO):
    unit_code: str
    report_date: date
    reason: str = ""


class SewingTemplateRequest(BaseRequestDTO):
    unit_code: str


class ReadSewingFileRequest(BaseRequestDTO):
    unit_code: str
    file: UploadedFileDTO


class ReadSewingFileResponse(BaseResponseDTO):
    values: dict[str, Decimal | None] = Field(default_factory=dict)
    message: str = ""


class SaveDyeingPlanRequest(BaseRequestDTO):
    month: str = Field(pattern=r"^\d{4}-\d{2}$")
    dyeing_total_kg: Decimal
    presetting_total_kg: Decimal
    finishing_total_kg: Decimal
    inbound_total_kg: Decimal
    working_days: Decimal
