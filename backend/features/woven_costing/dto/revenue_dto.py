"""Requests / responses of the department revenue report (extension 2026-12-02, UC-65..UC-68, Screen 11)."""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.woven_costing.models.enums import ReportDepartment, ReportStatus, ReportType, RequestKind


class UnitCostsDTO(BaseDTO):
    labor: Decimal = Decimal(0)
    depreciation: Decimal = Decimal(0)
    power: Decimal = Decimal(0)
    material: Decimal = Decimal(0)
    overhead: Decimal = Decimal(0)
    chemical: Decimal = Decimal(0)
    fuel: Decimal = Decimal(0)
    outsourcing: Decimal = Decimal(0)
    total: Decimal = Decimal(0)


class RevenueSalesDTO(BaseDTO):
    username: str
    name: str


class RevenueDocOptionDTO(BaseDTO):
    """BR-202: a costsheet without OC that may be the one of the line."""

    doc_id: str
    label: str
    sales_username: str = ""
    sales_name: str = ""


class RevenueLineDTO(BaseDTO):
    no: int
    kind: str = ""
    oc_no: str
    item_code: str = ""
    process: str = ""
    material: str = ""
    color_level: str = ""
    customer: str = ""
    meters: Decimal = Decimal(0)
    kg: Decimal | None = None
    source: str = ""
    sales_username: str = ""
    sales_name: str = ""
    is_job: bool = False
    unit: UnitCostsDTO = Field(default_factory=UnitCostsDTO)
    amount: UnitCostsDTO = Field(default_factory=UnitCostsDTO)
    job_price: Decimal | None = None
    gp: Decimal = Decimal(0)
    note: str = ""
    priced: bool = True
    suggest_sales_username: str = ""  # BR-172 (2026-12-09): "Sales nhận" filled in advance
    suggest_sales_name: str = ""
    open_request_no: str = ""  # BR-172: request "Chờ Sales" already sent for this OC
    # 2026-12-21
    doc_id: str = ""
    doc_type: str = ""
    line_no: int = 0
    dyed: str = ""  # BR-199 Nhuộm?
    outsource_scope: str = ""  # BR-199 GC?
    gaps: list[str] = Field(default_factory=list)  # BR-198 Chỗ lệch
    doc_status: str = ""  # BR-197 Trạng thái phiếu (live)
    review_status: str = ""  # BR-197 Ngành kiểm (live)
    can_review: bool = False  # BR-197: the department may approve / reject this row now
    ht_blocked: bool = False  # BR-195 (a): HT without price, never sent to Sales (2026-12-22 (d): NGC se too)
    unit_name: str = "mét"  # 2026-12-22 (d) BR-214: mét / kg
    suggest_kind: RequestKind = RequestKind.PRICE_OC  # BR-202
    suggest_doc_id: str = ""
    suggest_docs: list["RevenueDocOptionDTO"] = Field(default_factory=list)
    suggest_reason: str = ""


class RevenueTotalsDTO(BaseDTO):
    meters: Decimal = Decimal(0)
    kg_volume: Decimal = Decimal(0)  # 2026-12-22 (d) BR-214 "Sản lượng GC công đoạn"
    company_revenue: Decimal = Decimal(0)
    job_revenue: Decimal = Decimal(0)
    job_gp: Decimal = Decimal(0)
    total_revenue: Decimal = Decimal(0)
    items: UnitCostsDTO = Field(default_factory=UnitCostsDTO)
    grand_total: Decimal = Decimal(0)  # 2026-12-21 BR-122: "Tổng doanh thu" incl. the job GP
    outsourcing_full: Decimal = Decimal(0)  # BR-199 GC ngoài _ toàn quy trình
    outsourcing_stage: Decimal = Decimal(0)  # BR-199 GC ngoài _ công đoạn


class RevenueVersionDTO(BaseDTO):
    """BR-203: one saved version of a month (Thực tế / Kế hoạch lần n)."""

    report_type: ReportType
    plan_no: int = 0
    label: str
    saved_by_name: str = ""
    saved_at: datetime | None = None
    grand_total: Decimal = Decimal(0)


class RevenueMonthDTO(BaseDTO):
    month: int
    year: int
    status: ReportStatus
    total_revenue: Decimal = Decimal(0)
    locked_by_name: str = ""
    locked_at: datetime | None = None


class RevenueReportRequest(BaseRequestDTO):
    department: ReportDepartment | None = None  # None = the first department of the user
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2100)
    report_type: ReportType = ReportType.ACTUAL  # 2026-12-21 BR-203
    plan_no: int | None = None  # None = the latest plan
    # 2026-12-28 BR-227: keys of the window "Email sẽ gửi cho" still ticked; [] = no e-mail; None = not asked
    recipients: list[str] | None = Field(default=None, max_length=300)


class RevenueFileRequest(RevenueReportRequest):
    file: UploadedFileDTO


class RevenueReportResponse(BaseResponseDTO):
    email_note: str = ""  # e-mail extension 2026-12-03: "Đã gửi email cho <n> người."
    email_warning: str = ""  # BR-152
    department: ReportDepartment | None = None
    departments: list[ReportDepartment] = Field(default_factory=list)
    month: int = 1
    year: int = 2026
    exists: bool = False
    status: ReportStatus | None = None
    file_name: str = ""
    uploaded_by_name: str = ""
    exchange_rate: Decimal | None = None
    lines: list[RevenueLineDTO] = Field(default_factory=list)
    totals: RevenueTotalsDTO = Field(default_factory=RevenueTotalsDTO)
    months: list[RevenueMonthDTO] = Field(default_factory=list)
    locked_by_name: str = ""
    locked_at: datetime | None = None
    message: str = ""
    sales_users: list[RevenueSalesDTO] = Field(default_factory=list)  # BR-172 (2026-12-09)
    newly_priced: int = 0  # BR-173 (2026-12-09): OCs "Chưa có đơn giá" that now have a document
    # 2026-12-21
    report_type: ReportType = ReportType.ACTUAL
    plan_no: int = 0
    label: str = "Thực tế"
    saved_by_name: str = ""
    saved_at: datetime | None = None
    versions: list[RevenueVersionDTO] = Field(default_factory=list)  # BR-203: Thực tế first, then the plans
    report_rate: Decimal | None = None  # BR-200
    rate_message: str = ""  # BR-200: "Chưa có tỷ giá báo cáo ngành năm <YYYY>. …"


# ---- 2026-12-21 UC-105 / UC-108 ---------------------------------------------------------------------------------------
class RevenueReviewRowDTO(BaseDTO):
    oc_no: str
    doc_id: str
    line_no: int = 0
    approve: bool = False
    reject: bool = False
    reason: str = Field(default="", max_length=500)


class RevenueReviewRequest(RevenueReportRequest):
    """UC-105: rows ticked "Duyệt" / "Từ chối" on the report."""

    rows: list[RevenueReviewRowDTO] = Field(default_factory=list, max_length=5000)


class RevenueReviewResponse(BaseResponseDTO):
    approved: int = 0
    rejected: int = 0
    message: str = ""
    email_note: str = ""
    email_warning: str = ""


class RevenueCompareRequest(RevenueReportRequest):
    """UC-108: two versions by their label ("Thực tế" / "Kế hoạch lần n"); empty = the defaults."""

    a: str = ""
    b: str = ""


class CompareTotalDTO(BaseDTO):
    label: str
    a: Decimal = Decimal(0)
    b: Decimal = Decimal(0)
    diff: Decimal = Decimal(0)
    pct: Decimal | None = None


class CompareOcDTO(BaseDTO):
    oc_no: str
    item_code: str = ""
    meters_a: Decimal = Decimal(0)
    meters_b: Decimal = Decimal(0)
    unit_a: Decimal = Decimal(0)
    unit_b: Decimal = Decimal(0)
    revenue_a: Decimal = Decimal(0)
    revenue_b: Decimal = Decimal(0)
    diff: Decimal = Decimal(0)
    pct: Decimal | None = None
    meters_pct: Decimal | None = None
    note: str = ""


class RevenueCompareResponse(BaseResponseDTO):
    department: ReportDepartment | None = None
    month: int = 1
    year: int = 2026
    labels: list[str] = Field(default_factory=list)  # every version of the month
    a: str = ""
    b: str = ""
    totals: list[CompareTotalDTO] = Field(default_factory=list)
    rows: list[CompareOcDTO] = Field(default_factory=list)
