"""UC-94 the people of the "Gửi email" window: users of the app with an address (BR-156)."""

from backend.core.base import BaseService, EmptyRequest
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.email_dto import RecipientOptionDTO, RecipientOptionsResponse
from backend.features.woven_costing.repositories.email_data import address_book


class ListEmailRecipientOptionsService(BaseService[EmptyRequest, RecipientOptionsResponse]):
    def execute(self, request: EmptyRequest) -> RecipientOptionsResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-94")
        book = address_book()
        rows = [RecipientOptionDTO(username=u.username, display_name=u.display_name, email=book.emails[u.username.lower()])
                for u in book.users if book.emails.get(u.username.lower())]  # fmt: skip
        return RecipientOptionsResponse(rows=rows)
