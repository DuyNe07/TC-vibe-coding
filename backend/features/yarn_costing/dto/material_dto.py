"""DTOs of UC-55..UC-64 (đợt 2, bổ sung 2026-11-10): giá nguyên liệu, hàng sắp về, giá báo khách, so giá xuất kho."""

from datetime import date, datetime
from decimal import Decimal

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.yarn_costing.dto.import_dto import RejectedRowDTO
from backend.features.yarn_costing.models.enums import (
    AverageMode,
    CottonOrigin,
    FactoryCode,
    FiberType,
    Incoterm,
    MaterialDecision,
    MaterialMarket,
    PriceCurrency,
    PriceGroupKind,
    PriceKind,
    StockSection,
)

ZERO = Decimal(0)


class MaterialSaveResponse(BaseResponseDTO):
    message: str
    saved_count: int = 0


# ---- UC-55 / UC-57 ----
class PriceGroupDTO(BaseDTO):
    id: str
    name: str
    kind: PriceGroupKind | None = None  # None = Cotton (phương án)
    origin: CottonOrigin | None = None
    note: str = ""
    code_count: int = 0
    data_stamp: str = ""  # goes back with the save request


class StockItemDTO(BaseDTO):
    accounting_code: str
    item_name: str = ""
    ica_name: str = ""
    decision: MaterialDecision
    price_group_id: str | None = None
    market: MaterialMarket
    closing_qty: Decimal | None = None
    updated_by: str = ""
    suffix: str = ""  # BR-116 (bổ sung 2026-11-17)
    suffix_note: str = ""  # "Đuôi chưa có trong bảng"


class SuffixRuleDTO(BaseDTO):
    """4.32 (bổ sung 2026-11-17)."""

    suffix: str = ""
    market: MaterialMarket | None = None
    note: str = ""
    updated_by: str = ""


class SaveSuffixRulesRequest(BaseRequestDTO):
    rows: list[SuffixRuleDTO] = []
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class GetMaterialSetupRequest(BaseRequestDTO):
    pass


class MaterialSetupResponse(BaseResponseDTO):
    groups: list[PriceGroupDTO] = []  # 4.22 only
    group_options: list[PriceGroupDTO] = []  # Cotton (phương án) + 4.22
    stock_items: list[StockItemDTO] = []
    undeclared_count: int = 0
    latest_period: str = ""
    suffix_rules: list[SuffixRuleDTO] = []  # 4.32 (bổ sung 2026-11-17)
    unknown_suffix_count: int = 0  # BR-116
    suffix_stamp: str = ""  # each table goes back with its own save request
    items_stamp: str = ""


class SavePriceGroupRequest(BaseRequestDTO):
    group_id: str | None = None
    name: str = ""
    kind: PriceGroupKind = PriceGroupKind.XO
    origin: CottonOrigin | None = None
    note: str = ""
    delete: bool = False
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class StockItemRowDTO(BaseDTO):
    accounting_code: str
    decision: MaterialDecision
    price_group_id: str | None = None
    market: MaterialMarket


class SaveStockItemSettingsRequest(BaseRequestDTO):
    rows: list[StockItemRowDTO] = []
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


# ---- UC-56 ----
class ImportStockFileRequest(BaseRequestDTO):
    file: UploadedFileDTO
    period: str = ""  # yyyy-mm chosen on screen; empty = read from the file
    commit: bool = False


class StockImportResponse(BaseResponseDTO):
    message: str
    committed: bool = False
    period: str = ""
    period_read: str = ""
    material_count: int = 0
    yarn_count: int = 0
    accessory_count: int = 0
    new_codes: int = 0
    replace_note: str = ""
    rejected_rows: list[RejectedRowDTO] = []


class ListStockMonthsRequest(BaseRequestDTO):
    pass


class StockMonthDTO(BaseDTO):
    id: str
    period: str
    file_name: str = ""
    material_count: int = 0
    yarn_count: int = 0
    accessory_count: int = 0
    imported_by: str = ""
    imported_at: datetime | None = None


class StockMonthListResponse(BaseResponseDTO):
    items: list[StockMonthDTO] = []


# ---- UC-58 ----
class CottonShareDTO(BaseDTO):
    origin: CottonOrigin
    percent: Decimal  # fraction


class RecoveryDTO(BaseDTO):
    group_id: str
    group_name: str = ""
    usd_per_kg: Decimal = ZERO


class GetMonthlySettingRequest(BaseRequestDTO):
    period: str


class MonthlySettingResponse(BaseResponseDTO):
    period: str
    saved: bool = False
    copied_from: str = ""
    norm_factor: Decimal
    default_fi: Decimal
    cotton_plan_note: str = ""
    cotton_plan: list[CottonShareDTO] = []
    recoveries: list[RecoveryDTO] = []
    group_options: list[PriceGroupDTO] = []
    updated_by: str = ""
    supima_group_id: str = ""  # BR-113 (bổ sung 2026-11-13)
    coin_usd: Decimal = Decimal("0.552")
    coin_tax: Decimal = Decimal("0.05")
    loss_pe: Decimal = Decimal("0.04")  # BR-117 (bổ sung 2026-11-20): tiêu hao mặc định theo loại xơ
    loss_other: Decimal = Decimal("0.08")
    loss_carded: Decimal = Decimal("0.12")
    loss_combed: Decimal = Decimal("0.24")
    data_stamp: str = ""  # goes back with the save request


class SaveMonthlySettingRequest(BaseRequestDTO):
    period: str
    norm_factor: Decimal
    default_fi: Decimal
    cotton_plan_note: str = ""
    cotton_plan: list[CottonShareDTO] = []
    recoveries: list[RecoveryDTO] = []
    supima_group_id: str = ""  # BR-113 (bổ sung 2026-11-13)
    coin_usd: Decimal = Decimal("0.552")
    coin_tax: Decimal = Decimal("0.05")
    loss_pe: Decimal = Decimal("0.04")  # BR-117 (bổ sung 2026-11-20): tiêu hao mặc định theo loại xơ
    loss_other: Decimal = Decimal("0.08")
    loss_carded: Decimal = Decimal("0.12")
    loss_combed: Decimal = Decimal("0.24")
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


# ---- UC-59 ----
class AverageSourceDTO(BaseDTO):
    kind: str
    code: str = ""
    name: str = ""
    market: MaterialMarket
    quantity: Decimal
    unit_usd: Decimal


class AverageRowDTO(BaseDTO):
    group_id: str
    group_name: str
    market: MaterialMarket
    stock_qty: Decimal = ZERO
    stock_unit: Decimal | None = None
    arrival_qty: Decimal = ZERO
    arrival_unit: Decimal | None = None
    total_qty: Decimal = ZERO
    average: Decimal | None = None
    recovery: Decimal = ZERO
    net_usd: Decimal | None = None
    net_vnd: Decimal | None = None
    note: str = ""
    sources: list[AverageSourceDTO] = []
    mode: AverageMode = AverageMode.TACH  # BR-114 (bổ sung 2026-11-17)
    market_label: str = ""  # "Nội địa" / "Xuất khẩu" / "Gom"


class GetMaterialAveragesRequest(BaseRequestDTO):
    period: str
    mode: AverageMode = AverageMode.TACH  # BR-114 (bổ sung 2026-11-17)


class MaterialAveragesResponse(BaseResponseDTO):
    period: str
    stock_period: str = ""
    exchange_rate: Decimal | None = None
    plan_text: str = ""
    problem: str = ""  # BR-89 / no stock file: nothing computed
    undeclared_codes: int = 0
    undeclared_lots: int = 0
    rows: list[AverageRowDTO] = []


# ---- UC-60 / UC-61 ----
class ImportArrivalFileRequest(BaseRequestDTO):
    file: UploadedFileDTO
    commit: bool = False


class ArrivalImportResponse(BaseResponseDTO):
    message: str
    committed: bool = False
    sheet: str = ""
    valid_count: int = 0
    s1_count: int = 0
    s4_count: int = 0
    replace_count: int = 0
    new_pairs: int = 0
    rejected_rows: list[RejectedRowDTO] = []


class ArrivalLotDTO(BaseDTO):
    id: str
    supplier: str
    commodity: str = ""
    description: str
    spec: str = ""
    contract_no: str = ""
    contract_date: date | None = None
    quantity: Decimal
    unit_price: Decimal
    price_currency: PriceCurrency
    receiving_price: Decimal | None = None
    term: str = ""
    origin_country: str = ""
    eta_warehouse: date
    warehouse: str = ""
    factory_code: FactoryCode
    market: MaterialMarket
    note: str = ""
    group_name: str = ""
    decision: MaterialDecision = MaterialDecision.CHUA_KHAI_BAO
    from_file: bool = True


class ArrivalMappingDTO(BaseDTO):
    supplier_key: str
    description_key: str
    supplier: str = ""
    description: str = ""
    lot_count: int = 0
    decision: MaterialDecision
    price_group_id: str | None = None


class ArrivalImportDTO(BaseDTO):
    file_name: str = ""
    sheet_name: str = ""
    lot_count: int = 0
    rejected_count: int = 0
    imported_by: str = ""
    imported_at: datetime | None = None


class ListArrivalsRequest(BaseRequestDTO):
    factory_code: FactoryCode | None = FactoryCode.S4
    month: str = ""  # yyyy-mm of the warehouse ETA
    group_id: str = ""
    market: MaterialMarket | None = None
    only_unmapped: bool = False


class ArrivalListResponse(BaseResponseDTO):
    lots: list[ArrivalLotDTO] = []
    mappings: list[ArrivalMappingDTO] = []
    imports: list[ArrivalImportDTO] = []
    months: list[str] = []
    groups: list[PriceGroupDTO] = []
    total_qty: Decimal = ZERO
    unmapped_count: int = 0
    lots_stamp: str = ""  # each table goes back with its own save request
    mappings_stamp: str = ""


class ArrivalLotRowDTO(BaseDTO):
    id: str | None = None
    supplier: str = ""
    commodity: str = ""
    description: str = ""
    spec: str = ""
    contract_no: str = ""
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    receiving_price: Decimal | None = None
    eta_warehouse: date | None = None
    warehouse: str = ""
    factory_code: FactoryCode | None = None
    market: MaterialMarket | None = None
    note: str = ""


class SaveArrivalLotsRequest(BaseRequestDTO):
    rows: list[ArrivalLotRowDTO] = []
    deleted_ids: list[str] = []
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class ArrivalMappingRowDTO(BaseDTO):
    supplier_key: str
    description_key: str
    decision: MaterialDecision
    price_group_id: str | None = None


class SaveArrivalMappingsRequest(BaseRequestDTO):
    rows: list[ArrivalMappingRowDTO] = []
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


# ---- UC-62 / UC-63 ----
class AccountingSuggestionDTO(BaseDTO):
    code: str
    name: str = ""
    stock_qty: Decimal = ZERO


class QuoteFormComponentDTO(BaseDTO):
    material_label: str
    ratio: Decimal
    loss: Decimal  # tiêu hao cách cũ (BR-94)
    suggested_group_id: str = ""
    fiber_type: FiberType | None = None  # BR-117 (bổ sung 2026-11-20)
    default_loss: Decimal = ZERO  # BR-117 / BR-118: tiêu hao điền sẵn (Sales sửa được)


class GetQuoteFormRequest(BaseRequestDTO):
    line_code: str
    period: str


class QuoteFormResponse(BaseResponseDTO):
    line_code: str = ""
    yarn_name: str = ""
    components: list[QuoteFormComponentDTO] = []
    accounting_suggestions: list[AccountingSuggestionDTO] = []
    default_accounting_code: str = ""
    norm_factor: Decimal = Decimal("1.10")
    default_fi: Decimal = Decimal("0.03")
    group_options: list[PriceGroupDTO] = []
    has_trial_line: bool = False
    supima_percent: Decimal = ZERO  # BR-112 (bổ sung 2026-11-13): đọc từ tên
    cotton_plan: list[CottonShareDTO] = []  # BR-110: phương án khai báo tháng (mặc định của lần tính)
    sliver_type: FiberType | None = None  # BR-119 (bổ sung 2026-11-20): Cúi CM / Cúi CD - ô tick chỉ hiện khi có
    loss_problem: str = ""  # BR-118: câu báo khi chưa điền sẵn được tiêu hao của cúi


class QuoteComponentDTO(BaseDTO):
    material_label: str
    ratio: Decimal
    loss: Decimal = ZERO
    price_group_id: str = ""
    price_group: str = ""
    average_usd: Decimal = ZERO
    recovery_usd: Decimal = ZERO
    net_usd: Decimal = ZERO
    cost_usd: Decimal = ZERO
    supima_ratio: Decimal = ZERO  # BR-111 (bổ sung 2026-11-13)
    normal_net: Decimal = ZERO
    normal_loss: Decimal = ZERO
    supima_net: Decimal = ZERO
    supima_loss: Decimal = ZERO
    fiber_type: FiberType | None = None  # BR-117 (bổ sung 2026-11-20)
    default_loss: Decimal = ZERO


class QuoteDTO(BaseDTO):
    id: str = ""
    quote_no: str = ""
    period: str
    line_code: str
    price_kind: PriceKind
    yarn_name: str = ""
    accounting_code: str = ""
    customer_name: str = ""
    market: MaterialMarket
    order_qty: Decimal
    norm_factor: Decimal
    gp_percent: Decimal
    commission_percent: Decimal
    incoterm: Incoterm
    fi_usd: Decimal = ZERO
    exchange_rate: Decimal
    norm_vnd: Decimal = ZERO
    material_usd: Decimal = ZERO
    norm_usd: Decimal = ZERO
    new_cost_usd: Decimal = ZERO
    stock_qty: Decimal = ZERO
    stock_cost_usd: Decimal | None = None
    avg_cost_usd: Decimal = ZERO
    fob_usd: Decimal = ZERO
    cif_usd: Decimal | None = None
    components: list[QuoteComponentDTO] = []
    note: str = ""
    created_by: str = ""
    created_at: datetime | None = None
    cotton_plan: list[CottonShareDTO] = []  # BR-110 / BR-111 (bổ sung 2026-11-13)
    supima_percent: Decimal = ZERO
    supima_coin: bool = False
    coin_fee_usd: Decimal = ZERO
    avg_mode: AverageMode = AverageMode.TACH  # BR-114 (bổ sung 2026-11-17)
    sliver_cost: bool = False  # BR-119 (bổ sung 2026-11-20)
    sliver_code: str = ""
    sliver_vnd: Decimal = ZERO
    sliver_usd: Decimal = ZERO
    loss_version: int = 1  # 1 = cách cũ (báo giá lưu trước 2026-11-20), 2 = BR-117


class CalculateQuoteRequest(BaseRequestDTO):
    period: str
    line_code: str = ""
    price_kind: PriceKind = PriceKind.THUONG
    accounting_code: str = ""
    customer_name: str = ""
    market: MaterialMarket = MaterialMarket.NOI_DIA
    order_qty: Decimal = ZERO
    norm_factor: Decimal = Decimal("1.10")
    gp_percent: Decimal = ZERO  # fractions
    commission_percent: Decimal = ZERO
    incoterm: Incoterm = Incoterm.FOB
    fi_usd: Decimal = ZERO
    groups: dict[str, str] = {}  # material label → price group id
    note: str = ""
    commit: bool = False
    cotton_plan: list[CottonShareDTO] | None = None  # BR-110: None = phương án khai báo tháng
    supima_percent: Decimal = ZERO  # BR-111 (fraction)
    supima_coin: bool = False
    avg_mode: AverageMode = AverageMode.TACH  # BR-114 (bổ sung 2026-11-17)
    losses: dict[str, Decimal] | None = None  # BR-117 (bổ sung 2026-11-20): nguyên liệu → tiêu hao; None = cách cũ
    sliver_cost: bool = False  # BR-119: "Cộng chi phí chế biến cúi"


class QuoteResponse(BaseResponseDTO):
    message: str = ""
    saved: bool = False
    quote: QuoteDTO


class ListQuotesRequest(BaseRequestDTO):
    date_from: date | None = None
    date_to: date | None = None
    period: str = ""
    customer: str = ""
    search: str = ""


class QuoteListResponse(BaseResponseDTO):
    items: list[QuoteDTO] = []
    customers: list[str] = []
    periods: list[str] = []


class ExportQuotesRequest(ListQuotesRequest):
    pass


class DeleteQuoteRequest(BaseRequestDTO):
    quote_id: str


# ---- UC-64 ----
class GetStockOutComparisonRequest(BaseRequestDTO):
    period: str = ""  # empty = latest stock month
    gap_percent: Decimal = Decimal(10)
    only_gap: bool = False


class StockOutRowDTO(BaseDTO):
    section: StockSection
    accounting_code: str
    item_name: str = ""
    group_name: str = ""
    market: MaterialMarket | None = None
    out_qty: Decimal
    out_unit_usd: Decimal
    out_unit_vnd: Decimal
    compare_usd: Decimal | None = None
    quote_no: str = ""
    quote_date: date | None = None
    difference: Decimal | None = None
    difference_percent: Decimal | None = None
    note: str = ""
    is_gap: bool = False


class StockOutComparisonResponse(BaseResponseDTO):
    period: str = ""
    months: list[str] = []
    problem: str = ""
    exchange_rate: Decimal | None = None
    material_rows: list[StockOutRowDTO] = []
    yarn_rows: list[StockOutRowDTO] = []
    material_count: int = 0
    yarn_count: int = 0
    gap_count: int = 0
    no_compare_count: int = 0
