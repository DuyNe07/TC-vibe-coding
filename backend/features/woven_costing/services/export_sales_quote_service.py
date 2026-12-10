"""UC-81 Phiếu "Báo giá cho Sales" (F-18) from approved quote codes (phase 2, 2026-12-03, BR-136)."""

from datetime import date

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.builders.quote_file_builders import SalesQuoteBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.quote_dto import SalesQuoteRequest
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.repositories.quote_data import price_lists, quotes_in_use, rate_on
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository

MAX_CODES = 10


class ExportSalesQuoteService(BaseService[SalesQuoteRequest, FileDownloadDTO]):
    def execute(self, request: SalesQuoteRequest) -> FileDownloadDTO:
        AccessBusiness().ensure_use_case(self.current_user, "UC-81")
        in_use = quotes_in_use()
        codes = [c.strip().upper() for c in request.codes if c.strip()][:MAX_CODES]
        missing = [c for c in codes if c not in in_use]
        if not codes or missing:
            raise WovenFileError(
                "Chọn ít nhất 1 mã báo giá đã duyệt."
                if not codes
                else f"Mã chưa có giá đã duyệt: {', '.join(missing)}."
            )
        today = date.today()
        price_list = ChemicalPriceBusiness().effective(price_lists(), today)
        rate = rate_on(today) or (price_list.exchange_rate if price_list else None)
        if not rate:
            raise WovenFileError("Chưa có tỷ giá tháng này để đổi USD. Liên hệ SO cập nhật tỷ giá.")
        info = {"Số đơn hàng": request.order_no, "Khách hàng": request.customer, "Mã hàng": request.item_code,
                "Sản lượng": f"{request.quantity or ''} {request.unit}".strip(), "Quy trình": request.process}  # fmt: skip
        name = f"bao-gia-cho-sales-{request.order_no or today.strftime('%Y%m%d')}.xlsx"
        return self._in_my_language(SalesQuoteBuilder(info, [in_use[c] for c in codes], rate, name).build())

    def _in_my_language(self, file: FileDownloadDTO) -> FileDownloadDTO:
        """BR-179: the file in the language of the person who clicked (Tiếng Việt: unchanged)."""
        user = self.current_user
        language = UserLanguageRepository().language_of(user.username if user else None)
        translation = TranslationBusiness(language)
        return localize_workbook(file, translation.text) if translation.english else file
