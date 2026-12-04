"""UC-74 Xem bảng đơn giá hóa chất (phase 2, 2026-12-03, BR-132)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import PriceListResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness, chemical_key
from backend.features.woven_costing.dto.quote_dto import PriceListRequest, PriceListResponse
from backend.features.woven_costing.models.access import USE_CASE_ROLES
from backend.features.woven_costing.repositories.quote_data import price_lists, rate_on


class GetChemicalPriceListService(BaseService[PriceListRequest, PriceListResponse]):
    def execute(self, request: PriceListRequest) -> PriceListResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-74")
        business = ChemicalPriceBusiness()
        lists = price_lists()
        today = date.today()
        current = next((p for p in lists if p.id == request.price_list_id), None) or business.effective(lists, today)
        prices = business.index(current)
        blends = {b.name: prices.get(chemical_key(b.name)) for b in (current.blends if current else [])}
        can_edit = access.has_any(user, USE_CASE_ROLES["UC-73"])
        return PriceListResponseBuilder(lists, current, blends, can_edit, rate_on(today)).build()
