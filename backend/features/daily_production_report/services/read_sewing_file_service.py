"""UC-05: read a sewing numbers file into the entry form (nothing is saved)."""

from backend.core.base import BaseService
from backend.features.daily_production_report.builders.sewing_file_builder import SewingFileBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.file_rules import ExcelFileRule
from backend.features.daily_production_report.constants import SEWING_UNITS
from backend.features.daily_production_report.dto.entry_dto import ReadSewingFileRequest, ReadSewingFileResponse
from backend.features.daily_production_report.exceptions import NotSewingUnitError

FILLED_MESSAGE = 'Đã điền số từ file. Kiểm tra lại rồi bấm "Gửi số".'


class ReadSewingFileService(BaseService[ReadSewingFileRequest, ReadSewingFileResponse]):
    def execute(self, request: ReadSewingFileRequest) -> ReadSewingFileResponse:
        access_business = AccessBusiness()
        unit = access_business.unit_of(request.unit_code)
        if unit not in SEWING_UNITS:
            raise NotSewingUnitError()
        access_business.ensure_unit(access_business.access_from(self.current_user), unit)
        ExcelFileRule().check(request.file)  # BR-70
        values = SewingFileBuilder(unit, request.file).build()
        self.logger.info("Read sewing file %s for %s: %s cells", request.file.filename, unit.value, len(values))
        return ReadSewingFileResponse(values=values, message=FILLED_MESSAGE)
