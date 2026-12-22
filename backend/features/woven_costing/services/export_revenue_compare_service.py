"""UC-108 "Xuất Excel so sánh": file F-22 (extension 2026-12-21, BR-204)."""

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.builders.revenue_builders import RevenueCompareBuilder, RevenueCompareExcelBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueCompareRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class ExportRevenueCompareService(BaseService[RevenueCompareRequest, FileDownloadDTO]):
    def execute(self, request: RevenueCompareRequest) -> FileDownloadDTO:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-108")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        department = request.department or next(iter(business.departments(roles)), None)
        if department is None:
            raise CostsheetNotFoundError("Tài khoản của bạn chưa có vai trò ngành.")
        business.ensure_department(roles, department)
        repository = RevenueReportRepository()
        month, year = request.month, request.year
        actual = repository.of_month(department, month, year)
        versions = {v.label: v for v in [*repository.plans_of_month(department, month, year),
                                          *([actual] if actual is not None else [])]}  # fmt: skip
        business.ensure_compare(len(versions), request.a == request.b, month, year)
        a, b = versions.get(request.a), versions.get(request.b)
        if a is None or b is None:
            raise CostsheetNotFoundError("Chọn 2 bản khác nhau để so sánh.")
        result = RevenueCompareBuilder(department, month, year, list(versions), request.a, request.b,
                                       business.compare_totals(a.totals, b.totals),
                                       business.compare_lines(a.lines, b.lines)).build()  # fmt: skip
        self.logger.info("UC-108 %s %02d/%s exported: %s vs %s", department.value, month, year, request.a, request.b)
        file = RevenueCompareExcelBuilder(result).build()
        language = UserLanguageRepository().language_of(user.username if user else None)  # BR-179
        translation = TranslationBusiness(language)
        return localize_workbook(file, translation.text) if translation.english else file
