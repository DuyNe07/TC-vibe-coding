"""UC-91 the "Email của tôi" box of Screen 3: my address and the e-mail types I receive (4.37)."""

from backend.core.base import BaseService, EmptyRequest
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.email_dto import EmailTypeSettingDTO, MyEmailSettingsResponse
from backend.features.woven_costing.models.email import EMAIL_TYPE_LABELS, SWITCHABLE_TYPES
from backend.features.woven_costing.repositories.email_repository import (
    EmailPreferenceRepository,
    RecipientEmailRepository,
)


class GetMyEmailSettingsService(BaseService[EmptyRequest, MyEmailSettingsResponse]):
    def execute(self, request: EmptyRequest) -> MyEmailSettingsResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-91")
        me = access.username(user)
        found = RecipientEmailRepository().of(me)
        off = {p.email_type for p in EmailPreferenceRepository().of_user(me) if not p.enabled}
        types = [EmailTypeSettingDTO(code=t.value, label=EMAIL_TYPE_LABELS[t], enabled=t not in off)
                 for t in SWITCHABLE_TYPES]  # fmt: skip
        return MyEmailSettingsResponse(username=me, display_name=access.display_name(user),
                                       email=found.email if found else "", types=types)  # fmt: skip
