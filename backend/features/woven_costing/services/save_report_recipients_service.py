"""UC-112 "Lưu danh sách": who receives the revenue report of one department (SO, BR-226, BR-228)."""

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_recipient_business import RevenueRecipientBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.email_dto import SaveReportRecipientsRequest
from backend.features.woven_costing.models.email import RevenueRecipients
from backend.features.woven_costing.repositories.email_repository import RevenueRecipientRepository


class SaveReportRecipientsService(BaseService[SaveReportRecipientsRequest, MessageResponse]):
    exclusive = (RevenueRecipientRepository,)

    def execute(self, request: SaveReportRecipientsRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        business = RevenueRecipientBusiness()
        business.ensure_editor(access.roles(user))
        name = request.department.value
        values = {
            "to_users": request.to_users, "to_addresses": request.to_addresses, "cc_users": request.cc_users,
            "cc_addresses": request.cc_addresses, "updated_by": access.username(user),
            "updated_by_name": access.display_name(user),
        }  # fmt: skip
        repository = RevenueRecipientRepository()
        found = repository.of(name)
        ensure_unchanged(request.data_stamp, [found])
        if found is None:
            repository.add(business.cleaned(RevenueRecipients(department=name, **values)))
        else:
            repository.update(business.cleaned(found.model_copy(update=values)))
        self.logger.info("UC-112 recipients of %s saved by %s", name, access.username(user))
        return MessageResponse(message=f"Đã lưu người nhận báo cáo doanh thu ngành {name}.")
