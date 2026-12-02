"""UC-22: legacy file of Dệt kim HCM ``KNITTING - MONTHLY REPORT PRODUCTION- <MONTH> <YEAR>.xls`` (5.3).

One sheet per month (JANUARY..DECEMBER); the row with ``Item`` holds the day columns (``Nov.01``...); the labels
of the first 4 columns are merged cells, filled down hierarchically.
"""

import re
from datetime import date
from decimal import Decimal

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.features.daily_production_report.builders.raw_sheet import (
    Grid,
    cell,
    label_paths,
    legacy_number,
    matches,
    read_grid,
    sheet_names,
    text,
)
from backend.features.daily_production_report.constants import KNITTING_MONTHS, MAX_HISTORY_ROWS, UNIT_FIELDS
from backend.features.daily_production_report.exceptions import ReportFileError
from backend.features.daily_production_report.models.enums import HistoryFileKind, UnitCode
from backend.features.daily_production_report.models.history_record import HistoryRecord
from backend.shared.utils import normalize_key

LABEL_COLUMNS = 4
DAY_PATTERN = re.compile(r"\.\s*(\d{1,2})\s*$")
ROW_PATTERNS = {
    "inside_sale_kg": ("inside", "actual", "sale"),
    "inside_processing_kg": ("inside", "actual", "processing"),
    "outside_sale": ("outside", "actual", "sale"),
    "outside_processing": ("outside", "actual", "processing"),
    "single_running": ("m c active", "single set"),
    "double_running": ("m c active", "double set"),
    "yoko_running": ("m c active", "yoko set"),
}
OUTPUT_ROWS = ("inside_sale_kg", "inside_processing_kg", "outside_sale", "outside_processing")
FILE_KIND = HistoryFileKind.KNITTING.value
ROWS_MESSAGE = "File phải là Excel (.xlsx, .xls), tối đa 10 MB và 400 dòng mỗi sheet."


class LegacyKnittingBuilder(BaseBuilder[list[HistoryRecord]]):
    def __init__(self, file: UploadedFileDTO, year: int) -> None:
        self.file = file
        self.year = year

    def build(self) -> list[HistoryRecord]:
        months = {normalize_key(name): index + 1 for index, name in enumerate(KNITTING_MONTHS)}
        sheets = [
            (name, months[normalize_key(name)]) for name in sheet_names(self.file) if normalize_key(name) in months
        ]
        if not sheets:
            raise ReportFileError(f"File không đúng mẫu {FILE_KIND}: không tìm thấy sheet tên tháng.")  # BR-73
        records: list[HistoryRecord] = []
        for name, month in sheets:
            records += self._sheet(read_grid(self.file, name), name, month)
        return records

    def _sheet(self, grid: Grid, name: str, month: int) -> list[HistoryRecord]:
        header = next((i for i, row in enumerate(grid) if normalize_key(cell(row, 0)) == "item"), None)
        if header is None:
            raise ReportFileError(f"File không đúng mẫu {FILE_KIND}: không tìm thấy dòng Item (sheet {name}).")
        body = grid[header + 1 :]
        if len(body) > MAX_HISTORY_ROWS:
            raise ReportFileError(ROWS_MESSAGE)  # BR-70
        paths = label_paths(body, LABEL_COLUMNS)
        rows = {
            key: next((body[i] for i, path in enumerate(paths) if matches(path, pattern)), None)
            for key, pattern in ROW_PATTERNS.items()
        }
        records = []
        for column, raw in enumerate(grid[header]):
            day = self._day(raw, month) if column >= LABEL_COLUMNS else None
            if day is None:
                continue
            values = {key: legacy_number(cell(row, column)) if row else None for key, row in rows.items()}
            if all(values[key] is None for key in OUTPUT_ROWS):
                continue  # 5.3: a day column without output is skipped
            records.append(self._record(day, values))
        return records

    def _day(self, raw: object, month: int) -> date | None:
        found = DAY_PATTERN.search(text(raw))
        if not found:
            return None
        try:
            return date(self.year, month, int(found.group(1)))
        except ValueError:
            return None  # e.g. Feb.30

    @staticmethod
    def _record(day: date, values: dict[str, Decimal | None]) -> HistoryRecord:
        outside = None
        if values["outside_sale"] is not None or values["outside_processing"] is not None:
            outside = (values["outside_sale"] or Decimal(0)) + (values["outside_processing"] or Decimal(0))
        cells = {
            "inside_sale_kg": values["inside_sale_kg"],
            "inside_processing_kg": values["inside_processing_kg"],
            "outside_kg": outside,
            "single_running": values["single_running"],
            "double_running": values["double_running"],
            "yoko_running": values["yoko_running"],
        }
        labels = {field.field: field.label for field in UNIT_FIELDS[UnitCode.KNIT_HCM]}
        errors = tuple(f"Thiếu ô {labels[key]}" for key, value in cells.items() if value is None)
        return HistoryRecord(
            unit_code=UnitCode.KNIT_HCM, report_date=day, values=cells, errors=errors, strict_integers=False
        )
