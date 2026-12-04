"""UC-68 Xuất Excel báo cáo doanh thu ngành, file F-14 (extension 2026-12-02)."""

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.revenue_builders import RevenueExcelBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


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
        report = RevenueReportRepository().of_month(department, request.month, request.year)
        if report is None:
            raise CostsheetNotFoundError(f"Chưa có báo cáo tháng {request.month:02d}/{request.year}.")
        self.logger.info("UC-68 %s %02d/%s exported", department.value, request.month, request.year)
        return RevenueExcelBuilder(report).build()
