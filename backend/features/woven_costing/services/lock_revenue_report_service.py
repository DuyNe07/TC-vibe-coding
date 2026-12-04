"""UC-67 Chốt tháng báo cáo doanh thu (extension 2026-12-02, BR-124)."""

from datetime import UTC, datetime

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.enums import ReportStatus
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


class LockRevenueReportService(BaseService[RevenueReportRequest, MessageResponse]):
    def execute(self, request: RevenueReportRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-67")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        department = request.department or next(iter(business.departments(roles)), None)
        if department is None:
            raise CostsheetNotFoundError("Chưa có báo cáo để chốt.")
        business.ensure_department(roles, department)
        repository = RevenueReportRepository()
        report = repository.of_month(department, request.month, request.year)
        if report is None or not report.file_name:
            raise CostsheetNotFoundError(f"Chưa có báo cáo tháng {request.month:02d}/{request.year} để chốt.")
        business.ensure_draft(report)
        repository.update(report.model_copy(update={
            "status": ReportStatus.LOCKED, "locked_by": access.username(user),
            "locked_by_name": access.display_name(user), "locked_at": datetime.now(UTC),
        }))  # fmt: skip
        self.logger.info("UC-67 %s %02d/%s locked", department.value, request.month, request.year)
        return MessageResponse(
            message=f"Đã chốt báo cáo doanh thu {department.value} tháng {request.month:02d}/{request.year}."
        )
