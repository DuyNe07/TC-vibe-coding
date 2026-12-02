"""UC-05: uploaded sewing file (5.1) -> values of the entry form (BR-71, BR-72). Nothing is saved."""

from decimal import Decimal
from typing import Any

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.features.daily_production_report.constants import (
    READ_ROW_CAP,
    SEWING_COLUMNS,
    SEWING_FILE_UNIT_NAMES,
    SEWING_LINE_COLUMN,
    SEWING_SHEET,
    SEWING_UNIT_COLUMN,
    UNIT_BY_CODE,
)
from backend.features.daily_production_report.exceptions import ReportFileError
from backend.features.daily_production_report.models.enums import UnitCode
from backend.shared.file_io import ExcelReader
from backend.shared.utils import normalize_key, parse_decimal

# column -> cell of 4.2a (without the old_ / new_ prefix of XM1 VL)
COLUMN_FIELDS = {
    "MO cả ngày ($)": "mo_full_day_usd",
    "Giờ làm": "working_hours",
    "Mục tiêu MO 8h ($)": "target_mo_8h_usd",
    "Mục tiêu sản lượng (pcs)": "output_target_pcs",
    "Sản lượng (pcs)": "output_pcs",
    "Mục tiêu cắt (pcs)": "cutting_target_pcs",
    "Số cắt (pcs)": "cutting_actual_pcs",
    "% đồng bộ mã hàng": "matching_style_pct",
    "Số công nhân may": "direct_sewers",
}
COMMON_FIELDS = ("target_mo_8h_usd", "cutting_target_pcs", "cutting_actual_pcs")
HEADER_ROW_NUMBER = 1
MATCHING_FIELD = "matching_style_pct"


def unit_aliases(unit_code: UnitCode) -> set[str]:
    unit = UNIT_BY_CODE[unit_code]
    names = (
        SEWING_FILE_UNIT_NAMES[unit_code],
        unit.mail_name,
        unit.name,
        unit_code.value,
        unit.name.removeprefix("May "),
    )
    return {normalize_key(name) for name in names}


class SewingFileBuilder(BaseBuilder[dict[str, Decimal | None]]):
    def __init__(self, unit_code: UnitCode, file: UploadedFileDTO) -> None:
        self.unit_code = unit_code
        self.file = file

    def build(self) -> dict[str, Decimal | None]:
        reader = ExcelReader(sheet_name=SEWING_SHEET, max_rows=READ_ROW_CAP)
        if SEWING_SHEET not in reader.sheet_names(self.file):
            raise ReportFileError(f"File thiếu sheet {SEWING_SHEET}. Hãy tải file mẫu và điền lại.")
        rows = reader.read(self.file)
        headers = {normalize_key(h): h for h in (rows[0].keys() if rows else [])}
        missing = [c for c in SEWING_COLUMNS if normalize_key(c) not in headers]
        if missing:
            raise ReportFileError(f"File thiếu cột: {', '.join(missing)}. Hãy tải file mẫu và điền lại.")  # BR-71
        lines = self._lines(rows, headers)
        if self.unit_code == UnitCode.SEW_XM1VL:
            return self._xm1vl(lines, headers)
        number, row = lines.get("tat ca") or next(iter(lines.values()))
        return {field: self._value(row, headers, column, number) for column, field in COLUMN_FIELDS.items()}

    def _lines(self, rows: list[dict[str, Any]], headers: dict[str, str]) -> dict[str, tuple[int, dict[str, Any]]]:
        """Rows of the file by normalized line group; BR-72: the workshop must be the selected unit."""
        aliases = unit_aliases(self.unit_code)
        lines: dict[str, tuple[int, dict[str, Any]]] = {}
        for index, row in enumerate(rows):
            workshop = row.get(headers[normalize_key(SEWING_UNIT_COLUMN)])
            if workshop is None or not str(workshop).strip():
                continue
            if normalize_key(workshop) not in aliases:
                raise ReportFileError(
                    f"File là của xưởng {str(workshop).strip()}, không phải {UNIT_BY_CODE[self.unit_code].name}."
                )
            line = normalize_key(row.get(headers[normalize_key(SEWING_LINE_COLUMN)]))
            lines[line] = (index + HEADER_ROW_NUMBER + 1, row)
        if not lines:
            raise ReportFileError("File không có dòng số nào. Hãy tải file mẫu và điền lại.")
        return lines

    def _xm1vl(
        self, lines: dict[str, tuple[int, dict[str, Any]]], headers: dict[str, str]
    ) -> dict[str, Decimal | None]:
        old, new = lines.get("chuyen cu"), lines.get("chuyen moi")
        if old is None or new is None:
            raise ReportFileError('File XM1 VL phải có dòng "Chuyền cũ" và "Chuyền mới".')  # BR-72
        values: dict[str, Decimal | None] = {}
        for column, field in COLUMN_FIELDS.items():
            if field in COMMON_FIELDS:
                values[field] = self._value(old[1], headers, column, old[0])
                continue
            values[f"old_{field}"] = self._value(old[1], headers, column, old[0])
            values[f"new_{field}"] = self._value(new[1], headers, column, new[0])
        return values

    @staticmethod
    def _value(row: dict[str, Any], headers: dict[str, str], column: str, number: int) -> Decimal | None:
        raw = row.get(headers[normalize_key(column)])
        if raw is None or (isinstance(raw, str) and not raw.strip()):
            return None
        value = parse_decimal(raw)
        if value is None:
            raise ReportFileError(f"Ô {column} dòng {number} không phải số.")
        if COLUMN_FIELDS[column] == MATCHING_FIELD and 0 < value <= 1:
            value = value * 100  # Excel percent cell: 0.83 = 83%
        return value
