"""UC-61 "Tải file mẫu" of the OC file (F-11) on Screen 9, tab "Từ file OC" (2026-12-02)."""

from backend.core.base import BaseService, EmptyRequest, FileDownloadDTO
from backend.features.woven_costing.builders.department_builders import OcTemplateBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness


class DownloadOcTemplateService(BaseService[EmptyRequest, FileDownloadDTO]):
    def execute(self, request: EmptyRequest) -> FileDownloadDTO:
        AccessBusiness().ensure_use_case(self.current_user, "UC-61")
        self.logger.info("UC-61 OC file template downloaded")
        return OcTemplateBuilder().build()
