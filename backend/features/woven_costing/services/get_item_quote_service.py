"""UC-84 Xem báo giá từng mặt hàng (blank one for "Tạo báo giá"), with the stage list of the norm set, the chemical
names and the approved quote codes the stages may use (phase 2, 2026-12-03)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import ItemQuoteResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.item_quote_business import ItemQuoteBusiness
from backend.features.woven_costing.dto.quote_dto import GetQuoteRequest, ItemQuoteResponse, StageOptionDTO
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.access import QUOTE_STAFF, USE_CASE_ROLES
from backend.features.woven_costing.models.item_quote import ItemQuote
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, quotes_in_use
from backend.features.woven_costing.repositories.quote_repository import ItemQuoteRepository


class GetItemQuoteService(BaseService[GetQuoteRequest, ItemQuoteResponse]):
    def execute(self, request: GetQuoteRequest) -> ItemQuoteResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-84")
        today = date.today()
        repository = ItemQuoteRepository()
        staff = access.has_any(user, QUOTE_STAFF)
        can_edit = access.has_any(user, USE_CASE_ROLES["UC-82"])
        if request.quote_id:
            quote = repository.get(request.quote_id)
            if quote is None or (not staff and not quote.usable):
                raise CostsheetNotFoundError("Không tìm thấy báo giá từng mặt hàng.")
            versions = repository.versions(quote.item_quote_no)
        else:
            quote, versions = ItemQuote(item_quote_no="", quote_date=today), []
        latest = not versions or versions[-1].id == quote.id
        actions = ChemicalQuoteBusiness().actions(quote.status, latest, can_edit,
                                                   access.has_any(user, USE_CASE_ROLES["UC-78"]))  # fmt: skip
        norms = norm_set_on(today)
        options = [StageOptionDTO(workshop=row.workshop, stage=row.stage, name=row.name, loss_rate=loss,
                                  divide_shrink=divide) for row, loss, divide in ItemQuoteBusiness().stage_defaults(norms.tables)]  # fmt: skip
        current = ChemicalPriceBusiness().effective(price_lists(), today)
        names = sorted(
            {r.name for r in (current.rows if current else [])} | {b.name for b in (current.blends if current else [])}
        )
        codes = sorted(code for code, q in quotes_in_use().items() if q.usable)
        return ItemQuoteResponseBuilder(quote, versions if staff else [quote], actions, can_edit and latest, options,
                                        names, codes).build()  # fmt: skip
