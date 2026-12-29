"""UC-91 "Lưu" of the "Email của tôi" box: my address (BR-153), the types I switched off (4.37, BR-149) and the copy
when I submit (BR-191)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.email_dto import SaveMyEmailSettingsRequest
from backend.features.woven_costing.models.email import COPY_TYPE, SWITCHABLE_TYPES, EmailPreference, RecipientEmail
from backend.features.woven_costing.repositories.email_repository import (
    EmailPreferenceRepository,
    RecipientEmailRepository,
)


class SaveMyEmailSettingsService(BaseService[SaveMyEmailSettingsRequest, MessageResponse]):
    exclusive = (RecipientEmailRepository, EmailPreferenceRepository)

    def execute(self, request: SaveMyEmailSettingsRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-91")
        me, name = access.username(user), access.display_name(user)
        addresses = RecipientEmailRepository()
        found = addresses.of(me)
        if request.email.strip():
            email = EmailBusiness().clean_email(request.email)
            values = {"email": email, "display_name": name, "updated_by": me, "updated_by_name": name}
            if found is None:
                addresses.add(RecipientEmail(username=me, **values))
            elif found.email != email:
                addresses.update(found.model_copy(update=values))
        elif found is not None:
            addresses.delete(found.id)
        wanted_off = {t for t in SWITCHABLE_TYPES if t.value in set(request.disabled)}
        preferences = EmailPreferenceRepository()
        rows = preferences.of_user(me)
        current = {p.email_type: p for p in rows if not p.enabled}
        for kind, row in current.items():
            if kind not in wanted_off:
                preferences.delete(row.id)  # switched on again: the row is flagged deleted
        for kind in wanted_off - set(current):
            preferences.add(EmailPreference(username=me, email_type=kind, enabled=False))
        copies = [p for p in rows if p.enabled and p.email_type == COPY_TYPE]  # BR-191 "Nhận bản sao ..."
        if request.copy_on_submit and not copies:
            preferences.add(EmailPreference(username=me, email_type=COPY_TYPE, enabled=True))
        elif not request.copy_on_submit:
            for row in copies:
                preferences.delete(row.id)  # switched off: the row is flagged deleted
        self.logger.info("UC-91 %s e-mail settings saved (%s types off)", me, len(wanted_off))
        if not request.email.strip():
            return MessageResponse(message="Đã lưu. Bạn chưa có email nên sẽ không nhận email của ứng dụng.")
        return MessageResponse(message=f"Đã lưu email của bạn: {request.email.strip().lower()}.")
