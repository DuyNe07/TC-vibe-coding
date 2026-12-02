"""UC-22: legacy file of Sợi ``SP DAYLY REPORT ... TỔNG HỢP.xls`` (5.5), sheet ``bao cao sl ngay``.

One row per day (date in column A); a block ``SỢI 1`` and a block ``SỢI 4`` side by side, each with the machine
columns (``Tổng máy``, ``Tổng số máy đóng``...), the outputs and ``SLNK (kg)``. Each row gives 2 records.
"""

from collections import Counter
from decimal import Decimal
from typing import Any

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.features.daily_production_report.builders.raw_sheet import (
    Grid,
    as_date,
    cell,
    find_sheet,
    legacy_number,
    read_grid,
    text,
)
from backend.features.daily_production_report.constants import MAX_HISTORY_ROWS, SPINNING_SHEET
from backend.features.daily_production_report.exceptions import ReportFileError
from backend.features.daily_production_report.models.enums import HistoryFileKind, UnitCode
from backend.features.daily_production_report.models.history_record import HistoryRecord
from backend.shared.utils import normalize_key, parse_decimal

FILE_KIND = HistoryFileKind.SPINNING.value
BLOCKS = (("soi 1", UnitCode.SPIN_1), ("soi 4", UnitCode.SPIN_4))
SKIP_MARKERS = ("nghi le", "dong may", "of")  # machine cells of a holiday / stopped day
HEADER_SEARCH_ROWS = 10
ROWS_MESSAGE = "File phải là Excel (.xlsx, .xls), tối đa 10 MB và 400 dòng mỗi sheet."


class LegacySpinningBuilder(BaseBuilder[list[HistoryRecord]]):
    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> list[HistoryRecord]:
        sheet = find_sheet(self.file, SPINNING_SHEET)
        if sheet is None:
            raise ReportFileError(f"File không đúng mẫu {FILE_KIND}: không tìm thấy sheet {SPINNING_SHEET}.")  # BR-73
        grid = read_grid(self.file, sheet)
        top, starts = self._block_starts(grid)
        width = max(len(row) for row in grid)
        bounds = [*(start for _, start in starts), width]
        columns = {unit: self._columns(grid, top, bounds[i], bounds[i + 1]) for i, (unit, _) in enumerate(starts)}
        data_rows = [row for row in grid[top + 3 :] if as_date(cell(row, 0)) is not None]
        per_month = Counter((d.year, d.month) for d in (as_date(cell(row, 0)) for row in data_rows) if d)
        if any(count > MAX_HISTORY_ROWS for count in per_month.values()):
            raise ReportFileError(ROWS_MESSAGE)  # BR-70
        records = []
        for row in data_rows:
            for unit, found in columns.items():
                record = self._record(row, unit, found)
                if record is not None:
                    records.append(record)
        return records

    @staticmethod
    def _block_starts(grid: Grid) -> tuple[int, list[tuple[UnitCode, int]]]:
        for index, row in enumerate(grid[:HEADER_SEARCH_ROWS]):
            labels = {normalize_key(value): column for column, value in enumerate(row) if text(value)}
            if all(key in labels for key, _ in BLOCKS):
                return index, [(unit, labels[key]) for key, unit in BLOCKS]
        raise ReportFileError(f"File không đúng mẫu {FILE_KIND}: không tìm thấy 2 khối SỢI 1, SỢI 4.")  # BR-73

    @staticmethod
    def _columns(grid: Grid, top: int, start: int, end: int) -> dict[str, int | list[int]]:
        groups = grid[top + 1] if top + 1 < len(grid) else []
        subs = grid[top + 2] if top + 2 < len(grid) else []
        group_cols = {normalize_key(cell(groups, c)): c for c in range(start, end) if text(cell(groups, c))}
        closed = [c for c in range(start, end) if normalize_key(cell(subs, c)).startswith("tong so may dong")]
        totals = [c for c in range(start, end) if normalize_key(cell(subs, c)) == "tong may"]
        inbound = [c for c in range(start, end) if normalize_key(cell(subs, c)).startswith("slnk")]
        spinning, mvs = group_cols.get("san luong may soi con"), group_cols.get("san luong may mvs")
        if spinning is None or mvs is None or len(closed) < 2 or not inbound:
            raise ReportFileError(f"File không đúng mẫu {FILE_KIND}: không tìm thấy cột sản lượng / máy đóng / SLNK.")
        machine_cols = [*totals, *closed[:2]]
        return {
            "spinning_closed": closed[0],
            "mvs_closed": closed[1],
            "spinning_output_kg": spinning,
            "mvs_output_kg": mvs,
            "inbound_kg": inbound[0],
            "machines": machine_cols,
        }

    @staticmethod
    def _record(row: list[Any], unit: UnitCode, columns: dict[str, int | list[int]]) -> HistoryRecord | None:
        machine_texts = [normalize_key(cell(row, c)) for c in columns["machines"]]  # type: ignore[union-attr]
        if any(value.startswith(marker) for value in machine_texts for marker in SKIP_MARKERS):
            return None
        outputs = [parse_decimal(cell(row, columns[key])) for key in ("spinning_output_kg", "mvs_output_kg")]  # type: ignore[arg-type]
        if all(value is None or value == 0 for value in outputs):
            return None  # 5.5: no output for the block
        values: dict[str, Decimal | None] = {}
        for key in ("spinning_closed", "mvs_closed", "spinning_output_kg", "mvs_output_kg", "inbound_kg"):
            values[key] = legacy_number(cell(row, columns[key])) or Decimal(0)  # type: ignore[arg-type]
        return HistoryRecord(unit_code=unit, report_date=as_date(cell(row, 0)), values=values, strict_integers=False)
