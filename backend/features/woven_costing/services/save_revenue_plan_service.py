"""UC-107 "Lưu kế hoạch" (extension 2026-12-21, BR-203): the plan file computed like UC-65 and stored as a new version
"Kế hoạch lần <n>" of the department x month; older versions are never overwritten; no E-12 e-mail."""

from datetime import UTC, datetime

from backend.core.base import BaseService
from backend.features.woven_costing.builders.file_readers import VolumeFileReaderBuilder
from backend.features.woven_costing.builders.revenue_builders import RevenueResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueFileRequest, RevenueReportResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.enums import ReportType
from backend.features.woven_costing.models.revenue_report import RevenueReport
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository
from backend.features.woven_costing.repositories.master_repository import ExchangeRateRepository
from backend.features.woven_costing.repositories.revenue_data import report_rate, revenue_sources
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


class SaveRevenuePlanService(BaseService[RevenueFileRequest, RevenueReportResponse]):
    exclusive = (RevenueReportRepository,)

    def execute(self, request: RevenueFileRequest) -> RevenueReportResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-107")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        departments = business.departments(roles)
        department = request.department or (departments[0] if departments else None)
        if department is None:
            raise CostsheetNotFoundError("Tài khoản của bạn chưa có vai trò ngành.")
        business.ensure_department(roles, department)
        reader = VolumeFileReaderBuilder(request.file)
        content = reader.build()
        business.ensure_file(content, reader.has_columns)
        sheets, jobs, sources, norm_sets = revenue_sources(department)
        sources = DepartmentReviewBusiness().prepare(sources, norm_sets)
        lines = business.lines(content.rows, department, sheets, jobs, sources)
        repository = RevenueReportRepository()
        month, year = request.month, request.year
        plans = repository.plans_of_month(department, month, year)
        rate = ExchangeRateRepository().for_month(month, year)
        year_rate, rate_message = report_rate(year)
        report = repository.add(RevenueReport(
            department=department, month=month, year=year, file_name=content.file_name,
            uploaded_by=access.username(user), uploaded_by_name=access.display_name(user),
            exchange_rate=rate.rate if rate else None, lines=lines, totals=business.totals(lines),
            report_type=ReportType.PLAN, plan_no=business.next_plan_no(plans), saved_by_name=access.display_name(user),
            saved_at=datetime.now(UTC), report_rate=year_rate,
        ))  # fmt: skip
        missing = sum(1 for x in lines if not x.priced)
        self.logger.info("UC-107 %s %02d/%s plan %s saved: %s OC", department.value, month, year, report.plan_no,
                         len(lines))  # fmt: skip
        message = (f"Đã lưu kế hoạch lần {report.plan_no} – {department.value} tháng {month:02d}/{year}: "
                   f"{len(lines)} OC, ghép được {len(lines) - missing}, {missing} OC chưa có đơn giá.")  # fmt: skip
        actual = repository.of_month(department, month, year)
        versions = [*([actual] if actual is not None else []), *plans, report]
        view = business.view(report, sheets, jobs, sources, SalesRequestRepository().list_all())
        return RevenueResponseBuilder(report, department, departments, month, year,
                                      repository.of_department(department), message, report.exchange_rate, view=view,
                                      versions=versions, report_rate=year_rate,
                                      rate_message=rate_message).build()  # fmt: skip
