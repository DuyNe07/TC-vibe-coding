"""UC-112 "Dùng lại theo vai trò": the list of a department is flagged deleted, the recipients by role are back."""

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_recipient_business import RevenueRecipientBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.email_dto import ResetReportRecipientsRequest
from backend.features.woven_costing.repositories.email_repository import RevenueRecipientRepository


class ResetReportRecipientsService(BaseService[ResetReportRecipientsRequest, MessageResponse]):
    exclusive = (RevenueRecipientRepository,)

    def execute(self, request: ResetReportRecipientsRequest) -> MessageResponse:
        access = AccessBusiness()
        RevenueRecipientBusiness().ensure_editor(access.roles(self.current_user))
        name = request.department.value
        repository = RevenueRecipientRepository()
        found = repository.of(name)
        ensure_unchanged(request.data_stamp, [found])
        if found is not None:
            repository.delete(found.id)
        self.logger.info("UC-112 recipients of %s back to the roles by %s", name, access.username(self.current_user))
        return MessageResponse(message=f"Báo cáo doanh thu ngành {name} gửi theo vai trò.")
