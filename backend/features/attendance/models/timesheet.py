"""One employee in one pay period: every day with its punches and the hours HR credited."""

from datetime import date

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.attendance.models.enums import FileKind


class DayRecord(BaseValueObject):
    """One day as the files say it. ``*_at`` = version of the upload it comes from (``version_key``), "" = no file."""

    shift: str = ""
    start: str = ""  # planned, "08:00"
    end: str = ""
    punch_in: str = ""  # "07:53:49"
    punch_out: str = ""
    punch_hours: str = ""  # hours the machine file counted, overtime included
    punch_at: str = ""
    code: str = ""  # cell of the summary file: "4,X_HC;5,F"
    code_at: str = ""


FIELDS = tuple(DayRecord.model_fields)


class DayChange(BaseValueObject):
    """A later upload replaced what an earlier one said about a day."""

    day: date
    source: FileKind
    before: str
    before_at: str
    after: str
    after_at: str


class HrTotals(BaseValueObject):
    """The totals HR printed for this employee (their own formula, never recomputed here)."""

    standard_days: float = 0
    paid_days: float = 0
    leave_days: float = 0
    insurance_days: float = 0
    holiday_days: float = 0


class Timesheet(BaseEntity):
    employee_code: str
    period_key: str
    name: str = ""
    team: list[str] = Field(default_factory=list)  # from the biggest unit to the team
    team_at: str = ""
    # ISO day -> the values of FIELDS. Plain tuples: a year holds ~180 000 days and the table lives in RAM
    days: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    changes: list[DayChange] = Field(default_factory=list)
    hr: HrTotals | None = None
    hr_first: date | None = None  # the days the totals of HR cover
    hr_last: date | None = None
    hr_at: str = ""

    def record(self, day: date) -> DayRecord | None:
        values = self.days.get(day.isoformat())
        return None if values is None else DayRecord.model_construct(**dict(zip(FIELDS, values, strict=True)))


def pack(record: DayRecord) -> tuple[str, ...]:
    return tuple(getattr(record, name) for name in FIELDS)


def version_key(data_date: date, uploaded_at: str) -> str:
    """Uploads are ordered by the date HR closed the figures, then by the moment of the upload."""
    return f"{data_date.isoformat()}|{uploaded_at}"
