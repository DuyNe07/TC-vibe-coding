"""F-21 Kết quả tải nhiều file costsheet (extension 2026-12-10, UC-104): the result rows as an Excel file, in the
language of the person who clicks (BR-179)."""

from datetime import date

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.costsheet_batch_builders import BatchExportBuilder
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.costsheet_import_dto import CostsheetBatchExportRequest
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class ExportCostsheetBatchService(BaseService[CostsheetBatchExportRequest, FileDownloadDTO]):
    def __init__(self, today: date | None = None) -> None:
        self.today = today or date.today()

    def execute(self, request: CostsheetBatchExportRequest) -> FileDownloadDTO:
        file = BatchExportBuilder(request.rows, f"ket-qua-tai-costsheet-{self.today:%Y%m%d}.xlsx").build()
        self.logger.info("F-21 export of %s rows", len(request.rows))
        user = self.current_user
        translation = TranslationBusiness(UserLanguageRepository().language_of(user.username if user else None))
        return localize_workbook(file, translation.text) if translation.english else file
