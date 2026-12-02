"""UC-04: download the sewing numbers template of a sewing unit."""

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.daily_production_report.builders.sewing_template_builder import SewingTemplateBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.constants import SEWING_UNITS
from backend.features.daily_production_report.dto.entry_dto import SewingTemplateRequest
from backend.features.daily_production_report.exceptions import NotSewingUnitError


class DownloadSewingTemplateService(BaseService[SewingTemplateRequest, FileDownloadDTO]):
    def execute(self, request: SewingTemplateRequest) -> FileDownloadDTO:
        unit = AccessBusiness.unit_of(request.unit_code)
        if unit not in SEWING_UNITS:
            raise NotSewingUnitError()
        self.logger.info("Sewing template for %s", unit.value)
        return SewingTemplateBuilder(unit).build()
