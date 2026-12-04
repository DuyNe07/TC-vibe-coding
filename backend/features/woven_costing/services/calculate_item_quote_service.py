"""UC-83 Tính báo giá từng mặt hàng đang nhập, chưa lưu (phase 2, 2026-12-03, BR-140)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import ItemQuoteResponseBuilder, item_values
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.item_quote_business import ItemQuoteBusiness
from backend.features.woven_costing.dto.quote_dto import ItemQuoteRequest, ItemQuoteResponse
from backend.features.woven_costing.models.item_quote import ItemQuote
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, quotes_in_use, rate_on
from backend.features.woven_costing.repositories.quote_repository import ItemQuoteRepository


class CalculateItemQuoteService(BaseService[ItemQuoteRequest, ItemQuoteResponse]):
    def execute(self, request: ItemQuoteRequest) -> ItemQuoteResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-83")
        today = date.today()
        stored = ItemQuoteRepository().get(request.quote.id) if request.quote.id else None
        day = request.quote.quote_date or today
        base = stored or ItemQuote(item_quote_no="", quote_date=day)
        quote = base.model_copy(update={**item_values(request.quote), "quote_date": day})
        prices = ChemicalPriceBusiness()
        price_list = prices.effective(price_lists(), day)
        rate = rate_on(day) or (price_list.exchange_rate if price_list else None)
        norms = norm_set_on(day)
        in_use = quotes_in_use()
        result = ItemQuoteBusiness().calculate(
            quote, norms.tables, norms.norm_set_code, price_list, rate,
            lambda code: in_use[code].result.price_vnd if code in in_use and in_use[code].usable else None,
        )  # fmt: skip
        return ItemQuoteResponseBuilder(quote.model_copy(update={"result": result}), [], [], True, [], [], []).build()
