"""UC-90 / UC-91 save the e-mail address of a user (BR-153: SO for everybody, a user only his own)."""

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.email_dto import SaveRecipientEmailRequest
from backend.features.woven_costing.models.email import RecipientEmail
from backend.features.woven_costing.repositories.email_data import app_users
from backend.features.woven_costing.repositories.email_repository import RecipientEmailRepository


class SaveRecipientEmailService(BaseService[SaveRecipientEmailRequest, MessageResponse]):
    exclusive = (RecipientEmailRepository,)

    def execute(self, request: SaveRecipientEmailRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        me = access.username(user)
        username = request.username.strip()
        access.ensure_use_case(user, "UC-91")
        business = EmailBusiness()
        business.ensure_own(access.roles(user), me, username)  # someone else's address: SO only (UC-90)
        repository = RecipientEmailRepository()
        found = repository.of(username)
        ensure_unchanged(request.data_stamp, [found])
        name = next((u.display_name for u in app_users() if u.username.lower() == username.lower()),
                    found.display_name if found else username)  # fmt: skip
        if not request.email.strip():
            if found is not None:
                repository.delete(found.id)
            self.logger.info("UC-90 e-mail of %s removed by %s", username, me)
            return MessageResponse(message=f"Đã xoá email của {name}.")
        email = business.clean_email(request.email)
        values = {"email": email, "display_name": name, "updated_by": me, "updated_by_name": access.display_name(user)}
        if found is None:
            repository.add(RecipientEmail(username=username, **values))
        else:
            repository.update(found.model_copy(update=values))
        self.logger.info("UC-90 e-mail of %s saved by %s", username, me)
        return MessageResponse(message=f"Đã lưu email của {name}: {email}.")
