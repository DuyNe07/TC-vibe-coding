"""UC-84 "Xuất Excel" 1 báo giá từng mặt hàng (F-19) (phase 2, 2026-12-03)."""

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.builders.quote_file_builders import ItemQuoteExportBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.quote_dto import GetQuoteRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.access import QUOTE_STAFF
from backend.features.woven_costing.repositories.quote_repository import ItemQuoteRepository
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class ExportItemQuoteService(BaseService[GetQuoteRequest, FileDownloadDTO]):
    def execute(self, request: GetQuoteRequest) -> FileDownloadDTO:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-84")
        quote = ItemQuoteRepository().get(request.quote_id)
        if quote is None or (not access.has_any(user, QUOTE_STAFF) and not quote.usable):
            raise CostsheetNotFoundError("Không tìm thấy báo giá từng mặt hàng.")
        return self._in_my_language(ItemQuoteExportBuilder(quote).build())

    def _in_my_language(self, file: FileDownloadDTO) -> FileDownloadDTO:
        """BR-179: the file in the language of the person who clicked (Tiếng Việt: unchanged)."""
        user = self.current_user
        language = UserLanguageRepository().language_of(user.username if user else None)
        translation = TranslationBusiness(language)
        return localize_workbook(file, translation.text) if translation.english else file
