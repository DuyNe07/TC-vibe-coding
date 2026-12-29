"""UC-85 / UC-86 "Dùng giá này": price, code and date of the chosen approved quote; the SY name is remembered for the
fabric code (phase 2, 2026-12-03, BR-142, BR-143, BR-147)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import pick_dto
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.quote_pick_business import QuotePickBusiness
from backend.features.woven_costing.dto.quote_dto import PickQuoteRequest, PickQuoteResponse
from backend.features.woven_costing.models.chemical_quote import SyMemory
from backend.features.woven_costing.repositories.quote_data import items_in_use, quotes_in_use
from backend.features.woven_costing.repositories.quote_repository import SyMemoryRepository


class PickQuoteService(BaseService[PickQuoteRequest, PickQuoteResponse]):
    exclusive = (SyMemoryRepository,)

    def execute(self, request: PickQuoteRequest) -> PickQuoteResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-86" if request.item else "UC-85")
        business = QuotePickBusiness()
        code = request.code.strip()
        if request.item:
            item = items_in_use().get(code)
            business.ensure_found(item is not None and item.usable, code)
            assert item is not None
            pick = business.pick_item(item)
            return PickQuoteResponse(pick=pick_dto(pick),
                                     message=f"Đã điền báo giá {code}: {pick.price:,.0f} đ/m.".replace(",", "."))  # fmt: skip
        quote = quotes_in_use().get(code)
        business.ensure_found(quote is not None and quote.usable, request.sy_item or code)
        assert quote is not None
        tcfno = request.tcfno.strip().upper()
        if tcfno and quote.sy_item:
            memory = SyMemoryRepository()
            found = memory.of(tcfno)
            if found is None:
                memory.add(SyMemory(tcfno=tcfno, sy_item=quote.sy_item))
            elif found.sy_item != quote.sy_item:
                memory.update(found.model_copy(update={"sy_item": quote.sy_item}))
        pick = business.pick(quote)
        return PickQuoteResponse(
            pick=pick_dto(pick), message=f"Đã điền giá {code}: {pick.price:,.0f} đ/m.".replace(",", ".")
        )
