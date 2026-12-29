"""UC-90 Screen 16 "Email người nhận": every user of the app with his address (SO)."""

from backend.core.base import BaseService, EmptyRequest, stamp_of
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.email_dto import RecipientListResponse, RecipientRowDTO
from backend.features.woven_costing.models.access import ROLE_LABELS
from backend.features.woven_costing.models.enums import RoleCode
from backend.features.woven_costing.repositories.email_data import app_users
from backend.features.woven_costing.repositories.email_repository import RecipientEmailRepository

LABELS = {r.value: label for r, label in ROLE_LABELS.items()}


class ListRecipientEmailsService(BaseService[EmptyRequest, RecipientListResponse]):
    def execute(self, request: EmptyRequest) -> RecipientListResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-90")
        saved = {r.username.lower(): r for r in RecipientEmailRepository().list_all()}
        rows: list[RecipientRowDTO] = []
        for user in app_users():
            found = saved.pop(user.username.lower(), None)
            rows.append(RecipientRowDTO(
                username=user.username, display_name=user.display_name,
                roles=", ".join(LABELS.get(r, r) for r in user.roles if r in {c.value for c in RoleCode}),
                email=found.email if found else "", updated_by_name=found.updated_by_name if found else "",
                updated_at=found.updated_at if found else None, data_stamp=stamp_of([found]),
            ))  # fmt: skip
        for left in saved.values():  # an address kept for an account that no longer has a role of the app
            rows.append(RecipientRowDTO(username=left.username, display_name=left.display_name or left.username,
                                        roles="(không còn vai trò)", email=left.email,
                                        updated_by_name=left.updated_by_name, updated_at=left.updated_at,
                                        data_stamp=stamp_of([left])))  # fmt: skip
        self.logger.info("UC-90 %s users, %s with e-mail", len(rows), sum(1 for r in rows if r.email))
        return RecipientListResponse(rows=rows)
