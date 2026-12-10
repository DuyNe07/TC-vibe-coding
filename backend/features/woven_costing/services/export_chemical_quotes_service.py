"""UC-80 "Xuất Excel" các dòng báo giá hóa chất đang xem (phase 2, 2026-12-03)."""

from datetime import date

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.builders.quote_file_builders import ChemicalQuotesExportBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.quote_dto import ChemicalQuoteListRequest
from backend.features.woven_costing.models.access import QUOTE_STAFF
from backend.features.woven_costing.models.enums import QuoteStatus
from backend.features.woven_costing.repositories.quote_data import quote_versions
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class ExportChemicalQuotesService(BaseService[ChemicalQuoteListRequest, FileDownloadDTO]):
    def execute(self, request: ChemicalQuoteListRequest) -> FileDownloadDTO:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-80")
        staff = access.has_any(user, QUOTE_STAFF)
        text = request.text.strip().casefold()
        customer, treatment = request.customer.strip().casefold(), request.treatment.strip().casefold()
        quotes = []
        for versions in quote_versions().values():
            approved = [v for v in versions if v.status == QuoteStatus.APPROVED]
            quote = versions[-1] if staff else (approved[-1] if approved else None)
            if quote is None or quote.kind != request.kind or (not staff and not quote.usable):
                continue
            if text and text not in f"{quote.quote_code} {quote.sy_item} {quote.tc_item} {quote.item_code}".casefold():
                continue
            if customer and customer not in (quote.customer_name or "tất cả").casefold():
                continue
            if treatment and treatment not in quote.treatment.casefold():
                continue
            if request.status is not None and quote.status != request.status:
                continue
            quotes.append(quote)
        quotes.sort(key=lambda q: q.quote_code)
        name = f"bao-gia-{request.kind.value.lower().replace(' ', '-')}-{date.today():%Y%m%d}.xlsx"
        return self._in_my_language(ChemicalQuotesExportBuilder(quotes, name).build())

    def _in_my_language(self, file: FileDownloadDTO) -> FileDownloadDTO:
        """BR-179: the file in the language of the person who clicked (Tiếng Việt: unchanged)."""
        user = self.current_user
        language = UserLanguageRepository().language_of(user.username if user else None)
        translation = TranslationBusiness(language)
        return localize_workbook(file, translation.text) if translation.english else file
