"""UC-113 the window "Email sẽ gửi cho" of the revenue report: who would receive this e-mail (BR-226, BR-227)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_recipient_business import RevenueRecipientBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.email_dto import ReportRecipientLineDTO, ReportRecipientsResponse
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.email_data import address_book
from backend.features.woven_costing.repositories.email_repository import RevenueRecipientRepository


class GetReportRecipientsService(BaseService[RevenueReportRequest, ReportRecipientsResponse]):
    def execute(self, request: RevenueReportRequest) -> ReportRecipientsResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-113")
        reports = RevenueReportBusiness()
        roles = access.roles(user)
        department = request.department or next(iter(reports.departments(roles)), None)
        if department is None:
            raise CostsheetNotFoundError("Tài khoản của bạn chưa có vai trò ngành.")
        reports.ensure_department(roles, department)
        saved = RevenueRecipientRepository().of(department.value)
        lines = RevenueRecipientBusiness().lines(department.value, saved, address_book(), access.username(user),
                                                 access.display_name(user))  # fmt: skip
        self.logger.info("UC-113 %s: %s people", department.value, len(lines))
        return ReportRecipientsResponse(
            department=department, configured=saved is not None,
            lines=[ReportRecipientLineDTO(**line.model_dump()) for line in lines],
        )  # fmt: skip
