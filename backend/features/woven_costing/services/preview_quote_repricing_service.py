"""UC-79 "Tính lại theo giá mới": approved quotes priced with the chemical price list in force today, not saved
(phase 2, 2026-12-03, BR-139)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.item_quote_business import ItemQuoteBusiness
from backend.features.woven_costing.business.numbers import div
from backend.features.woven_costing.dto.quote_dto import QuoteTarget, RepriceRequest, RepriceResponse, RepriceRowDTO
from backend.features.woven_costing.models.enums import QuoteStatus
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, quotes_in_use, rate_on
from backend.features.woven_costing.repositories.quote_repository import ChemicalQuoteRepository, ItemQuoteRepository

HUNDRED = 100


class PreviewQuoteRepricingService(BaseService[RepriceRequest, RepriceResponse]):
    def execute(self, request: RepriceRequest) -> RepriceResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-79")
        today = date.today()
        prices = ChemicalPriceBusiness()
        price_list = prices.ensure_effective(prices.effective(price_lists(), today), today)
        rate = rate_on(today) or price_list.exchange_rate
        norms = norm_set_on(today)
        rows: list[RepriceRowDTO] = []
        if request.target == QuoteTarget.CHEMICAL:
            business = ChemicalQuoteBusiness()
            repository = ChemicalQuoteRepository()
            for quote_id in request.quote_ids:
                quote = repository.get(quote_id)
                if quote is None or quote.status != QuoteStatus.APPROVED:
                    continue
                new = business.calculate(quote, price_list, rate, norms.tables).price_vnd
                rows.append(self._row(quote.id, quote.quote_code, quote.sy_item or quote.item_code,
                                      quote.result.price_vnd, new))  # fmt: skip
        else:
            in_use = quotes_in_use()
            items = ItemQuoteRepository()
            for quote_id in request.quote_ids:
                quote = items.get(quote_id)
                if quote is None or quote.status != QuoteStatus.APPROVED:
                    continue
                result = ItemQuoteBusiness().calculate(
                    quote, norms.tables, norms.norm_set_code, price_list, rate,
                    lambda code: in_use[code].result.price_vnd if code in in_use and in_use[code].usable else None,
                )  # fmt: skip
                rows.append(self._row(quote.id, quote.item_quote_no, quote.item_code, quote.result.total, result.total))
        changed = sum(1 for r in rows if r.difference)
        return RepriceResponse(rows=rows, price_list_code=price_list.price_list_code,
                               message=f"{changed} / {len(rows)} báo giá đổi giá theo bảng {price_list.price_list_code}.")  # fmt: skip

    def _row(self, quote_id: str, code: str, label: str, old, new) -> RepriceRowDTO:  # type: ignore[no-untyped-def]
        difference = (new - old) if old is not None and new is not None else None
        percent = div(difference * HUNDRED, old) if difference is not None and old else None
        return RepriceRowDTO(id=quote_id, code=code, label=label, old_price=old, new_price=new, difference=difference,
                             percent=percent)  # fmt: skip
