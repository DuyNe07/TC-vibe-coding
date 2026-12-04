"""UC-74 "Tải file mẫu" F-16 filled with the price list shown, column Loại tiền filled (phase 2, 2026-12-03)."""

from datetime import date

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.quote_file_builders import ChemicalPriceTemplateBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.dto.quote_dto import PriceListRequest
from backend.features.woven_costing.repositories.quote_data import price_lists


class DownloadChemicalPriceTemplateService(BaseService[PriceListRequest, FileDownloadDTO]):
    def execute(self, request: PriceListRequest) -> FileDownloadDTO:
        AccessBusiness().ensure_use_case(self.current_user, "UC-74")
        lists = price_lists()
        current = next((p for p in lists if p.id == request.price_list_id), None) or ChemicalPriceBusiness().effective(
            lists, date.today()
        )
        return ChemicalPriceTemplateBuilder(current).build()
