"""IN_OUT file (one row per employee and day, from the fingerprint machines) -> ParsedFile."""

from datetime import date, datetime, time
from typing import Any

from backend.core.base import BaseBuilder
from backend.features.attendance.constants import HEADER_SCAN_ROWS, PUNCH_COLUMNS, PUNCH_HEADER, PUNCH_REQUIRED
from backend.features.attendance.exceptions import AttendanceFileError
from backend.features.attendance.models.enums import FileKind
from backend.features.attendance.models.parsed_file import ParsedEmployee, ParsedFile
from backend.features.attendance.models.timesheet import DayRecord
from backend.shared.utils import normalize_key

Row = dict[str, Any]


def find_punch_header(rows: list[Row]) -> int | None:
    """Position of the header row, None when the file is not an IN_OUT file."""
    for index, row in enumerate(rows[:HEADER_SCAN_ROWS]):
        names = {normalize_key(v) for v in row.values()}
        if PUNCH_HEADER in names and "gio bam vao" in names:
            return index
    return None


def employee_code(value: Any) -> str:
    """Codes keep their leading zeros even when Excel turned them into numbers."""
    text = str(int(value)) if isinstance(value, float) and value.is_integer() else str(value or "").strip()
    return text.zfill(5) if text.isdigit() else text.upper()


class PunchFileBuilder(BaseBuilder[ParsedFile]):
    def __init__(self, filename: str, rows: list[Row], header: int) -> None:
        self.filename, self.rows, self.header = filename, rows, header

    def build(self) -> ParsedFile:
        columns = {
            field: key for key, title in self.rows[self.header].items()
            if (field := PUNCH_COLUMNS.get(normalize_key(title)))
        }  # fmt: skip
        missing = [title for title, field in PUNCH_REQUIRED.items() if field not in columns]
        if missing:
            raise AttendanceFileError(f"File {self.filename} thiếu cột: {', '.join(missing)}.")
        found: dict[str, tuple[str, str, dict[date, DayRecord]]] = {}
        for row in self.rows[self.header + 1 :]:
            values = {field: row.get(key) for field, key in columns.items()}
            day = self._day(values.get("day"))
            if not values.get("code") or not str(values.get("day") or "").strip():
                continue
            if day is None:  # never skipped in silence: the employee would see missing days
                raise AttendanceFileError(f"File {self.filename} có ngày không đọc được: {values['day']}.")
            code = employee_code(values["code"])
            _, _, days = found.setdefault(code, (self._text(values.get("name")), self._text(values.get("dept")), {}))
            days[day] = DayRecord(
                shift=self._text(values.get("shift")), start=self._time(values.get("start"))[:5],
                end=self._time(values.get("end"))[:5], punch_in=self._time(values.get("punch_in")),
                punch_out=self._time(values.get("punch_out")), punch_hours=self._hours(values.get("hours")),
            )  # fmt: skip
        if not found:
            raise AttendanceFileError(f"File {self.filename} không có dòng chấm vân tay nào.")
        every_day = [day for _, _, days in found.values() for day in days]
        return ParsedFile(
            filename=self.filename, kind=FileKind.PUNCHES, first_day=min(every_day), last_day=max(every_day),
            employees=[
                ParsedEmployee(code=code, name=name, team=[dept] if dept else [], days=days)
                for code, (name, dept, days) in found.items()
            ],
        )  # fmt: skip

    @staticmethod
    def _text(value: Any) -> str:
        return " ".join(str(value).split()) if value is not None else ""

    @staticmethod
    def _day(value: Any) -> date | None:
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        for pattern in ("%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y"):
            try:
                return datetime.strptime((str(value or "").split() or [""])[0], pattern).date()
            except ValueError:
                continue
        return None

    @staticmethod
    def _time(value: Any) -> str:
        """``"07:53:49"``; Excel may hold a text, a time, a date with a time, or a fraction of a day."""
        if isinstance(value, (datetime, time)):
            return f"{value:%H:%M:%S}"
        if isinstance(value, float) and 0 <= value < 1:
            seconds = round(value * 86400)
            return f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}"
        text = str(value or "").strip()
        parts = text.split(":")
        if len(parts) < 2 or not all(p.isdigit() for p in parts):
            return ""
        return ":".join(p.zfill(2) for p in parts)

    @staticmethod
    def _hours(value: Any) -> str:
        try:
            return f"{float(value):.4f}".rstrip("0").rstrip(".") if value is not None else ""
        except (TypeError, ValueError):
            return ""
