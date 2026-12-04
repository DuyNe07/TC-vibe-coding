"""UC-84 Danh sách báo giá từng mặt hàng: latest version of every number; Sales see approved ones only (phase 2,
2026-12-03)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import item_dto
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.quote_dto import ItemQuoteListRequest, ItemQuoteListResponse
from backend.features.woven_costing.models.access import QUOTE_STAFF, USE_CASE_ROLES
from backend.features.woven_costing.models.enums import QuoteStatus
from backend.features.woven_costing.repositories.quote_data import item_versions


class ListItemQuotesService(BaseService[ItemQuoteListRequest, ItemQuoteListResponse]):
    def execute(self, request: ItemQuoteListRequest) -> ItemQuoteListResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-84")
        staff = access.has_any(user, QUOTE_STAFF)
        text, customer = request.text.strip().casefold(), request.customer.strip().casefold()
        rows = []
        for versions in item_versions().values():
            approved = [v for v in versions if v.status == QuoteStatus.APPROVED]
            quote = versions[-1] if staff else (approved[-1] if approved else None)
            if quote is None or (not staff and not quote.usable):
                continue
            if text and text not in f"{quote.item_quote_no} {quote.item_code} {quote.oc_no} {quote.sy_item}".casefold():
                continue
            if customer and customer not in quote.customer_name.casefold():
                continue
            if request.status is not None and quote.status != request.status:
                continue
            if request.date_from and quote.quote_date < request.date_from:
                continue
            if request.date_to and quote.quote_date > request.date_to:
                continue
            rows.append(item_dto(quote, bool(approved) and quote.id == approved[-1].id))
        rows.sort(key=lambda r: r.item_quote_no, reverse=True)
        return ItemQuoteListResponse(rows=rows, can_edit=access.has_any(user, USE_CASE_ROLES["UC-82"]),
                                     can_approve=access.has_any(user, USE_CASE_ROLES["UC-78"]))  # fmt: skip
