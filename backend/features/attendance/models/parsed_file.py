"""A file of HR after reading, and the result of merging it into the stored timesheets."""

from datetime import date

from backend.core.base import BaseValueObject
from backend.features.attendance.models.enums import FileKind
from backend.features.attendance.models.timesheet import DayChange, DayRecord, HrTotals, Timesheet


class ParsedEmployee(BaseValueObject):
    code: str
    name: str
    team: list[str] = []
    days: dict[date, DayRecord] = {}
    hr: HrTotals | None = None


class ParsedFile(BaseValueObject):
    filename: str
    kind: FileKind
    first_day: date
    last_day: date
    employees: list[ParsedEmployee]


class ChangedDay(BaseValueObject):
    employee_code: str
    name: str
    change: DayChange


class MergeResult(BaseValueObject):
    """``older_days``: the file is older than what is stored for them, so the stored figures stay."""

    new_days: int
    changed_days: int
    same_days: int
    older_days: int
    changed: list[ChangedDay]
    timesheets: dict[tuple[str, str], Timesheet]  # (employee code, period key) -> new content


class MergeStep(BaseValueObject):
    """One file of an upload with its result."""

    parsed: ParsedFile
    data_date: date
    result: MergeResult
    clashes: int = 0  # days on which another file of the same upload, closed the same day, says something else
