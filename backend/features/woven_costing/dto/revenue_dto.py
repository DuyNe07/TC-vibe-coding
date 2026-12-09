"""Requests / responses of the department revenue report (extension 2026-12-02, UC-65..UC-68, Screen 11)."""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO, UploadedFileDTO
from backend.features.woven_costing.models.enums import ReportDepartment, ReportStatus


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


class RevenueTotalsDTO(BaseDTO):
    meters: Decimal = Decimal(0)
    company_revenue: Decimal = Decimal(0)
    job_revenue: Decimal = Decimal(0)
    job_gp: Decimal = Decimal(0)
    total_revenue: Decimal = Decimal(0)
    items: UnitCostsDTO = Field(default_factory=UnitCostsDTO)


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
