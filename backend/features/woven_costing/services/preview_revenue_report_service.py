"""UC-65 / UC-107 "Kiểm tra": the report computed from the volume file, not saved (extension 2026-12-02,
BR-120..BR-123; 2026-12-21 BR-195..BR-200, also for a plan file)."""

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


class PreviewRevenueReportService(BaseService[RevenueFileRequest, RevenueReportResponse]):
    def execute(self, request: RevenueFileRequest) -> RevenueReportResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-65")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        departments = business.departments(roles)
        department = request.department or (departments[0] if departments else None)
        if department is None:
            raise CostsheetNotFoundError("Tài khoản của bạn chưa có vai trò ngành.")
        business.ensure_department(roles, department)
        repository = RevenueReportRepository()
        plan = request.report_type == ReportType.PLAN
        if not plan:
            business.ensure_draft(repository.of_month(department, request.month, request.year))
        reader = VolumeFileReaderBuilder(request.file)
        content = reader.build()
        business.ensure_file(content, reader.has_columns)
        sheets, jobs, sources, norm_sets = revenue_sources(department)
        sources = DepartmentReviewBusiness().prepare(sources, norm_sets)
        lines = business.lines(content.rows, department, sheets, jobs, sources)
        rate = ExchangeRateRepository().for_month(request.month, request.year)
        year_rate, rate_message = report_rate(request.year)
        draft = RevenueReport(department=department, month=request.month, year=request.year,
                              file_name=content.file_name, exchange_rate=rate.rate if rate else None, lines=lines,
                              totals=business.totals(lines), report_rate=year_rate,
                              report_type=request.report_type)  # fmt: skip
        missing = sum(1 for x in lines if not x.priced)
        self.logger.info("UC-65 %s %02d/%s preview: %s OC, %s without price", department.value, request.month,
                         request.year, len(lines), missing)  # fmt: skip
        message = f"Đọc được {len(lines)} OC: ghép được {len(lines) - missing}, {missing} OC chưa có đơn giá."
        view = business.view(draft, sheets, jobs, sources, SalesRequestRepository().list_all())
        return RevenueResponseBuilder(draft, department, departments, request.month, request.year,
                                      repository.of_department(department), message, draft.exchange_rate, view=view,
                                      report_rate=year_rate, rate_message=rate_message).build()  # fmt: skip
