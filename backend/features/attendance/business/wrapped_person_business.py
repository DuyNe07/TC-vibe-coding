"""BR-11: the year of one employee, without looking at anybody else."""

import re
import unicodedata
from collections import Counter
from datetime import date
from statistics import mean, median
from typing import Any

from backend.core.base import BaseBusiness
from backend.features.attendance.business.day_business import DAY, SATURDAY
from backend.features.attendance.business.pay_period_business import PayPeriodBusiness
from backend.features.attendance.business.period_business import WORKED, PeriodBusiness
from backend.features.attendance.constants import (
    LEAVE_CODE,
    WRAPPED_CLOSE_SECONDS,
    WRAPPED_EARLY_LIMIT,
    WRAPPED_FULL_HOURS,
    WRAPPED_LATE_LIMIT,
)
from backend.features.attendance.models.day_result import DayResult
from backend.features.attendance.models.enums import DayStatus, EntryKind
from backend.features.attendance.models.timesheet import Timesheet
from backend.features.attendance.models.wrapped import PersonYear

DAY_LETTERS = {
    DayStatus.FULL: "f", DayStatus.ADDED: "f", DayStatus.EXTRA: "f", DayStatus.SLIGHT: "s", DayStatus.SHORT: "s",
    DayStatus.MISSING_PUNCH: "m", DayStatus.LEAVE: "l", DayStatus.HOLIDAY: "h", DayStatus.OFF: "o",
}  # fmt: skip
NEUTRAL = frozenset({DayStatus.OFF, DayStatus.HOLIDAY, DayStatus.EXTRA})  # neither continue nor break a run


def plain_name(text: str) -> str:
    """``"LÊ THỊ THỬ (nghỉ 12/2026)"`` -> ``"Lê Thị Thử"``."""
    name = unicodedata.normalize("NFC", re.split(r"\(| - ", text)[0]).strip()
    return name.title() if name.isupper() else name


def clock(value: float) -> str:
    whole = round(value) % DAY
    return f"{whole // 60:02d}:{whole % 60:02d}"


def seconds(text: str) -> int:
    parts = [int(p) for p in text.split(":")]
    return parts[0] * 3600 + parts[1] * 60 + (parts[2] if len(parts) > 2 else 0)


class WrappedPersonBusiness(BaseBusiness[PersonYear]):
    def __init__(self) -> None:
        self.periods, self.rules = PayPeriodBusiness(), PeriodBusiness()

    def year_of(self, sheets: list[Timesheet], year: int) -> PersonYear:
        days = sorted(
            (
                d for sheet in sheets
                for d in self.rules.evaluate(self.periods.period_by_key(sheet.period_key), sheet, sheets)
                if d.day.year == year and d.status not in (DayStatus.NO_DATA, DayStatus.INACTIVE)
            ),
            key=lambda d: d.day,
        )  # fmt: skip
        paired = [d for d in days if self._near_the_shift(d)]
        ordinary = [d for d in paired if d.arrival is not None]
        shifts = Counter(d.plan for d in ordinary)
        usual = [d for d in ordinary if d.plan == shifts.most_common(1)[0][0]] or paired
        came, left = [d.seen_in for d in usual], [d.seen_out for d in usual]
        newest = max(sheets, key=lambda s: s.period_key)
        placed = next((s for s in sorted(sheets, key=lambda s: s.period_key, reverse=True) if s.team), newest)
        overtime = sum(d.overtime_hours for d in days)
        return PersonYear(
            code=newest.employee_code, name=plain_name(newest.name), path=tuple(placed.team), days=days, paired=paired, usual=usual,
            typical_in=round(median(came)) if usual else None, typical_out=round(median(left)) if usual else None,
            mean_in=round(mean(came)) if usual else None, mean_out=round(mean(left)) if usual else None,
            before=median(d.plan[0] - d.seen_in for d in usual) if usual else 0,
            after=median(d.seen_out - d.plan[1] for d in usual) if usual else 0,
            full_days=sum(d.status in (DayStatus.FULL, DayStatus.ADDED) for d in days),
            due_days=sum(DAY_LETTERS.get(d.status, "m") in "fsm" and d.status is not DayStatus.EXTRA for d in days),
            worked_days=sum(d.status in WORKED or d.work_hours > 0 for d in days),
            hours=round(sum(d.work_hours for d in days) + overtime, 1), overtime=round(overtime, 1),
            early_minutes=sum(max(0, d.arrival) for d in ordinary), traits=self._traits(usual, ordinary, days),
        )  # fmt: skip

    @staticmethod
    def _near_the_shift(d: DayResult) -> bool:
        if d.seen_in is None or d.seen_out is None or d.plan is None:
            return False
        return d.plan[0] - d.seen_in <= WRAPPED_EARLY_LIMIT and d.seen_out - d.plan[1] <= WRAPPED_LATE_LIMIT

    @staticmethod
    def _traits(usual: list[DayResult], ordinary: list[DayResult], days: list[DayResult]) -> dict[str, int]:
        """Days that showed a habit (names of PERSONAS in wrapped/faces.js). The habits that need the others
        (first in, last out, together with the team) are added by WrappedCompanyBusiness."""
        middle = median(d.seen_in for d in usual) if usual else 0
        end = median(d.seen_out for d in usual) if usual else 0
        return {
            "rua": sum(1 <= d.late_minutes <= 15 for d in usual),
            "bao": sum(0 <= d.plan[0] - d.seen_in <= 2 for d in usual),
            "caheo": sum(abs(d.seen_in - middle) <= 10 and abs(d.seen_out - end) <= 10 for d in usual),
            "tacke": sum(d.plan != usual[0].plan for d in ordinary) if usual else 0,
            "kien": sum(d.status in (DayStatus.FULL, DayStatus.ADDED) for d in days),
            "gau": sum(any(e.code == LEAVE_CODE for e in d.entries) for d in days),
            "soi": sum(d.day.weekday() >= SATURDAY and bool(d.work_hours or d.overtime_hours) for d in days),
            "lacda": sum(d.overtime_hours >= 2 for d in days),
            "ga": sum(d.plan[0] - d.seen_in >= 15 for d in usual),
            "cu": sum(d.seen_out - d.plan[1] >= 30 for d in usual),
            "dongho": sum(abs(d.seen_in - middle) < 5 for d in usual),
            "tho": sum(3 <= d.plan[0] - d.seen_in <= 7 for d in usual),
            "ong": sum(d.overtime_hours > 0 for d in days),
            "meo": sum(d.status is DayStatus.FULL and 0 <= d.seen_out - d.plan[1] <= 10 for d in usual),
        }

    # ---------------------------------------------------------------- the pages about this person alone

    def letters(self, person: PersonYear, year: int) -> str:
        kinds = {d.day: DAY_LETTERS.get(d.status, "m" if d.punches_known else "x") for d in person.days}
        first = date(year, 1, 1).toordinal()
        length = date(year + 1, 1, 1).toordinal() - first
        return "".join(kinds.get(date.fromordinal(first + n), "x") for n in range(length))

    @staticmethod
    def streak(days: list[DayResult]) -> dict[str, Any] | None:
        """Working days in a row with at least 8 hours of work; days off do not break it, any other day does."""
        best: list[date] = []
        run: list[date] = []
        previous: date | None = None
        for d in days:
            if previous and any(date.fromordinal(n).weekday() < SATURDAY for n in range(previous.toordinal() + 1, d.day.toordinal())):  # fmt: skip
                run = []  # a hole in the data
            previous = d.day
            if d.status in NEUTRAL or (d.day.weekday() >= SATURDAY and d.work_hours < WRAPPED_FULL_HOURS):
                continue
            run = [*run, d.day] if d.work_hours >= WRAPPED_FULL_HOURS else []
            best = max(best, run, key=len)
        return {"days": len(best), "from": best[0].isoformat(), "to": best[-1].isoformat()} if best else None

    @staticmethod
    def leave(days: list[DayResult]) -> dict[str, Any] | None:
        """Annual leave only (code F): why somebody was ill or away is nobody's business, not even on their own page."""
        best: list[date] = []
        run: list[date] = []
        for d in days:
            if d.status is DayStatus.LEAVE and not d.work_hours and any(e.code == LEAVE_CODE for e in d.entries):
                run = [*run, d.day]
                best = max(best, run, key=len)
            elif d.status not in NEUTRAL:
                run = []
        return {"days": len(best), "from": best[0].isoformat(), "to": best[-1].isoformat()} if best else None

    @staticmethod
    def close_call(person: PersonYear) -> dict[str, Any] | None:
        found = [
            (seconds(d.record.start) - seconds(d.record.punch_in), d) for d in person.paired if d.arrival is not None
        ]
        in_time = [(left, d) for left, d in found if 1 <= left <= WRAPPED_CLOSE_SECONDS]
        if not in_time:
            return None
        left, d = min(in_time, key=lambda item: (item[0], item[1].day))
        return {"seconds": left, "time": d.record.punch_in, "shift": d.record.start[:5], "date": d.day.isoformat()}

    @staticmethod
    def lucky(person: PersonYear) -> dict[str, Any] | None:
        if not person.usual:
            return None
        minute, times = Counter(d.seen_in for d in person.usual).most_common(1)[0]
        return {"time": clock(minute), "times": times} if times > 1 else None

    @staticmethod
    def months(person: PersonYear) -> list[float] | None:
        """Hours of work of the twelve months; None until three months are known."""
        hours = [0.0] * 12
        for d in person.days:
            hours[d.day.month - 1] += d.work_hours + d.overtime_hours
        return [round(h) for h in hours] if sum(h > 0 for h in hours) >= 3 else None

    @staticmethod
    def weekdays(person: PersonYear) -> list[str] | None:
        came = [[d.seen_in for d in person.usual if d.day.weekday() == n] for n in range(SATURDAY)]
        return [clock(median(times)) for times in came] if all(len(times) > 1 for times in came) else None

    @staticmethod
    def is_holiday(d: DayResult) -> bool:
        return any(e.kind is EntryKind.HOLIDAY for e in d.entries)
