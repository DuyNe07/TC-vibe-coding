"""UC-66 Xem báo cáo doanh thu ngành (extension 2026-12-02, BR-119, BR-122, BR-123); 2026-12-21: any saved version of
the month (Thực tế / Kế hoạch lần n, BR-203), live statuses (BR-197), slips without OC (BR-202), report rate (BR-200)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.revenue_builders import RevenueResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest, RevenueReportResponse
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository
from backend.features.woven_costing.repositories.master_repository import ExchangeRateRepository
from backend.features.woven_costing.repositories.revenue_data import report_rate, revenue_sources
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
        month, year = request.month, request.year
        report = repository.version(department, month, year, request.report_type, request.plan_no)
        rate = ExchangeRateRepository().for_month(month, year)
        message = "" if rate else f"Chưa có tỷ giá tháng {month:02d}/{year}."  # BR-123 (rate of the month)
        sheets, jobs, sources, norm_sets = revenue_sources(department)
        sources = DepartmentReviewBusiness().prepare(sources, norm_sets)
        view = business.view(report, sheets, jobs, sources, SalesRequestRepository().list_all())
        year_rate, rate_message = report_rate(year)  # BR-200: a saved report keeps the rate of its last calculation
        if report is not None and report.report_rate is not None:
            year_rate, rate_message = report.report_rate, ""
        actual = repository.of_month(department, month, year)
        versions = [*([actual] if actual is not None else []), *repository.plans_of_month(department, month, year)]
        self.logger.info("UC-66 %s %02d/%s %s", department.value, month, year, report.label if report else "-")
        return RevenueResponseBuilder(report, department, departments, month, year,
                                      repository.of_department(department), message, rate.rate if rate else None,
                                      view=view, versions=versions, report_rate=year_rate,
                                      rate_message=rate_message).build()  # fmt: skip
