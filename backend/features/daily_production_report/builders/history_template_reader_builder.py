"""UC-22: filled history template (5.2) -> history records (one per row of each unit sheet)."""

from decimal import Decimal
from typing import Any

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.features.daily_production_report.builders.history_template_builder import history_columns
from backend.features.daily_production_report.builders.raw_sheet import as_date, cell, read_grid, sheet_names, text
from backend.features.daily_production_report.constants import (
    HISTORY_DATE_COLUMN,
    HISTORY_NOTE_COLUMN,
    MAX_HISTORY_ROWS,
    UNIT_FIELDS,
    UNITS,
)
from backend.features.daily_production_report.exceptions import ReportFileError
from backend.features.daily_production_report.models.enums import HistoryFileKind, UnitCode
from backend.features.daily_production_report.models.history_record import HistoryRecord
from backend.shared.utils import normalize_key, parse_decimal

FILE_KIND = HistoryFileKind.TEMPLATE.value
ROWS_MESSAGE = "File phải là Excel (.xlsx, .xls), tối đa 10 MB và 400 dòng mỗi sheet."


class HistoryTemplateReaderBuilder(BaseBuilder[list[HistoryRecord]]):
    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> list[HistoryRecord]:
        names = {normalize_key(name): name for name in sheet_names(self.file)}
        found = [
            (unit.code, names[normalize_key(unit.sheet_name)])
            for unit in UNITS
            if normalize_key(unit.sheet_name) in names
        ]
        if not found:
            raise ReportFileError(f"File không đúng mẫu {FILE_KIND}: không tìm thấy sheet của đơn vị nào.")  # BR-73
        records: list[HistoryRecord] = []
        for unit_code, sheet in found:
            records += self._sheet(unit_code, sheet)
        return records

    def _sheet(self, unit_code: UnitCode, sheet: str) -> list[HistoryRecord]:
        grid = read_grid(self.file, sheet)
        if not grid:
            return []
        header = {normalize_key(value): index for index, value in enumerate(grid[0]) if text(value)}
        missing = [column for column in history_columns(unit_code) if normalize_key(column) not in header]
        if missing:
            raise ReportFileError(
                f"File không đúng mẫu {FILE_KIND}: không tìm thấy cột {', '.join(missing)} (sheet {sheet})."
            )  # BR-73
        body = grid[1:]
        if len(body) > MAX_HISTORY_ROWS:
            raise ReportFileError(ROWS_MESSAGE)  # BR-70
        return [self._record(unit_code, row, header) for row in body]

    @staticmethod
    def _record(unit_code: UnitCode, row: list[Any], header: dict[str, int]) -> HistoryRecord:
        values: dict[str, Decimal | None] = {}
        errors: list[str] = []
        raw_date = cell(row, header[normalize_key(HISTORY_DATE_COLUMN)])
        report_date = as_date(raw_date)
        if report_date is None:
            errors.append(f"Ngày không hợp lệ ({text(raw_date) or 'trống'})")
        for field in UNIT_FIELDS[unit_code]:
            raw = cell(row, header[normalize_key(field.label)])
            if not text(raw):
                values[field.field] = None
                if field.required:
                    errors.append(f"Thiếu ô {field.label}")  # BR-75
                continue
            value = parse_decimal(raw)
            if value is None:
                errors.append(f"Ô {field.label} không phải số")
            values[field.field] = value
        note = text(cell(row, header[normalize_key(HISTORY_NOTE_COLUMN)]))
        return HistoryRecord(
            unit_code=unit_code, report_date=report_date, values=values, note=note, errors=tuple(errors)
        )
