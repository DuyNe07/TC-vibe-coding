"""E-mail of the app (extension 2026-12-03): Screen 16 "Email người nhận", Screen 17 "Lịch sử email", the "Email của
tôi" box of Screen 3 and the "Gửi email" window (UC-90..UC-96)."""

from datetime import date, datetime
from typing import Literal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.woven_costing.dto.quote_dto import SalesQuoteRequest
from backend.features.woven_costing.models.enums import ReportDepartment


class RecipientRowDTO(BaseDTO):
    username: str
    display_name: str = ""
    roles: str = ""
    email: str = ""
    updated_by_name: str = ""
    updated_at: datetime | None = None
    data_stamp: str = ""  # goes back with the save request


class RecipientListResponse(BaseResponseDTO):
    rows: list[RecipientRowDTO] = Field(default_factory=list)


class SaveRecipientEmailRequest(BaseRequestDTO):
    username: str = Field(min_length=1, max_length=120)
    email: str = Field(default="", max_length=300)
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class DeleteRecipientEmailRequest(BaseRequestDTO):
    username: str = Field(min_length=1, max_length=120)
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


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


# ---- 2026-12-28 recipients of the revenue report (UC-112, UC-113) -----------------------------------------------------
class ReportRecipientLineDTO(BaseDTO):
    """BR-227 one line of the window "Email sẽ gửi cho"; ``note`` = why the person can not be chosen."""

    key: str
    name: str
    email: str = ""
    cc: bool = False
    me: bool = False
    checked: bool = True
    note: str = ""


class ReportRecipientsResponse(BaseResponseDTO):
    department: ReportDepartment
    configured: bool = False  # False = the list by role
    lines: list[ReportRecipientLineDTO] = Field(default_factory=list)


class RecipientPersonDTO(BaseDTO):
    username: str
    display_name: str
    email: str = ""


class ReportRecipientSettingDTO(BaseDTO):
    """BR-226 the list of one department (by role when not ``configured``)."""

    department: ReportDepartment
    configured: bool = False
    to_users: list[str] = Field(default_factory=list)
    to_addresses: list[str] = Field(default_factory=list)
    cc_users: list[str] = Field(default_factory=list)
    cc_addresses: list[str] = Field(default_factory=list)
    updated_by_name: str = ""
    updated_at: datetime | None = None
    data_stamp: str = ""  # goes back with the save request


class ReportRecipientSettingsResponse(BaseResponseDTO):
    rows: list[ReportRecipientSettingDTO] = Field(default_factory=list)
    people: list[RecipientPersonDTO] = Field(default_factory=list)


class SaveReportRecipientsRequest(BaseRequestDTO):
    department: ReportDepartment
    to_users: list[str] = Field(default_factory=list, max_length=300)
    to_addresses: list[str] = Field(default_factory=list, max_length=300)
    cc_users: list[str] = Field(default_factory=list, max_length=300)
    cc_addresses: list[str] = Field(default_factory=list, max_length=300)
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class ResetReportRecipientsRequest(BaseRequestDTO):
    department: ReportDepartment
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between
