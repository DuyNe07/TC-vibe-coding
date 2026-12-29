"""DTOs of UC-15..UC-19 and UC-40 (yêu cầu tính giá, danh sách mã, nhận diện tên sợi)."""

from datetime import date, datetime
from decimal import Decimal

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.yarn_costing.dto.common_dto import YarnComponentDTO
from backend.features.yarn_costing.models.enums import FactoryCode, NsmMode, Technology, YarnOrigin, YarnStatus


class OldNameDTO(BaseDTO):
    name: str
    changed_by: str = ""
    changed_at: datetime | None = None
    reason: str = ""


class YarnDTO(BaseDTO):
    """Every field of 4.12 + is_locked."""

    id: str
    factory_code: FactoryCode
    yarn_code: str
    base_code: str
    revision_no: int = 0
    yarn_name: str
    yarn_group: str = ""
    count: Decimal | None = None
    loss_group_key: str = ""
    technology: Technology
    is_compact: bool = False
    packaging_code: str | None = None
    packaging_name: str = ""
    components: list[YarnComponentDTO] = []
    nsm: dict[str, Decimal] = {}
    nsm_mode: NsmMode | None = None
    reference_yarn_code: str | None = None
    nsm_warning_reason: str = ""
    adjust_reason: str = ""
    status: YarnStatus
    status_reasons: list[str] = []
    reject_reason: str = ""
    not_produced_reason: str = ""
    not_produced_by: str = ""
    not_produced_at: datetime | None = None
    origin: YarnOrigin
    requested_by: str = ""
    requested_at: datetime
    handled_by: str = ""
    handled_at: datetime | None = None
    first_priced_at: date | None = None
    last_calculated_at: datetime | None = None
    effective_date: date | None = None
    is_locked: bool = False
    pending_accounting_code: str | None = None  # BR-70: "Mã kế toán chờ"
    customer_name: str = ""  # 4.12 (bổ sung 2026-11-10)
    duplicate_reason: str = ""  # BR-78
    old_names: list[OldNameDTO] = []  # BR-105..BR-108 (bổ sung 2026-11-11)
    unknown_word_reason: str = ""
    name_mode: str = ""
    merged_accounting_codes: list[str] = []
    total_vnd: Decimal | None = None
    usd_per_kg: Decimal | None = None
    data_stamp: str = ""  # goes back with the save request


class YarnSummaryDTO(BaseDTO):
    yarn_code: str
    factory_code: FactoryCode
    base_code: str
    revision_no: int = 0
    yarn_name: str
    packaging_code: str | None = None
    status: YarnStatus
    origin: YarnOrigin
    requested_by: str = ""
    requested_at: datetime
    handled_by: str = ""
    handled_at: datetime | None = None
    reason: str = ""
    total_vnd: Decimal | None = None
    usd_per_kg: Decimal | None = None
    is_locked: bool = False
    first_priced_at: date | None = None
    loss_group_key: str = ""
    customer_name: str = ""  # bổ sung 2026-11-10
    duplicate_reason: str = ""
    data_stamp: str = ""  # goes back with the save request


class CreateYarnRequestRequest(BaseRequestDTO):
    factory_code: FactoryCode
    yarn_name: str
    packaging_code: str = ""
    customer_name: str = ""  # bổ sung 2026-11-10 (không bắt buộc)
    duplicate_reason: str = ""  # BR-78
    unknown_word_reason: str = ""  # BR-101 (bổ sung 2026-11-11)
    name_mode: str = ""  # BR-102: "Ghép" / "Gõ tay"


class UpdateYarnRequestRequest(BaseRequestDTO):
    yarn_code: str
    yarn_name: str
    packaging_code: str = ""
    customer_name: str | None = None  # bổ sung 2026-11-10: None = giữ nguyên
    unknown_word_reason: str = ""  # BR-101 (bổ sung 2026-11-11)
    name_mode: str = ""
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class CancelYarnRequestRequest(BaseRequestDTO):
    yarn_code: str
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class RejectYarnRequestRequest(BaseRequestDTO):
    yarn_code: str
    reason: str = ""
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class SetNotProducedRequest(BaseRequestDTO):
    """UC-47: mark (not_produced=True) or unmark a base code and all its NSM revisions."""

    yarn_code: str
    reason: str = ""
    not_produced: bool = True
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class NotProducedResponse(BaseResponseDTO):
    message: str
    yarn_codes: list[str] = []
    removed_line_count: int = 0
    priced_count: int = 0
    failed_count: int = 0


class YarnResponse(BaseResponseDTO):
    message: str
    yarn: YarnDTO


class ListYarnsRequest(BaseRequestDTO):
    factory_code: FactoryCode | None = None
    statuses: list[YarnStatus] | None = None
    date_from: date | None = None
    date_to: date | None = None
    keyword: str = ""
    origin: str | None = None
    oldest_first: bool = False


class YarnListResponse(BaseResponseDTO):
    items: list[YarnSummaryDTO] = []
    status_counts: dict[str, int] = {}


class AnalyzeYarnNameRequest(BaseRequestDTO):
    factory_code: FactoryCode
    yarn_name: str = ""


class YarnNameAnalysisResponse(BaseResponseDTO):
    valid: bool
    message: str = ""
    yarn_group: str = ""
    count: Decimal | None = None
    technology: Technology | None = None
    is_compact: bool = False
    loss_group_key: str = ""
    loss_group_exists: bool = False
    duplicate_code: str | None = None


class CheckRequestSubmitRequest(BaseRequestDTO):
    """UC-42: lý do khoá nút "Gửi yêu cầu" theo dữ liệu của xưởng đang chọn (không phụ thuộc người dùng)."""

    factory_code: FactoryCode | None = None


class RequestSubmitCheckResponse(BaseResponseDTO):
    allowed: bool
    reasons: list[str] = []
