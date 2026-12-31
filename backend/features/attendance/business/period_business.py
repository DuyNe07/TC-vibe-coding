"""Days of one employee in one period, and their totals (BR-05, BR-08)."""

from datetime import date

from backend.core.base import BaseBusiness
from backend.features.attendance.business.day_business import SATURDAY, DayBusiness
from backend.features.attendance.business.pay_period_business import PayPeriodBusiness
from backend.features.attendance.constants import ACTIVE_GAP_DAYS, NIGHT_CODE, ROTATING_SHIFTS, TEAM_SEPARATOR
from backend.features.attendance.models.day_result import DayResult, PeriodSummary, PersonResult
from backend.features.attendance.models.enums import DayStatus, EntryKind
from backend.features.attendance.models.pay_period import PayPeriod
from backend.features.attendance.models.timesheet import DayChange, DayRecord, Timesheet

Span = tuple[date, date]
WORKED = frozenset({DayStatus.FULL, DayStatus.SLIGHT, DayStatus.SHORT, DayStatus.ADDED, DayStatus.EXTRA})
COMPLETE = frozenset({DayStatus.FULL, DayStatus.ADDED, DayStatus.LEAVE})
SKIPPED = frozenset({DayStatus.OFF, DayStatus.HOLIDAY, DayStatus.EXTRA, DayStatus.NO_DATA})


class PeriodBusiness(BaseBusiness[Timesheet]):
    def __init__(self) -> None:
        self.day_rules = DayBusiness()

    def activity_span(self, sheets: list[Timesheet]) -> Span | None:
        """First and last day the employee was really there, over all their timesheets."""
        found = ((date.fromisoformat(day), sheet) for sheet in sheets for day in sheet.days)
        days = sorted(found, key=lambda item: item[0])

        def active(item: tuple[date, Timesheet]) -> bool:
            return self.day_rules.has_activity(item[1].record(item[0]) or DayRecord())

        first = next((day for day, sheet in days if active((day, sheet))), None)  # stops at once for almost everybody
        last = next((day for day, sheet in reversed(days) if active((day, sheet))), None)
        return (first, last) if first and last else None

    def evaluate(self, period: PayPeriod, sheet: Timesheet, sheets: list[Timesheet]) -> list[DayResult]:
        """Every day of the period. ``sheets``: all timesheets of the employee (to know since when they work here)."""
        span = self.activity_span(sheets)
        known = sorted(date.fromisoformat(d) for s in sheets for d in s.days)
        blank_before = [d for d in known if span and d < span[0] and d.weekday() < SATURDAY]
        blank_after = [d for d in known if span and d > span[1] and d.weekday() < SATURDAY]
        changes: dict[date, list[DayChange]] = {}
        for change in sheet.changes:
            changes.setdefault(change.day, []).append(change)
        # their days off have no row in the machine file, so the shift is read from the days they work
        rotating = any(
            record.shift in ROTATING_SHIFTS or f",{NIGHT_CODE}" in record.code
            for day in period.days
            if (record := sheet.record(day))
        )
        # an absent day may have no row in the machine file: the last row tells how far the file reaches
        punched = [day for day in period.days if (record := sheet.record(day)) and record.punch_at]
        results = []
        for day in period.days:
            inactive = (
                span is None
                or (day < span[0] and len(blank_before) >= ACTIVE_GAP_DAYS)
                or (day > span[1] and len(blank_after) >= ACTIVE_GAP_DAYS)
            )
            results.append(
                self.day_rules.evaluate(
                    day,
                    sheet.record(day),
                    inactive=inactive,
                    rotating=rotating,
                    changes=changes.get(day),
                ).model_copy(update={"punches_known": bool(punched) and punched[0] <= day <= punched[-1]})
            )
        return results

    def summarize(self, days: list[DayResult]) -> PeriodSummary:
        def count(*statuses: DayStatus) -> int:
            return sum(d.status in statuses for d in days)

        whole = [
            d for d in days
            if d.status in (DayStatus.FULL, DayStatus.SLIGHT) and d.seen_in is not None and d.seen_out is not None
            and d.record.shift not in ROTATING_SHIFTS and not d.leave_hours
        ]  # fmt: skip
        return PeriodSummary(
            expected_days=round(sum(d.expected for d in days), 2),
            credit_days=round(sum(d.credit for d in days), 2),
            worked_days=sum(d.status in WORKED or d.work_hours > 0 for d in days),
            full_days=count(DayStatus.FULL, DayStatus.ADDED),
            leave_days=round(sum(d.leave_hours for d in days) / 8, 2),
            insurance_days=round(sum(d.insurance_hours for d in days if d.expected) / 8, 2),
            unpaid_days=round(sum(d.unpaid_hours for d in days) / 8, 2),
            holiday_days=sum(any(e.kind is EntryKind.HOLIDAY for e in d.entries) for d in days),
            extra_days=count(DayStatus.EXTRA),
            overtime_hours=round(sum(d.overtime_hours for d in days), 1),
            shortfall_minutes=sum(d.shortfall_minutes for d in days),
            slight_days=count(DayStatus.SLIGHT),
            short_days=count(DayStatus.SHORT),
            missing_punch_days=count(DayStatus.MISSING_PUNCH),
            absent_days=sum(d.status is DayStatus.ABSENT and d.punches_known for d in days),
            blank_days=sum(d.status is DayStatus.ABSENT and not d.punches_known for d in days),
            added_days=count(DayStatus.ADDED),
            inactive_days=sum(d.status is DayStatus.INACTIVE and d.day.weekday() < SATURDAY for d in days),
            changed_days=sum(bool(d.changes) for d in days),
            late_days=sum(d.late_minutes > 0 for d in days),
            average_in=self._mean([d.seen_in for d in whole]),
            average_out=self._mean([d.seen_out for d in whole]),
            streak=self._streak(days),
        )

    @staticmethod
    def _mean(values: list[int | None]) -> int | None:
        known = [v for v in values if v is not None]
        return round(sum(known) / len(known)) if known else None

    @staticmethod
    def _streak(days: list[DayResult]) -> int:
        """Longest run of complete working days; days off do not break it."""
        best = run = 0
        for day in days:
            if day.status in COMPLETE and (day.status is not DayStatus.LEAVE or day.credit >= 1):  # unpaid leave: no
                run += 1
                best = max(best, run)
            elif day.status not in SKIPPED and day.day.weekday() < SATURDAY:
                run = 0
        return best

    def person(self, period: PayPeriod, sheet: Timesheet, sheets: list[Timesheet]) -> PersonResult:
        days = self.evaluate(period, sheet, sheets)
        return PersonResult(
            employee_code=sheet.employee_code, name=sheet.name, team=sheet.team, days=days,
            summary=self.summarize(days), hr=sheet.hr, hr_first=sheet.hr_first, hr_last=sheet.hr_last,
        )  # fmt: skip

    def history(self, sheets: list[Timesheet], periods: PayPeriodBusiness) -> list[tuple[PayPeriod, PersonResult]]:
        """The employee in every period with data, oldest first."""
        found = [(periods.period_by_key(sheet.period_key), sheet) for sheet in sheets]
        return [(period, self.person(period, sheet, sheets)) for period, sheet in found]

    def everybody(self, period: PayPeriod, by_employee: dict[str, list[Timesheet]], team: str) -> list[PersonResult]:
        """Everybody with a timesheet in the period, in ``team`` or a unit below it ("" = the whole company)."""
        return [
            self.person(period, sheet, sheets)
            for sheets in by_employee.values()
            for sheet in sheets
            if sheet.period_key == period.key and self.in_team(sheet.team, team)
        ]

    @staticmethod
    def in_team(path: list[str], team: str) -> bool:
        joined = TEAM_SEPARATOR.join(path)
        return not team or joined == team or joined.startswith(team + TEAM_SEPARATOR)
