"""E-mail of the app (extension 2026-12-03): Screen 16 "Email người nhận", Screen 17 "Lịch sử email", the "Email của
tôi" box of Screen 3 and the "Gửi email" window (UC-90..UC-96)."""

from datetime import date, datetime
from typing import Literal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.woven_costing.dto.quote_dto import SalesQuoteRequest


class RecipientRowDTO(BaseDTO):
    username: str
    display_name: str = ""
    roles: str = ""
    email: str = ""
    updated_by_name: str = ""
    updated_at: datetime | None = None


class RecipientListResponse(BaseResponseDTO):
    rows: list[RecipientRowDTO] = Field(default_factory=list)


class SaveRecipientEmailRequest(BaseRequestDTO):
    username: str = Field(min_length=1, max_length=120)
    email: str = Field(default="", max_length=300)


class DeleteRecipientEmailRequest(BaseRequestDTO):
    username: str = Field(min_length=1, max_length=120)


class EmailTypeSettingDTO(BaseDTO):
    code: str
    label: str
    enabled: bool = True


class MyEmailSettingsResponse(BaseResponseDTO):
    username: str = ""
    display_name: str = ""
    email: str = ""
    types: list[EmailTypeSettingDTO] = Field(default_factory=list)
    copy_on_submit: bool = False  # BR-191 "Nhận bản sao khi tôi gửi duyệt"


class SaveMyEmailSettingsRequest(BaseRequestDTO):
    email: str = Field(default="", max_length=300)
    disabled: list[str] = Field(default_factory=list)  # codes "E-01".. switched off
    copy_on_submit: bool = False  # BR-191


class RecipientOptionDTO(BaseDTO):
    username: str
    display_name: str
    email: str


class RecipientOptionsResponse(BaseResponseDTO):
    rows: list[RecipientOptionDTO] = Field(default_factory=list)


class SendManualEmailRequest(BaseRequestDTO):
    """UC-94: F-18 (báo giá cho Sales, ``quote``) or F-09 (phiếu gia công, ``job_id``)."""

    kind: Literal["F-18", "F-09"]
    job_id: str = ""
    quote: SalesQuoteRequest | None = None
    usernames: list[str] = Field(default_factory=list)
    addresses: list[str] = Field(default_factory=list)
    cc: list[str] = Field(default_factory=list)
    message: str = Field(default="", max_length=5000)


class EmailLogRequest(BaseRequestDTO):
    date_from: date | None = None
    date_to: date | None = None
    email_type: str = ""
    status: str = ""
    text: str = Field(default="", max_length=200)


class EmailLogRowDTO(BaseDTO):
    id: str
    sent_at: datetime
    email_type: str
    type_label: str
    subject: str
    recipients: str = ""
    skipped: str = ""
    document: str = ""
    attachment: str = ""
    message: str = ""
    status: str
    error: str = ""
    sent_by_name: str = ""
    sent_from: str = ""
    resent: bool = False
    can_resend: bool = False


class EmailLogResponse(BaseResponseDTO):
    rows: list[EmailLogRowDTO] = Field(default_factory=list)
    type_options: list[EmailTypeSettingDTO] = Field(default_factory=list)


class ResendEmailRequest(BaseRequestDTO):
    log_id: str = Field(min_length=1)
