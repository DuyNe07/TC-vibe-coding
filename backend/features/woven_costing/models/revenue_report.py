"""4.30 (extension 2026-12-02): monthly revenue report of a department ("báo cáo doanh thu ngành", BR-119..BR-124).

One new table; the costsheets / dyeing job orders are only read (their stored results)."""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.enums import ReportDepartment, ReportStatus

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
    total_revenue: Decimal = ZERO
    items: UnitCosts = Field(default_factory=UnitCosts)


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
