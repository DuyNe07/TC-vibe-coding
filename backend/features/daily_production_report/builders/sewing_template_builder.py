"""UC-04: template of the sewing numbers ``mau-so-may-<UNIT>.xlsx``, sheet ``May`` (5.1)."""

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.daily_production_report.constants import (
    NEW_LINE,
    OLD_LINE,
    SEWING_ALL_LINES,
    SEWING_COLUMNS,
    SEWING_FILE_UNIT_NAMES,
    SEWING_SHEET,
    SEWING_TEMPLATE_NAME,
)
from backend.features.daily_production_report.models.enums import UnitCode
from backend.shared.file_io import ExcelWriter


class SewingTemplateBuilder(BaseBuilder[FileDownloadDTO]):
    def __init__(self, unit_code: UnitCode) -> None:
        self.unit_code = unit_code

    def build(self) -> FileDownloadDTO:
        name = SEWING_FILE_UNIT_NAMES[self.unit_code]
        lines = (OLD_LINE, NEW_LINE) if self.unit_code == UnitCode.SEW_XM1VL else (SEWING_ALL_LINES,)
        rows = [{column: None for column in SEWING_COLUMNS} | {"Xưởng": name, "Nhóm chuyền": line} for line in lines]
        return FileDownloadDTO(
            filename=SEWING_TEMPLATE_NAME.format(unit=self.unit_code.value),
            content=ExcelWriter().write({SEWING_SHEET: rows}),
            mime_type=MimeType.XLSX,
        )
