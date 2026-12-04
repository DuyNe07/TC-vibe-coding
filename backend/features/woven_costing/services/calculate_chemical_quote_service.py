"""UC-76 tính giá dòng báo giá hóa chất đang nhập, chưa lưu (phase 2, 2026-12-03, BR-133..BR-136, BR-147)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import ChemicalQuoteResponseBuilder, quote_values
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.dto.quote_dto import ChemicalQuoteRequest, ChemicalQuoteResponse
from backend.features.woven_costing.models.chemical_quote import ChemicalQuote
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, rate_on
from backend.features.woven_costing.repositories.quote_repository import ChemicalQuoteRepository


class CalculateChemicalQuoteService(BaseService[ChemicalQuoteRequest, ChemicalQuoteResponse]):
    def execute(self, request: ChemicalQuoteRequest) -> ChemicalQuoteResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-76")
        stored = ChemicalQuoteRepository().get(request.quote.id) if request.quote.id else None
        base = stored or ChemicalQuote(quote_code="", kind=request.quote.kind)
        quote = base.model_copy(update=quote_values(request.quote))
        today = date.today()
        prices = ChemicalPriceBusiness()
        price_list = prices.effective(price_lists(), today)
        rate = rate_on(today) or (price_list.exchange_rate if price_list else None)
        result = ChemicalQuoteBusiness().calculate(quote, price_list, rate, norm_set_on(today).tables)
        quote = quote.model_copy(update={"result": result})
        return ChemicalQuoteResponseBuilder(quote, [], [], True, list(result.errors)).build()
