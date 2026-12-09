"""UC-66 Xem báo cáo doanh thu ngành (extension 2026-12-02, BR-119, BR-122, BR-123)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.revenue_builders import RevenueResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest, RevenueReportResponse
from backend.features.woven_costing.models.enums import ReportStatus
from backend.features.woven_costing.repositories.department_data import live_costsheets
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.master_repository import ExchangeRateRepository
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


class GetRevenueReportService(BaseService[RevenueReportRequest, RevenueReportResponse]):
    def execute(self, request: RevenueReportRequest) -> RevenueReportResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-66")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        departments = business.departments(roles)
        department = request.department or (departments[0] if departments else None)
        if department is None:
            return RevenueReportResponse(month=request.month, year=request.year)
        business.ensure_department(roles, department)
        repository = RevenueReportRepository()
        report = repository.of_month(department, request.month, request.year)
        rate = ExchangeRateRepository().for_month(request.month, request.year)
        message = "" if rate else f"Chưa có tỷ giá tháng {request.month:02d}/{request.year}."  # BR-123
        sheets, jobs, lines = live_costsheets(), DyeingJobRepository().list_all(), report.lines if report else []
        draft = report is not None and report.status == ReportStatus.DRAFT
        help_ = business.missing_help(lines, department, sheets, jobs, SalesRequestRepository().list_all())
        return RevenueResponseBuilder(report, department, departments, request.month, request.year,
                                      repository.of_department(department), message, rate.rate if rate else None,
                                      missing_help=help_, sales_users=DepartmentReviewBusiness.sales_options(sheets, jobs),
                                      newly_priced=business.newly_priced(lines, department, sheets, jobs) if draft
                                      else 0).build()  # BR-172, BR-173 (2026-12-09)  # fmt: skip
