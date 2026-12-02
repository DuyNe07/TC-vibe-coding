"""UC-21: history template ``mau-lich-su-bao-cao-san-xuat.xlsx`` (5.2): one sheet per unit, headers only."""

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.daily_production_report.constants import (
    HISTORY_DATE_COLUMN,
    HISTORY_NOTE_COLUMN,
    HISTORY_TEMPLATE_NAME,
    UNIT_FIELDS,
    UNITS,
)
from backend.features.daily_production_report.models.enums import UnitCode
from backend.shared.file_io import ExcelWriter


def history_columns(unit_code: UnitCode) -> list[str]:
    """``Ngày``, the cells of 4.2a in order (Vietnamese labels), ``Ghi chú``."""
    return [HISTORY_DATE_COLUMN, *(field.label for field in UNIT_FIELDS[unit_code]), HISTORY_NOTE_COLUMN]


class HistoryTemplateBuilder(BaseBuilder[FileDownloadDTO]):
    def build(self) -> FileDownloadDTO:
        # ExcelWriter writes the keys of the first row as headers: one row of empty cells gives a header-only sheet
        sheets = {unit.sheet_name: [dict.fromkeys(history_columns(unit.code))] for unit in UNITS}
        content = ExcelWriter().write(sheets)
        return FileDownloadDTO(filename=HISTORY_TEMPLATE_NAME, content=content, mime_type=MimeType.XLSX)
