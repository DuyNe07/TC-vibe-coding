"""Requests / responses of phase 2 (2026-12-03): chemical price list (Screen 12), chemical quotes (Screen 13), item
quotes (Screen 14), quote requests (Screen 15) and the quote picker of Screens 2 / 8 (UC-72..UC-89)."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.woven_costing.dto.costsheet_dto import QuoteItemsDTO, QuotePickDTO
from backend.features.woven_costing.models.enums import (
    Currency,
    DyeBath,
    QuoteKind,
    QuoteRequestKind,
    QuoteRequestStatus,
    QuoteSource,
    QuoteStatus,
    ReviewDocType,
)

__all__ = [
    "Currency",
    "DyeBath",
    "QuoteKind",
    "QuoteRequestKind",
    "QuoteRequestStatus",
    "QuoteSource",
    "QuoteStatus",
    "ReviewDocType",
]
ZERO = Decimal(0)


class QuoteTarget(StrEnum):
    CHEMICAL = "Báo giá hóa chất"
    ITEM = "Báo giá từng mặt hàng"


class ReviewAction(StrEnum):
    APPROVE = "Duyệt"
    RETURN = "Trả lại"
    STOP = "Ngưng dùng"


class RequestAction(StrEnum):
    TAKE = "Nhận làm"
    USE_EXISTING = "Dùng giá có sẵn"
    REJECT = "Từ chối"
    CANCEL = "Hủy yêu cầu"


# ---- 4.32 chemical price list (Screen 12) --------------------------------------------------------------------------
class ChemicalRowDTO(BaseDTO):
    name: str
    short_name: str = ""
    base_price: Decimal = ZERO
    currency: Currency = Currency.VND
    price_per_kg: Decimal = ZERO
    unit: str = ""
    supplier: str = ""
    month: str = ""


class BlendPartDTO(BaseDTO):
    chemical: str = ""
    parts: Decimal | None = None


class BlendDTO(BaseDTO):
    name: str = ""
    parts: list[BlendPartDTO] = Field(default_factory=list)
    price_per_kg: Decimal | None = None


class PriceListSummaryDTO(BaseDTO):
    id: str
    price_list_code: str
    effective_from: date
    exchange_rate: Decimal
    file_name: str = ""
    uploaded_by_name: str = ""
    row_count: int = 0
    usd_count: int = 0


class PriceListRequest(BaseRequestDTO):
    price_list_id: str | None = None  # None = the list in force today


class PriceListResponse(BaseResponseDTO):
    lists: list[PriceListSummaryDTO] = Field(default_factory=list)
    current: PriceListSummaryDTO | None = None
    rows: list[ChemicalRowDTO] = Field(default_factory=list)
    blends: list[BlendDTO] = Field(default_factory=list)
    can_edit: bool = False
    default_rate: Decimal | None = None
    data_stamp: str = ""  # goes back with the save request


class PriceFileRequest(BaseRequestDTO):
    file: UploadedFileDTO
    effective_from: date
    exchange_rate: Decimal | None = None
    note: str = Field(default="", max_length=300)


class PriceChangeDTO(BaseDTO):
    name: str
    old_price: Decimal | None = None
    new_price: Decimal | None = None


class PriceFilePreviewResponse(BaseResponseDTO):
    row_count: int = 0
    usd_count: int = 0
    added: int = 0
    removed: int = 0
    changes: list[PriceChangeDTO] = Field(default_factory=list)
    affected_quotes: int = 0
    warnings: list[str] = Field(default_factory=list)
    rows: list[ChemicalRowDTO] = Field(default_factory=list)
    exchange_rate: Decimal = ZERO
    message: str = ""


class SaveBlendsRequest(BaseRequestDTO):
    price_list_id: str
    blends: list[BlendDTO] = Field(default_factory=list)
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


# ---- 4.33 chemical quotes (Screen 13) ------------------------------------------------------------------------------
class RecipeLineDTO(BaseDTO):
    chemical: str = ""
    amount: Decimal | None = None
    unit: str = ""
    bath: str = ""


class QuoteLayerDTO(BaseDTO):
    glue_gy: Decimal | None = None
    lines: list[RecipeLineDTO] = Field(default_factory=list)


class LineResultDTO(BaseDTO):
    chemical: str = ""
    quantity: Decimal = ZERO
    unit_price: Decimal = ZERO
    amount: Decimal = ZERO
    missing: bool = False


class LayerResultDTO(BaseDTO):
    lines: list[LineResultDTO] = Field(default_factory=list)
    total: Decimal = ZERO


class QuoteResultDTO(BaseDTO):
    calculated: bool = False
    layers: list[LayerResultDTO] = Field(default_factory=list)
    extras: list[LineResultDTO] = Field(default_factory=list)
    price_vnd: Decimal | None = None
    price_usd: Decimal | None = None
    incomplete: bool = False
    missing_chemicals: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    price_list_code: str = ""
    exchange_rate: Decimal | None = None


class ChemicalQuoteInputDTO(BaseDTO):
    """What the quoter types (UC-76); ``id`` = the version being edited, None = new code."""

    id: str | None = None
    kind: QuoteKind = QuoteKind.COATING
    customer_name: str = ""
    tc_item: str = ""
    sy_item: str = ""
    treatment: str = ""
    process: str = ""
    stage: str = ""
    machine: str = ""
    speed: str = ""
    viscosity: str = ""
    note: str = ""
    note2: str = ""
    width_inch: Decimal | None = None
    glue_g_m2: Decimal | None = None
    yards_per_100l: Decimal | None = None
    manual_price_vnd: Decimal | None = None
    item_code: str = ""
    color: str = ""
    recipe_no: str = ""
    standard_process: str = ""
    weight_g_m: Decimal | None = None
    updated_on: date | None = None
    request_no: str = ""
    layers: list[QuoteLayerDTO] = Field(default_factory=list)


class ChemicalQuoteDTO(ChemicalQuoteInputDTO):
    quote_code: str = ""
    version: int = 1
    status: QuoteStatus = QuoteStatus.DRAFT
    source: QuoteSource = QuoteSource.APP
    result: QuoteResultDTO = Field(default_factory=QuoteResultDTO)
    file_price_vnd: Decimal | None = None
    created_by_name: str = ""
    approved_by_name: str = ""
    approved_at: datetime | None = None
    return_reason: str = ""
    in_use: bool = False  # the version Sales use now (BR-137)


class ChemicalQuoteRequest(BaseRequestDTO):
    quote: ChemicalQuoteInputDTO
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class GetQuoteRequest(BaseRequestDTO):
    quote_id: str


class ChemicalQuoteResponse(BaseResponseDTO):
    quote: ChemicalQuoteDTO
    versions: list[ChemicalQuoteDTO] = Field(default_factory=list)
    actions: list[ReviewAction | str] = Field(default_factory=list)
    editable: bool = False
    warnings: list[str] = Field(default_factory=list)
    message: str = ""
    data_stamp: str = ""  # goes back with the save request


class ChemicalQuoteListRequest(BaseRequestDTO):
    kind: QuoteKind = QuoteKind.COATING
    text: str = ""  # SY name / item / code
    customer: str = ""
    treatment: str = ""
    status: QuoteStatus | None = None


class ChemicalQuoteListResponse(BaseResponseDTO):
    rows: list[ChemicalQuoteDTO] = Field(default_factory=list)
    counts: dict[str, int] = Field(default_factory=dict)
    can_edit: bool = False
    can_approve: bool = False
    can_import: bool = False
    staff: bool = False
    customers: list[str] = Field(default_factory=list)
    chemical_names: list[str] = Field(default_factory=list)
    standard_processes: list[str] = Field(default_factory=list)


class QuoteFileRequest(BaseRequestDTO):
    file: UploadedFileDTO
    customer_map: dict[str, str] = Field(default_factory=dict)  # written name -> customer ("" = all customers)


class QuoteDiffDTO(BaseDTO):
    code: str
    kind: QuoteKind
    sy_item: str = ""
    file_price: Decimal | None = None
    app_price: Decimal | None = None
    difference: Decimal | None = None
    reason: str = ""


class QuoteFileResponse(BaseResponseDTO):
    counts: dict[str, int] = Field(default_factory=dict)
    total: int = 0
    differences: list[QuoteDiffDTO] = Field(default_factory=list)
    unmatched: list[str] = Field(default_factory=list)
    customers: list[str] = Field(default_factory=list)
    incomplete: int = 0
    skipped: int = 0
    warnings: list[str] = Field(default_factory=list)
    message: str = ""


class SubmitQuotesRequest(BaseRequestDTO):
    target: QuoteTarget
    quote_ids: list[str] = Field(default_factory=list)


class ReviewQuotesRequest(BaseRequestDTO):
    target: QuoteTarget
    action: ReviewAction
    quote_ids: list[str] = Field(default_factory=list)
    reason: str = ""
    data_stamp: str = ""  # stored version of the ONE quote opened on screen; not sent for rows ticked in the list


class QuoteActionResponse(BaseResponseDTO):
    message: str
    email_note: str = ""  # e-mail extension 2026-12-03: "Đã gửi email cho <n> người."
    email_warning: str = ""  # BR-152
    failed: list[str] = Field(default_factory=list)


class RepriceRequest(BaseRequestDTO):
    target: QuoteTarget = QuoteTarget.CHEMICAL
    quote_ids: list[str] = Field(default_factory=list)


class RepriceRowDTO(BaseDTO):
    id: str
    code: str
    label: str = ""
    old_price: Decimal | None = None
    new_price: Decimal | None = None
    difference: Decimal | None = None
    percent: Decimal | None = None


class RepriceResponse(BaseResponseDTO):
    rows: list[RepriceRowDTO] = Field(default_factory=list)
    price_list_code: str = ""
    message: str = ""


class SalesQuoteRequest(BaseRequestDTO):
    """UC-81 order info + the quote codes."""

    order_no: str = ""
    customer: str = ""
    item_code: str = ""
    quantity: Decimal | None = None
    unit: str = "mét"
    process: str = ""
    codes: list[str] = Field(default_factory=list)


# ---- 4.34 item quotes (Screen 14) ----------------------------------------------------------------------------------
class StageChemicalDTO(BaseDTO):
    chemical: str = ""
    concentration: str = ""
    amount: Decimal | None = None


class ItemStageDTO(BaseDTO):
    workshop: str = ""
    stage: str = ""
    minutes: Decimal | None = None
    output_m: Decimal | None = Decimal(1000)
    loss_rate: Decimal | None = None
    divide_shrink: bool | None = None
    quote_code: str = ""
    chemicals: list[StageChemicalDTO] = Field(default_factory=list)
    note: str = ""


class StageChemicalResultDTO(BaseDTO):
    chemical: str = ""
    per_m: Decimal = ZERO
    unit_price: Decimal = ZERO
    unit: str = ""
    amount: Decimal = ZERO
    missing: bool = False


class ItemStageResultDTO(BaseDTO):
    label: str = ""
    loss_rate: Decimal = ZERO
    divide_shrink: bool = True
    items: QuoteItemsDTO = Field(default_factory=QuoteItemsDTO)
    chemicals: list[StageChemicalResultDTO] = Field(default_factory=list)
    total: Decimal = ZERO
    usd: Decimal | None = None


class ItemQuoteResultDTO(BaseDTO):
    calculated: bool = False
    shrinkage: Decimal = ZERO
    stages: list[ItemStageResultDTO] = Field(default_factory=list)
    items: QuoteItemsDTO = Field(default_factory=QuoteItemsDTO)
    total: Decimal = ZERO
    usd: Decimal | None = None
    norm_set_code: str = ""
    price_list_code: str = ""
    exchange_rate: Decimal | None = None
    missing_chemicals: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class ItemQuoteInputDTO(BaseDTO):
    id: str | None = None
    item_code: str = ""
    oc_no: str = ""
    customer_name: str = ""
    sy_item: str = ""
    weft_density_greige: Decimal | None = None
    weft_density_finished: Decimal | None = None
    quote_date: date | None = None
    process_text: str = ""
    note: str = ""
    request_no: str = ""
    stages: list[ItemStageDTO] = Field(default_factory=list)


class ItemQuoteDTO(ItemQuoteInputDTO):
    item_quote_no: str = ""
    version: int = 1
    status: QuoteStatus = QuoteStatus.DRAFT
    result: ItemQuoteResultDTO = Field(default_factory=ItemQuoteResultDTO)
    created_by_name: str = ""
    approved_by_name: str = ""
    approved_at: datetime | None = None
    return_reason: str = ""
    in_use: bool = False


class StageOptionDTO(BaseDTO):
    workshop: str
    stage: str
    name: str = ""
    loss_rate: Decimal = ZERO
    divide_shrink: bool = True


class ItemQuoteRequest(BaseRequestDTO):
    quote: ItemQuoteInputDTO
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class ItemQuoteResponse(BaseResponseDTO):
    quote: ItemQuoteDTO
    versions: list[ItemQuoteDTO] = Field(default_factory=list)
    actions: list[ReviewAction | str] = Field(default_factory=list)
    editable: bool = False
    stage_options: list[StageOptionDTO] = Field(default_factory=list)
    chemical_names: list[str] = Field(default_factory=list)
    quote_codes: list[str] = Field(default_factory=list)
    message: str = ""
    data_stamp: str = ""  # goes back with the save request


class ItemQuoteListRequest(BaseRequestDTO):
    text: str = ""  # number / item / OC
    customer: str = ""
    status: QuoteStatus | None = None
    date_from: date | None = None
    date_to: date | None = None


class ItemQuoteListResponse(BaseResponseDTO):
    rows: list[ItemQuoteDTO] = Field(default_factory=list)
    can_edit: bool = False
    can_approve: bool = False


# ---- UC-85 / UC-86 picker of Screens 2 / 8 -------------------------------------------------------------------------
class QuoteOptionsRequest(BaseRequestDTO):
    kind: QuoteKind | None = None  # None = item quotes (BR-143)
    tcfno: str = ""
    customer: str = ""


class QuoteOptionDTO(BaseDTO):
    code: str
    sy_item: str = ""
    customer_name: str = ""
    treatment: str = ""
    process: str = ""
    item_code: str = ""
    color: str = ""
    recipe_no: str = ""
    oc_no: str = ""
    price: Decimal = ZERO
    updated_on: date | None = None
    items: QuoteItemsDTO | None = None


class QuoteOptionsResponse(BaseResponseDTO):
    options: list[QuoteOptionDTO] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    newer: dict[str, QuotePickDTO] = Field(default_factory=dict)  # BR-139: code -> pick of the version in use


class PickQuoteRequest(BaseRequestDTO):
    code: str
    item: bool = False
    tcfno: str = ""
    sy_item: str = ""


class PickQuoteResponse(BaseResponseDTO):
    pick: QuotePickDTO
    message: str = ""


# ---- 4.35 quote requests (Screen 15, UC-87..UC-89) ------------------------------------------------------------------
class CreateQuoteRequestRequest(BaseRequestDTO):
    doc_type: ReviewDocType = ReviewDocType.COSTSHEET
    doc_id: str
    line_no: int | None = None
    target: str
    target_index: int | None = None
    quote_kind: QuoteKind | None = None
    tcfno: str = ""
    sy_item: str = ""
    customer_name: str = ""
    treatment: str = ""
    process: str = ""
    color: str = ""
    quantity_m: Decimal | None = None
    sales_note: str = Field(default="", max_length=500)


class QuoteRequestDTO(BaseDTO):
    id: str
    request_no: str
    kind: QuoteRequestKind
    doc_type: ReviewDocType
    doc_id: str = ""
    doc_no: str = ""
    version: int = 1
    line_no: int | None = None
    target: str = ""
    quote_kind: QuoteKind | None = None
    tcfno: str = ""
    sy_item: str = ""
    customer_name: str = ""
    treatment: str = ""
    process: str = ""
    color: str = ""
    quantity_m: Decimal | None = None
    sales_note: str = ""
    status: QuoteRequestStatus
    assignee_name: str = ""
    answer_code: str = ""
    reject_reason: str = ""
    created_by: str = ""
    created_by_name: str = ""
    created_at: datetime | None = None
    answered_at: datetime | None = None
    applied: bool = False


class QuoteRequestListRequest(BaseRequestDTO):
    status: QuoteRequestStatus | None = None
    kind: QuoteRequestKind | None = None
    sales: str = ""
    doc_id: str = ""  # Screens 2 / 8: the requests of one document


class QuoteRequestListResponse(BaseResponseDTO):
    rows: list[QuoteRequestDTO] = Field(default_factory=list)
    counts: dict[str, int] = Field(default_factory=dict)
    can_answer: bool = False


class UpdateQuoteRequestRequest(BaseRequestDTO):
    request_id: str
    action: RequestAction
    code: str = ""  # USE_EXISTING: approved quote code / item quote number
    reason: str = ""
