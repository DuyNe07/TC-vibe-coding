"""BR-238 Xuất danh sách mã vải mà hai nguồn khai khác sợi."""

from datetime import date

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.builders.standard_builders import FabricDifferencesFileBuilder
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.standard_dto import ExportFabricDifferencesRequest
from backend.features.woven_costing.models.standard_source import yarns_differ
from backend.features.woven_costing.repositories.fabric_repository import load_fabric_sets
from backend.features.woven_costing.repositories.standard_repository import YarnNameRepository
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class ExportFabricDifferencesService(BaseService[ExportFabricDifferencesRequest, FileDownloadDTO]):
    def execute(self, request: ExportFabricDifferencesRequest) -> FileDownloadDTO:
        names, keyword = YarnNameRepository().names(), request.keyword.strip().casefold()
        rows = [f for _, f in sorted(load_fabric_sets().items())
                if yarns_differ(f, names) and keyword in f"{f.base.tcfno} {f.base.fabric_name}".casefold()]  # fmt: skip
        self.logger.info("BR-238 %s codes with different yarns exported", len(rows))
        file = FabricDifferencesFileBuilder(rows, f"ma-vai-khac-soi-{date.today():%Y%m%d}.xlsx").build()
        user = self.current_user
        translation = TranslationBusiness(UserLanguageRepository().language_of(user.username if user else None))
        return localize_workbook(file, translation.text) if translation.english else file
