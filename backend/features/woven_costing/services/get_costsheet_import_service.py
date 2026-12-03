"""UC-71 Xem so sánh với file Excel (extension 2026-12-02, BR-130, BR-131)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.costsheet_import_builders import CostsheetImportViewBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.costsheet_import_dto import CostsheetImportRequest, CostsheetImportViewResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.costsheet_import_repository import CostsheetImportRepository
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository


class GetCostsheetImportService(BaseService[CostsheetImportRequest, CostsheetImportViewResponse]):
    def execute(self, request: CostsheetImportRequest) -> CostsheetImportViewResponse:
        sheet = CostsheetRepository().get(request.costsheet_id)
        if sheet is None:
            raise CostsheetNotFoundError("Không tìm thấy costsheet.")
        AccessBusiness().ensure_view(self.current_user, sheet)
        return CostsheetImportViewBuilder(CostsheetImportRepository().of_costsheet(sheet.id)).build()
