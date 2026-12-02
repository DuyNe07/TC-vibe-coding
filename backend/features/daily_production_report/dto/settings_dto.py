"""DTOs of Screen 5: settings (UC-15..UC-19, UC-26)."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, EmptyRequest
from backend.features.daily_production_report.dto.common_dto import ActionResponse

__all__ = [
    "ActionResponse",
    "EmptyRequest",
    "FixedTargetRowDTO",
    "HolidayRowDTO",
    "MailSettingsDTO",
    "NoteTemplateRowDTO",
    "SaveFixedTargetsRequest",
    "SaveHolidaysRequest",
    "SaveNoteTemplatesRequest",
    "SaveThresholdsRequest",
    "SettingsResponse",
    "ThresholdRowDTO",
]


class FixedTargetRowDTO(BaseDTO):
    unit_code: str
    item_code: str
    item_label: str = ""
    value: Decimal | None = None
    effective_from: date | None = None
    updated_by: str = ""
    unit_name: str = ""
    updated_at: datetime | None = None


class ThresholdRowDTO(BaseDTO):
    rule_code: str
    unit_name: str = ""
    indicator: str = ""
    comparison: str = ""
    value: Decimal | None = None
    active: bool = True
    key: str = ""  # unique id (BR-44 and BR-46 have two values); empty = rule_code
    value_unit: str = ""


class NoteTemplateRowDTO(BaseDTO):
    id: str | None = None
    text: str = ""
    unit_code: str | None = None  # None or "" = every unit ("Tất cả")
    active: bool = True


class HolidayRowDTO(BaseDTO):
    holiday_date: date
    name: str = ""


class MailSettingsDTO(BaseRequestDTO):
    greeting: str = ""
    intro_template: str = ""
    closing: str = ""
    signature: str = ""


class SettingsResponse(BaseResponseDTO):
    targets: list[FixedTargetRowDTO] = Field(default_factory=list)
    target_history: list[FixedTargetRowDTO] = Field(default_factory=list)
    thresholds: list[ThresholdRowDTO] = Field(default_factory=list)
    templates: list[NoteTemplateRowDTO] = Field(default_factory=list)
    holidays: list[HolidayRowDTO] = Field(default_factory=list)
    mail: MailSettingsDTO


class SaveFixedTargetsRequest(BaseRequestDTO):
    rows: list[FixedTargetRowDTO] = Field(default_factory=list)


class SaveThresholdsRequest(BaseRequestDTO):
    rows: list[ThresholdRowDTO] = Field(default_factory=list)


class SaveNoteTemplatesRequest(BaseRequestDTO):
    rows: list[NoteTemplateRowDTO] = Field(default_factory=list)


class SaveHolidaysRequest(BaseRequestDTO):
    rows: list[HolidayRowDTO] = Field(default_factory=list)
