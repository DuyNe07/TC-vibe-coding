"""UC-90 "Xoá email": the address of a user is flagged deleted (kept in the database, BR-153)."""

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.email_dto import DeleteRecipientEmailRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.email_repository import RecipientEmailRepository


class DeleteRecipientEmailService(BaseService[DeleteRecipientEmailRequest, MessageResponse]):
    exclusive = (RecipientEmailRepository,)

    def execute(self, request: DeleteRecipientEmailRequest) -> MessageResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-90")
        repository = RecipientEmailRepository()
        found = repository.of(request.username)
        ensure_unchanged(request.data_stamp, [found])
        if found is None:
            raise CostsheetNotFoundError("Người này chưa có email.")
        repository.delete(found.id)
        self.logger.info("UC-90 e-mail of %s deleted", found.username)
        return MessageResponse(message=f"Đã xoá email của {found.display_name or found.username}.")
