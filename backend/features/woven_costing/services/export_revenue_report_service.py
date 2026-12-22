"""UC-68 Xuất Excel báo cáo doanh thu ngành, file F-14 (extension 2026-12-02; 2026-12-21: any version, BR-201)."""

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.builders.revenue_builders import RevenueExcelBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.revenue_data import report_rate, revenue_sources
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class ExportRevenueReportService(BaseService[RevenueReportRequest, FileDownloadDTO]):
    def execute(self, request: RevenueReportRequest) -> FileDownloadDTO:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-68")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        department = request.department or next(iter(business.departments(roles)), None)
        if department is None:
            raise CostsheetNotFoundError("Chưa có báo cáo để xuất.")
        business.ensure_department(roles, department)
        report = RevenueReportRepository().version(department, request.month, request.year, request.report_type,
                                                   request.plan_no)  # fmt: skip
        if report is None:
            raise CostsheetNotFoundError(f"Chưa có báo cáo tháng {request.month:02d}/{request.year}.")
        sheets, jobs, sources, norm_sets = revenue_sources(department)  # BR-197 statuses as of now
        items = business.review_items(DepartmentReviewBusiness().prepare(sources, norm_sets), department)
        statuses = business.statuses(report.lines, items, sheets, jobs, sources.reviews)
        rate = report.report_rate if report.report_rate is not None else report_rate(request.year)[0]  # BR-200
        self.logger.info("UC-68 %s %02d/%s %s exported", department.value, request.month, request.year, report.label)
        return self._in_my_language(RevenueExcelBuilder(report, rate, statuses).build())

    def _in_my_language(self, file: FileDownloadDTO) -> FileDownloadDTO:
        """BR-179: the file in the language of the person who clicked (Tiếng Việt: unchanged)."""
        user = self.current_user
        language = UserLanguageRepository().language_of(user.username if user else None)
        translation = TranslationBusiness(language)
        return localize_workbook(file, translation.text) if translation.english else file
