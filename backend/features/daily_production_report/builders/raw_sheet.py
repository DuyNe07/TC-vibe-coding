"""Helpers to read sheets with a free layout (legacy files 5.3 - 5.5) through the shared ExcelReader."""

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from backend.core.base import UploadedFileDTO
from backend.features.daily_production_report.constants import READ_ROW_CAP
from backend.shared.file_io import ExcelReader
from backend.shared.utils import normalize_key, parse_decimal

Grid = list[list[Any]]


def sheet_names(file: UploadedFileDTO) -> list[str]:
    return [str(name) for name in ExcelReader().sheet_names(file)]


def find_sheet(file: UploadedFileDTO, wanted: str) -> str | None:
    """Sheet whose name matches ``wanted`` (case / accent insensitive)."""
    key = normalize_key(wanted)
    return next((name for name in sheet_names(file) if normalize_key(name) == key), None)


def read_grid(file: UploadedFileDTO, sheet: str, max_rows: int = READ_ROW_CAP) -> Grid:
    """Every non-empty row of a sheet as a list of cells (no header row); empty cells are None."""
    rows = ExcelReader(sheet_name=sheet, header_row=None, max_rows=max_rows).read(file)  # type: ignore[arg-type]
    grid: Grid = []
    for row in rows:
        cells = sorted(((int(key), value) for key, value in row.items()), key=lambda item: item[0])
        width = cells[-1][0] + 1 if cells else 0
        line: list[Any] = [None] * width
        for index, value in cells:
            line[index] = value
        grid.append(line)
    return grid


def cell(row: list[Any], index: int) -> Any:
    return row[index] if 0 <= index < len(row) else None


def text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def as_date(value: Any) -> date | None:
    """Excel date cell or a ``dd/mm/yyyy`` text."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = text(value)
    for pattern in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, pattern).date()
        except ValueError:
            continue
    return None


def legacy_number(value: Any, decimals: int = 1) -> Decimal | None:
    """A number of a legacy file, rounded to at most 1 decimal (AC-34, AC-36); text / empty -> None."""
    number = parse_decimal(value) if not isinstance(value, str) or text(value) else None
    if number is None:
        return None
    rounded = number.quantize(Decimal(1).scaleb(-max(decimals, 1)), rounding=ROUND_HALF_UP)
    return rounded.to_integral_value() if rounded == rounded.to_integral_value() else rounded.normalize()


def label_paths(grid: Grid, label_columns: int) -> list[tuple[list[str], str]]:
    """Merged label cells filled down hierarchically: a label in column k keeps columns < k of the row above and
    clears the deeper ones. Returns (normalized labels per level, deepest label of the row itself) per row."""
    current = [""] * label_columns
    paths: list[tuple[list[str], str]] = []
    for row in grid:
        own = [normalize_key(cell(row, i)) for i in range(label_columns)]
        first = next((i for i, value in enumerate(own) if value), None)
        if first is not None:
            current = current[:first] + own[first:]
        leaf = next((value for value in reversed(own) if value), "")
        paths.append((list(current), leaf))
    return paths


def matches(path: tuple[list[str], str], pattern: tuple[str, ...]) -> bool:
    """The levels contain the pattern in order (each level starts with its part); the last part is the row's own
    deepest label."""
    levels, leaf = path
    if leaf != pattern[-1]:
        return False
    position = 0
    for part in pattern[:-1]:
        while position < len(levels) and not levels[position].startswith(part):
            position += 1
        if position == len(levels):
            return False
        position += 1
    return True
