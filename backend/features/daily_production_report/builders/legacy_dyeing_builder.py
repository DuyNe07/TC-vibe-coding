"""UC-22: legacy file of Nhuộm HCM ``DYEING - DAILY PRODUCTION REPORT <YEAR> - T<MM>.xlsx`` (5.4).

Sheet ``Daily report``: dates on the first row (each day = number + % columns), labels in the first 4 columns.
"""

from decimal import Decimal

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.features.daily_production_report.builders.raw_sheet import (
    as_date,
    cell,
    find_sheet,
    label_paths,
    legacy_number,
    matches,
    read_grid,
)
from backend.features.daily_production_report.constants import DYEING_SHEET, MAX_HISTORY_ROWS, UNIT_FIELDS
from backend.features.daily_production_report.exceptions import ReportFileError
from backend.features.daily_production_report.models.enums import HistoryFileKind, UnitCode
from backend.features.daily_production_report.models.history_record import HistoryRecord
from backend.shared.utils import parse_decimal

LABEL_COLUMNS = 4
ROW_PATTERNS = {
    "dyeing_kg": ("dyeing production", "actual"),
    "presetting_kg": ("pre setting tenter", "actual"),
    "finishing_kg": ("finishing tenter", "actual"),
    "inbound_sales_kg": ("inbound warehouse", "actual", "tc"),
    "inbound_processing_kg": ("inbound warehouse", "actual", "gc"),
    "redye_pct": ("redye", "act"),
    "workshop_time_pct": ("act operating by time",),
}
RATIO_ROWS = ("redye_pct", "workshop_time_pct")  # 0.0833 in the file = 8.3 %
FILE_KIND = HistoryFileKind.DYEING.value
HUNDRED = Decimal(100)
ROWS_MESSAGE = "File phải là Excel (.xlsx, .xls), tối đa 10 MB và 400 dòng mỗi sheet."


class LegacyDyeingBuilder(BaseBuilder[list[HistoryRecord]]):
    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> list[HistoryRecord]:
        sheet = find_sheet(self.file, DYEING_SHEET)
        if sheet is None:
            raise ReportFileError(f"File không đúng mẫu {FILE_KIND}: không tìm thấy sheet {DYEING_SHEET}.")  # BR-73
        grid = read_grid(self.file, sheet)
        if len(grid) > MAX_HISTORY_ROWS:
            raise ReportFileError(ROWS_MESSAGE)  # BR-70
        paths = label_paths(grid, LABEL_COLUMNS)
        rows = {
            key: next((grid[i] for i, path in enumerate(paths) if matches(path, pattern)), None)
            for key, pattern in ROW_PATTERNS.items()
        }
        dyeing_row = rows["dyeing_kg"]
        if dyeing_row is None or not grid:
            raise ReportFileError(f"File không đúng mẫu {FILE_KIND}: không tìm thấy dòng Dyeing production.")
        labels = {field.field: field.label for field in UNIT_FIELDS[UnitCode.DYE_HCM]}
        records = []
        for column, raw in enumerate(grid[0]):
            day = as_date(raw) if column >= LABEL_COLUMNS else None
            if day is None or parse_decimal(cell(dyeing_row, column)) is None:
                continue  # 5.4: a day without "Dyeing production > Actual" is skipped
            values: dict[str, Decimal | None] = {}
            for key, row in rows.items():
                raw_value = parse_decimal(cell(row, column)) if row else None
                if key in RATIO_ROWS and raw_value is not None:
                    raw_value = raw_value * HUNDRED
                values[key] = legacy_number(raw_value)
            errors = tuple(f"Thiếu ô {labels[key]}" for key, value in values.items() if value is None)
            records.append(
                HistoryRecord(
                    unit_code=UnitCode.DYE_HCM, report_date=day, values=values, errors=errors, strict_integers=False
                )
            )
        return records
