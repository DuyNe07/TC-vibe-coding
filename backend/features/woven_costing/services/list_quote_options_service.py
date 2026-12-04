"""UC-85 / UC-86 the lines Sales may pick on Screens 2 / 8: approved chemical quotes of a kind (customer of the
document + all customers) or approved item quotes, and the SY names suggested for the fabric (phase 2, 2026-12-03,
BR-142, BR-143, BR-147)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import item_option_dto, option_dto
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.quote_pick_business import QuotePickBusiness
from backend.features.woven_costing.constants import ARTICLE_PREFIX_LENGTH
from backend.features.woven_costing.dto.quote_dto import QuoteOptionsRequest, QuoteOptionsResponse
from backend.features.woven_costing.repositories.fabric_repository import FabricRepository
from backend.features.woven_costing.repositories.quote_data import items_in_use, quotes_in_use
from backend.features.woven_costing.repositories.quote_repository import SyMemoryRepository


class ListQuoteOptionsService(BaseService[QuoteOptionsRequest, QuoteOptionsResponse]):
    def execute(self, request: QuoteOptionsRequest) -> QuoteOptionsResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-85")
        tcfno = request.tcfno.strip().upper()
        prefix = tcfno[:ARTICLE_PREFIX_LENGTH]
        if request.kind is None:  # BR-143 item quotes, same fabric / OC first
            items = [q for q in items_in_use().values() if q.usable]
            items.sort(key=lambda q: (not (prefix and q.item_code.upper().startswith(prefix)), q.item_quote_no))
            return QuoteOptionsResponse(options=[item_option_dto(q) for q in items])
        business = QuotePickBusiness()
        quotes = business.options(list(quotes_in_use().values()), request.kind, request.customer)
        quotes.sort(key=lambda q: (not (prefix and q.item_code.upper().startswith(prefix)), q.sy_item, q.quote_code))
        memory = SyMemoryRepository().of(tcfno) if tcfno else None
        fabric = FabricRepository().by_tcfno(tcfno) if tcfno else None
        suggestions = business.suggestions(memory.sy_item if memory else "", fabric.sy_item if fabric else "", tcfno)
        return QuoteOptionsResponse(options=[option_dto(q) for q in quotes], suggestions=suggestions)
