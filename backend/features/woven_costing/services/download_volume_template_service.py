"""UC-65 "Tải file mẫu" of the monthly volume file F-13 (extension 2026-12-02)."""

from backend.core.base import BaseService, EmptyRequest, FileDownloadDTO
from backend.features.woven_costing.builders.revenue_builders import VolumeTemplateBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness


class DownloadVolumeTemplateService(BaseService[EmptyRequest, FileDownloadDTO]):
    def execute(self, request: EmptyRequest) -> FileDownloadDTO:
        AccessBusiness().ensure_use_case(self.current_user, "UC-65")
        self.logger.info("UC-65 volume file template downloaded")
        return VolumeTemplateBuilder().build()
