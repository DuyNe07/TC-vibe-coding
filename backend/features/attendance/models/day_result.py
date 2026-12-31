"""What the rules make of a day and of a period."""

from datetime import date

from backend.core.base import BaseValueObject
from backend.features.attendance.models.enums import DayStatus, EntryKind
from backend.features.attendance.models.timesheet import DayChange, DayRecord, HrTotals


class CodeEntry(BaseValueObject):
    hours: float
    code: str
    kind: EntryKind
    label: str


class DayResult(BaseValueObject):
    day: date
    status: DayStatus
    record: DayRecord
    entries: list[CodeEntry] = []
    punches_known: bool = False  # a machine file covers the day
    provisional: bool = False  # only the machine file so far, HR has not checked the day
    expected: float = 0  # working days this day counts for
    credit: float = 0  # working days earned
    required_hours: float = 0
    work_hours: float = 0
    leave_hours: float = 0
    insurance_hours: float = 0
    unpaid_hours: float = 0
    overtime_hours: float = 0
    shortfall_minutes: int = 0
    late_minutes: int = 0
    early_minutes: int = 0
    arrival: int | None = None  # minutes before (+) or after (-) the start of the shift, whole working days only
    plan: tuple[int, int] | None = None  # minutes after midnight; the end may pass 1440 (night shift)
    seen_in: int | None = None
    seen_out: int | None = None
    changes: list[DayChange] = []


class PeriodSummary(BaseValueObject):
    expected_days: float = 0
    credit_days: float = 0
    worked_days: int = 0
    full_days: int = 0
    leave_days: float = 0
    insurance_days: float = 0
    unpaid_days: float = 0
    holiday_days: int = 0
    extra_days: int = 0
    overtime_hours: float = 0
    shortfall_minutes: int = 0
    slight_days: int = 0
    short_days: int = 0
    missing_punch_days: int = 0
    absent_days: int = 0  # no punch, no leave
    blank_days: int = 0  # HR left the day blank and no machine file covers it yet
    added_days: int = 0
    inactive_days: int = 0
    changed_days: int = 0
    late_days: int = 0
    average_in: int | None = None  # minutes after midnight, day shifts only
    average_out: int | None = None
    streak: int = 0  # longest run of full working days

    @property
    def action_days(self) -> int:
        """Days the employee has to clear up with HR."""
        return self.short_days + self.missing_punch_days + self.absent_days + self.blank_days


class PersonResult(BaseValueObject):
    employee_code: str
    name: str
    team: list[str]
    days: list[DayResult]
    summary: PeriodSummary
    hr: HrTotals | None = None
    hr_first: date | None = None
    hr_last: date | None = None
