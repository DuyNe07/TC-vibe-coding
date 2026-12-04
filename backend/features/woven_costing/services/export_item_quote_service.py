"""UC-84 "Xuất Excel" 1 báo giá từng mặt hàng (F-19) (phase 2, 2026-12-03)."""

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.quote_file_builders import ItemQuoteExportBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.quote_dto import GetQuoteRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.access import QUOTE_STAFF
from backend.features.woven_costing.repositories.quote_repository import ItemQuoteRepository


class ExportItemQuoteService(BaseService[GetQuoteRequest, FileDownloadDTO]):
    def execute(self, request: GetQuoteRequest) -> FileDownloadDTO:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-84")
        quote = ItemQuoteRepository().get(request.quote_id)
        if quote is None or (not access.has_any(user, QUOTE_STAFF) and not quote.usable):
            raise CostsheetNotFoundError("Không tìm thấy báo giá từng mặt hàng.")
        return ItemQuoteExportBuilder(quote).build()
