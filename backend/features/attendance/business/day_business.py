"""BR-03 .. BR-07: what a day is worth and what is missing on it."""

import re
from datetime import date

from backend.core.base import BaseBusiness
from backend.features.attendance.constants import (
    DEFAULT_HOURS,
    ENTRY_CODES,
    HOURS_BY_CODE,
    HOURS_BY_SHIFT,
    LATE_LIMIT_MINUTES,
    LEAVE_HOURS,
    ONE_PUNCH_MINUTES,
    SMALL_SHORTFALL_MINUTES,
)
from backend.features.attendance.models.day_result import CodeEntry, DayResult
from backend.features.attendance.models.enums import DayStatus, EntryKind, FileKind
from backend.features.attendance.models.timesheet import DayChange, DayRecord

DAY = 24 * 60
SATURDAY = 5
_ENTRY = re.compile(r"\s*([\d.]+)\s*,\s*(\S+)\s*")


def minutes(text: str) -> int | None:
    """``"07:53:49"`` -> 473."""
    parts = text.split(":")
    return int(parts[0]) * 60 + int(parts[1]) if len(parts) >= 2 else None


class DayBusiness(BaseBusiness[DayRecord]):
    def entries_of(self, code: str) -> list[CodeEntry]:
        """``"4,X_HC;5,F"`` -> 4 hours of work + 5 hours of leave. An unknown code keeps its own name."""
        found = []
        for part in code.split(";"):
            if match := _ENTRY.fullmatch(part):
                kind, label = ENTRY_CODES.get(match[2], (EntryKind.OTHER, f"Mã {match[2]}"))
                found.append(CodeEntry(hours=float(match[1]), code=match[2], kind=kind, label=label))
        return found

    def change_entries(self, change: DayChange) -> tuple[list[CodeEntry], list[CodeEntry]]:
        """Before / after of a change of the summary file (punches have no codes)."""
        if change.source is FileKind.PUNCHES:
            return [], []
        return self.entries_of(change.before), self.entries_of(change.after)

    def has_activity(self, record: DayRecord) -> bool:
        """The employee was really there (or on leave): a public holiday alone says nothing."""
        return bool(record.punch_in or record.punch_out) or any(
            e.kind is not EntryKind.HOLIDAY for e in self.entries_of(record.code)
        )

    def evaluate(
        self, day: date, record: DayRecord | None, *, inactive: bool = False, rotating: bool = False,
        changes: list[DayChange] | None = None,
    ) -> DayResult:  # fmt: skip
        """``rotating``: the employee works 12-hour shifts whose days off move through the week, so a blank day is a
        day off; a day with punches or hours is checked like any other (BR-06)."""
        if record is None:
            return DayResult(day=day, status=DayStatus.NO_DATA, record=DayRecord())
        times = self._times(record)
        if inactive:
            return DayResult(day=day, status=DayStatus.INACTIVE, record=record, changes=changes or [], **times)
        entries = self.entries_of(record.code)
        full = self._full_hours(record, entries)
        provisional = not record.code_at
        if provisional and record.punch_hours:  # HR has not checked the day: count what the machines counted
            hours = float(record.punch_hours)
            entries = self._from_machine(hours, full) if hours else []

        def total(kind: EntryKind) -> float:
            return sum(e.hours for e in entries if e.kind is kind)

        work, leave, overtime = total(EntryKind.WORK), total(EntryKind.LEAVE), total(EntryKind.OVERTIME)
        insurance, unpaid = total(EntryKind.INSURANCE), total(EntryKind.UNPAID)
        away = leave + insurance + unpaid + total(EntryKind.OTHER)  # every reason not to be at work
        explained = work + away
        holiday = total(EntryKind.HOLIDAY) > 0
        punched = times["seen_in"] is not None or times["seen_out"] is not None
        off = day.weekday() >= SATURDAY or (rotating and not work and (not punched or overtime > 0))
        required = 0.0 if off or holiday else full if work or not explained else min(full, LEAVE_HOURS)
        shortfall = max(0, round((required - explained) * 60))
        paired = times["seen_in"] is not None and times["seen_out"] is not None

        if off or holiday:
            status = self._status_off(holiday, work, away, overtime, rotating=rotating)
        elif not explained and not paired:
            status = DayStatus.MISSING_PUNCH if punched else DayStatus.ABSENT
        elif shortfall >= 1 and punched and not paired and work < required / 2:
            status = DayStatus.MISSING_PUNCH
        elif shortfall >= SMALL_SHORTFALL_MINUTES:
            status = DayStatus.SHORT
        elif shortfall >= 1:
            status = DayStatus.SLIGHT
        elif away:
            status = DayStatus.LEAVE
        else:
            # no machine file for the day: nothing can be said about the punches
            status = DayStatus.FULL if paired or not record.punch_at else DayStatus.ADDED

        # working days earned: a full day is 1 whatever the length of the shift; mixed days never count more than 1
        credit = 1.0 if holiday else min(1.0, (work + leave) / (required or LEAVE_HOURS))
        expected = credit if off and not holiday else 1.0
        regular = work > 0 and not away and not off and not rotating and paired and times["plan"] is not None
        late, early, arrival = self._late_early(times) if regular else (0, 0, None)
        return DayResult(
            day=day, status=status, record=record, entries=entries, provisional=provisional, expected=expected,
            credit=credit, required_hours=required, work_hours=work, leave_hours=leave, insurance_hours=insurance,
            unpaid_hours=unpaid, overtime_hours=overtime, shortfall_minutes=shortfall, late_minutes=late,
            early_minutes=early, arrival=arrival, changes=changes or [], **times,
        )  # fmt: skip

    @staticmethod
    def _status_off(holiday: bool, work: float, away: float, overtime: float, *, rotating: bool) -> DayStatus:
        if holiday:
            return DayStatus.HOLIDAY
        if work or overtime:
            return DayStatus.FULL if rotating and work else DayStatus.EXTRA
        return DayStatus.LEAVE if away else DayStatus.OFF

    @staticmethod
    def _full_hours(record: DayRecord, entries: list[CodeEntry]) -> float:
        """Length of a full day: from the code HR used, else from the shift."""
        for entry in entries:
            if entry.kind is EntryKind.WORK and entry.code.startswith("X"):
                return HOURS_BY_CODE.get(entry.code, DEFAULT_HOURS)
        return HOURS_BY_SHIFT.get(record.shift, DEFAULT_HOURS)

    @staticmethod
    def _from_machine(hours: float, full: float) -> list[CodeEntry]:
        found = [CodeEntry(hours=min(hours, full), code="X", kind=EntryKind.WORK, label="Đi làm")]
        if hours > full:
            found.append(CodeEntry(hours=hours - full, code="OT", kind=EntryKind.OVERTIME, label="Tăng ca"))
        return found

    @staticmethod
    def _times(record: DayRecord) -> dict[str, object]:
        """Punches and planned hours on one axis: a night shift ends after 1440. A lone punch goes to the end of the
        shift it is closer to."""
        start, end = minutes(record.start), minutes(record.end)
        plan = None
        if start is not None and end is not None:
            plan = (start, end if end > start else end + DAY)
        first, last = minutes(record.punch_in), minutes(record.punch_out)
        if first is not None and last is not None:
            if last < first:
                last += DAY
            if last - first < ONE_PUNCH_MINUTES:
                last = None
        if (first is None) != (last is None) and plan is not None:
            alone = first if first is not None else last
            options = [
                (abs(alone + shift - edge), alone + shift, edge == plan[1]) for shift in (0, DAY) for edge in plan
            ]
            _, alone, is_end = min(options)
            first, last = (None, alone) if is_end else (alone, None)
        return {"plan": plan, "seen_in": first, "seen_out": last}

    @staticmethod
    def _late_early(times: dict[str, object]) -> tuple[int, int, int | None]:
        """Minutes late, minutes left early, minutes before (+) or after (-) the start; None for a half day."""
        start, end = times["plan"]  # type: ignore[misc]
        late, early = max(0, times["seen_in"] - start), max(0, end - times["seen_out"])  # type: ignore[operator]
        arrival = start - times["seen_in"] if late <= LATE_LIMIT_MINUTES else None  # type: ignore[operator]
        return (late if late <= LATE_LIMIT_MINUTES else 0), (early if early <= LATE_LIMIT_MINUTES else 0), arrival
