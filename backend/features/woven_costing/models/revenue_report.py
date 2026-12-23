"""4.30 (extension 2026-12-02): monthly revenue report of a department ("báo cáo doanh thu ngành", BR-119..BR-124).

One new table; the costsheets / dyeing job orders are only read (their stored results)."""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.enums import ReportDepartment, ReportStatus, ReportType

ZERO = Decimal(0)
ITEM_FIELDS = ("labor", "depreciation", "power", "material", "overhead", "chemical", "fuel", "outsourcing")


class UnitCosts(BaseValueObject):
    """The 8 columns of the plant reports, đ/m: Nhân công, Khấu hao, Điện, Vật tư, CPQL, Hóa chất, Nhiên liệu, GC ngoài."""

    labor: Decimal = ZERO
    depreciation: Decimal = ZERO
    power: Decimal = ZERO
    material: Decimal = ZERO
    overhead: Decimal = ZERO
    chemical: Decimal = ZERO
    fuel: Decimal = ZERO
    outsourcing: Decimal = ZERO

    @property
    def total(self) -> Decimal:
        return sum((getattr(self, f) for f in ITEM_FIELDS), ZERO)

    def times(self, quantity: Decimal) -> "UnitCosts":
        return UnitCosts(**{f: getattr(self, f) * quantity for f in ITEM_FIELDS})

    def plus(self, other: "UnitCosts") -> "UnitCosts":
        return UnitCosts(**{f: getattr(self, f) + getattr(other, f) for f in ITEM_FIELDS})


class VolumeRow(BaseValueObject):
    """One F-13 row (an OC written twice is summed)."""

    oc_no: str
    meters: Decimal
    kg: Decimal | None = None
    item_code: str = ""
    kind: str = ""
    customer: str = ""
    process: str = ""
    material: str = ""
    color_level: str = ""
    unit_costs: UnitCosts | None = None  # đ/m written in the file (OC without a document in the app)
    # 2026-12-22 (d) BR-213 / BR-214: "NGC se" rows of the weaving report: quantity in kg, đ/kg, price received
    unit_name: str = "mét"
    job_price: Decimal | None = None


class VolumeFileContent(BaseValueObject):
    file_name: str
    rows: list[VolumeRow] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class RevenueLine(BaseValueObject):
    """4.30a one OC of the month."""

    no: int
    kind: str = ""
    oc_no: str
    item_code: str = ""
    process: str = ""
    material: str = ""
    color_level: str = ""
    customer: str = ""
    meters: Decimal = ZERO
    kg: Decimal | None = None
    source: str = ""  # "Phiếu <số>" / "File ngành" / "Chưa có đơn giá"
    doc_id: str = ""
    sales_username: str = ""
    sales_name: str = ""
    is_job: bool = False  # nhận gia công
    unit: UnitCosts = Field(default_factory=UnitCosts)
    amount: UnitCosts = Field(default_factory=UnitCosts)
    job_price: Decimal | None = None  # đ/m received for a job (GC)
    gp: Decimal = ZERO
    note: str = ""
    # 2026-12-21 (BR-197..BR-199): the document line to review, "Nhuộm?", "GC?", the gaps against the file
    doc_type: str = ""  # "Costsheet" / "Phiếu gia công" (ReviewDocType values)
    line_no: int = 0  # dyeing job line, 1-based like the department review
    dyed: str = ""  # X / GC NGOÀI / 0
    outsource_scope: str = ""  # full / công đoạn / ""
    gaps: list[str] = Field(default_factory=list)
    file_values: list[str] | None = None  # process, material, colour level as written in the file (BR-198)
    unit_name: str = "mét"  # 2026-12-22 (d) BR-214: "mét" / "kg" (NGC se); ``meters`` holds the quantity in that unit

    @property
    def priced(self) -> bool:
        return self.source != MISSING


MISSING = "Chưa có đơn giá"


class RevenueTotals(BaseValueObject):
    """BR-122 the BCDT_SO block."""

    meters: Decimal = ZERO
    company_revenue: Decimal = ZERO
    job_revenue: Decimal = ZERO
    job_gp: Decimal = ZERO
    total_revenue: Decimal = ZERO  # company + job (without the job GP)
    items: UnitCosts = Field(default_factory=UnitCosts)
    outsourcing_full: Decimal = ZERO  # 2026-12-21 BR-199 "GC ngoài _ toàn quy trình" (the rest = "công đoạn")
    kg_volume: Decimal = ZERO  # 2026-12-22 (d) BR-214 "Sản lượng GC công đoạn" (kg lines); ``meters`` = mét lines

    @property
    def grand_total(self) -> Decimal:
        """2026-12-21 BR-122 (user choice 4a): "Tổng doanh thu" = company + job + job GP."""
        return self.total_revenue + self.job_gp


class RevenueReport(BaseEntity):
    """4.30 one department x month."""

    department: ReportDepartment
    month: int = Field(ge=1, le=12)
    year: int
    file_name: str = ""
    uploaded_by: str = ""
    uploaded_by_name: str = ""
    exchange_rate: Decimal | None = None
    status: ReportStatus = ReportStatus.DRAFT
    locked_by: str = ""
    locked_by_name: str = ""
    locked_at: datetime | None = None
    lines: list[RevenueLine] = Field(default_factory=list)
    totals: RevenueTotals = Field(default_factory=RevenueTotals)
    # 2026-12-21 BR-203: plan versions next to the actual report (stored reports before that are actual ones)
    report_type: ReportType = ReportType.ACTUAL
    plan_no: int = 0
    saved_by_name: str = ""
    saved_at: datetime | None = None
    report_rate: Decimal | None = None  # BR-200: VND / USD of the year (4.41) at the last calculation

    @property
    def label(self) -> str:
        return f"Kế hoạch lần {self.plan_no}" if self.report_type == ReportType.PLAN else "Thực tế"


# ---- 2026-12-21 BR-204: comparison of two versions of a month -------------------------------------------------------
class CompareTotalRow(BaseValueObject):
    label: str
    a: Decimal = ZERO
    b: Decimal = ZERO
    diff: Decimal = ZERO
    pct: Decimal | None = None  # None when A = 0


class CompareOcRow(BaseValueObject):
    oc_no: str
    item_code: str = ""
    meters_a: Decimal = ZERO
    meters_b: Decimal = ZERO
    unit_a: Decimal = ZERO
    unit_b: Decimal = ZERO
    revenue_a: Decimal = ZERO
    revenue_b: Decimal = ZERO
    diff: Decimal = ZERO
    pct: Decimal | None = None
    meters_pct: Decimal | None = None
    notes: list[str] = Field(default_factory=list)  # Chỉ có ở bản A / Chỉ có ở bản B / Đổi đơn giá / Đổi phiếu


class RevenueView(BaseValueObject):
    """2026-12-21: what the screen shows next to the stored lines (computed live when the report is opened)."""

    help: dict[int, tuple[str, str, str]] = Field(default_factory=dict)  # BR-172 sales username, name, request no
    suggestions: dict[int, list[tuple[str, str, str, str]]] = Field(
        default_factory=dict
    )  # BR-202 id, label, user, name
    statuses: dict[int, tuple[str, str]] = Field(default_factory=dict)  # BR-197 document status, department check
    sales: list[tuple[str, str]] = Field(default_factory=list)  # BR-118 the "Sales nhận" options
    newly_priced: int = 0  # BR-173
