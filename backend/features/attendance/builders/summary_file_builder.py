"""BẢNG CHẤM CÔNG (one row per employee, one column per day, units as indented title rows) -> ParsedFile."""

import re
from datetime import date, timedelta
from typing import Any

from backend.core.base import BaseBuilder
from backend.features.attendance.builders.punch_file_builder import employee_code
from backend.features.attendance.constants import HEADER_SCAN_ROWS, HR_COLUMNS
from backend.features.attendance.exceptions import AttendanceFileError
from backend.features.attendance.models.enums import FileKind
from backend.features.attendance.models.parsed_file import ParsedEmployee, ParsedFile
from backend.features.attendance.models.timesheet import DayRecord, HrTotals
from backend.shared.utils import normalize_key

Row = dict[str, Any]
RANGE = re.compile(r"tu ngay (\d+) thang (\d+) nam (\d{4}) den ngay (\d+) thang (\d+) nam (\d{4})")
FULL_DAY = re.compile(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*")
DAY_TITLE = re.compile(r"(\d{1,2})/(\d{1,2})")
NUMBER, CODE, NAME = "0", "1", "2"  # columns: STT (or the name of a unit), employee code, employee name


def find_summary_range(rows: list[Row]) -> tuple[date, date] | None:
    """The days the file says it covers ("Từ ngày ... Đến ngày ..."), None when it is not a summary file."""
    for row in rows[:HEADER_SCAN_ROWS]:
        for value in row.values():
            if match := RANGE.search(normalize_key(value)):
                d1, m1, y1, d2, m2, y2 = map(int, match.groups())
                return date(y1, m1, d1), date(y2, m2, d2)
    # programs that save the file again may drop that styled title; the first row repeats both dates in plain cells
    if any(normalize_key(v) == "ma nv" for row in rows[:HEADER_SCAN_ROWS] for v in row.values()):
        for row in rows[:HEADER_SCAN_ROWS]:
            days = [date(int(m[3]), int(m[2]), int(m[1])) for v in row.values() if (m := FULL_DAY.fullmatch(str(v)))]
            if len(days) == 2:
                return days[0], days[1]
    return None


class SummaryFileBuilder(BaseBuilder[ParsedFile]):
    def __init__(self, filename: str, rows: list[Row], first_day: date, last_day: date) -> None:
        self.filename, self.rows, self.first_day, self.last_day = filename, rows, first_day, last_day

    def build(self) -> ParsedFile:
        day_columns = self._day_columns()
        hr_columns = self._hr_columns()
        closing = next((key for key, field in hr_columns.items() if field == "standard_days"), None)
        units: list[tuple[int, str]] = []  # (indent, name) from the biggest unit down to the current one
        found: dict[str, dict[str, Any]] = {}
        for row in self.rows:
            title = str(row.get(NUMBER) or "")
            if title.strip().removesuffix(".0").isdigit() and row.get(CODE):
                self._add(found, row, [name for _, name in units], day_columns, hr_columns)
            elif title.strip() and not row.get(CODE):
                indent = len(title) - len(title.lstrip())
                units = [unit for unit in units if unit[0] < indent]
                if closing is None or not self._number(row.get(closing)):  # with totals: the end of the unit
                    units.append((indent, " ".join(title.split())))
        if not found:
            raise AttendanceFileError(f"File {self.filename} không có nhân viên nào.")
        # the totals are formulas: a program that saved the file without calculating them leaves zeros everywhere
        calculated = any(item["hr"]["paid_days"] for item in found.values())
        return ParsedFile(
            filename=self.filename, kind=FileKind.SUMMARY, first_day=min(day_columns.values()),
            last_day=max(day_columns.values()),
            employees=[
                ParsedEmployee(
                    code=code, name=item["name"], team=item["team"], hr=HrTotals(**item["hr"]) if calculated else None,
                    days={day: DayRecord(code=";".join(parts)) for day, parts in item["days"].items()},
                )
                for code, item in found.items()
            ],
        )  # fmt: skip

    def _add(
        self, found: dict[str, dict[str, Any]], row: Row, team: list[str], day_columns: dict[str, date],
        hr_columns: dict[str, str],
    ) -> None:  # fmt: skip
        """An employee with overtime has a second row: both rows describe the same days."""
        item = found.setdefault(
            employee_code(row[CODE]),
            {
                "name": " ".join(str(row.get(NAME) or "").split()), "team": team,
                "days": {day: [] for day in day_columns.values()}, "hr": dict.fromkeys(HR_COLUMNS.values(), 0.0),
            },
        )  # fmt: skip
        for key, day in day_columns.items():
            cell = str(row.get(key) or "").strip().strip(";")
            if cell:
                item["days"][day].append(cell)
        for key, field in hr_columns.items():
            item["hr"][field] = round(item["hr"][field] + self._number(row.get(key)), 4)

    def _day_columns(self) -> dict[str, date]:
        """Columns titled "16/11". Titles without a day ("Code23") repeat older days: ignored."""
        by_title = {}
        for offset in range((self.last_day - self.first_day).days + 1):
            day = self.first_day + timedelta(days=offset)
            by_title[(day.day, day.month)] = day
        for row in self.rows[:HEADER_SCAN_ROWS]:
            columns: dict[str, date] = {}
            for key, value in row.items():
                match = DAY_TITLE.fullmatch(str(value or "").strip())
                day = by_title.get((int(match[1]), int(match[2]))) if match else None
                if day is not None and day not in columns.values():
                    columns[key] = day
            if len(columns) == len(by_title):
                return columns
        raise AttendanceFileError(
            f"File {self.filename} ghi từ {self.first_day:%d/%m/%Y} đến {self.last_day:%d/%m/%Y} nhưng không đủ cột ngày."
        )

    def _hr_columns(self) -> dict[str, str]:
        """The LAST header row naming the totals (the first one merges two of them under one title)."""
        best: dict[str, str] = {}
        for row in self.rows[:HEADER_SCAN_ROWS]:
            columns: dict[str, str] = {}
            for key, value in row.items():
                field = HR_COLUMNS.get(normalize_key(value))
                if field and field not in columns.values():
                    columns[key] = field
            if columns and len(columns) >= len(best):
                best = columns
        return best

    @staticmethod
    def _number(value: Any) -> float:
        try:
            return float(value) if value is not None else 0.0
        except (TypeError, ValueError):
            return 0.0
