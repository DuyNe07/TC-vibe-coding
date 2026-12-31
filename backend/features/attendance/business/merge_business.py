"""BR-02: a later upload replaces an earlier one, day by day, and what it replaced is kept as a note."""

from datetime import date, datetime, timedelta

from backend.core.base import BaseBusiness
from backend.features.attendance.business.pay_period_business import PayPeriodBusiness
from backend.features.attendance.models.enums import FileKind
from backend.features.attendance.models.parsed_file import (
    ChangedDay,
    MergeResult,
    MergeStep,
    ParsedEmployee,
    ParsedFile,
)
from backend.features.attendance.models.timesheet import DayChange, DayRecord, Timesheet, pack, version_key

Timesheets = dict[tuple[str, str], Timesheet]
PUNCH_FIELDS = ("shift", "start", "end", "punch_in", "punch_out", "punch_hours", "punch_at")


class MergeBusiness(BaseBusiness[ParsedFile]):
    def __init__(self) -> None:
        self.periods = PayPeriodBusiness()

    def period_keys(self, files: list[ParsedFile]) -> set[str]:
        days = {day for parsed in files for employee in parsed.employees for day in employee.days}
        return {self.periods.period_of(day).key for day in days}

    def period_labels(self, parsed: ParsedFile) -> list[str]:
        return [self.periods.period_by_key(key).label for key in sorted(self.period_keys([parsed]))]

    def merge_all(
        self, files: list[ParsedFile], stored: Timesheets, data_date: date | None, uploaded_at: datetime
    ) -> list[MergeStep]:
        """Merge several files in the order HR closed them (default: the last day a file covers)."""
        sheets, steps = dict(stored), []
        started = uploaded_at.isoformat(timespec="microseconds")
        for index, parsed in enumerate(sorted(files, key=lambda f: f.last_day)):
            closed = data_date or parsed.last_day
            moment = uploaded_at + timedelta(microseconds=index)  # same date: the later file in the list wins
            result = self.merge(parsed, sheets, version_key(closed, moment.isoformat(timespec="microseconds")))
            sheets |= result.timesheets
            # two files of this very upload disagree although they close on the same day: only HR knows which is newer
            clashes = sum(
                c.change.before_at.partition("|")[2] >= started and c.change.before_at[:10] == c.change.after_at[:10]
                for c in result.changed
            )
            same_end = any(s.parsed.kind is parsed.kind and s.parsed.last_day == parsed.last_day for s in steps)
            steps.append(MergeStep(parsed=parsed, data_date=closed, result=result, clashes=clashes if same_end else 0))
        return steps

    def merge(self, parsed: ParsedFile, stored: Timesheets, version: str) -> MergeResult:
        """``stored``: the timesheets of the periods of the file. Nothing in it is changed: the result holds copies."""
        counts = {"new": 0, "changed": 0, "same": 0, "older": 0}
        changed: list[ChangedDay] = []
        sheets: Timesheets = {}
        every_day = {day for employee in parsed.employees for day in employee.days}
        keys = {day: self.periods.period_of(day).key for day in every_day}
        for employee in parsed.employees:
            by_period: dict[str, dict[date, DayRecord]] = {}
            for day, record in employee.days.items():
                by_period.setdefault(keys[day], {})[day] = record
            for period_key, records in by_period.items():
                key = (employee.code, period_key)
                sheet = stored.get(key) or Timesheet(employee_code=employee.code, period_key=period_key)
                days, changes = dict(sheet.days), list(sheet.changes)
                for day, record in records.items():
                    current = sheet.record(day) or DayRecord()
                    merged, outcome, change = self._merge_day(day, current, record, parsed.kind, version)
                    days[day.isoformat()] = pack(merged)
                    counts[outcome] += 1
                    if change is not None and not (outcome == "older" and self._known(change, changes)):
                        changes.append(change)
                    if change is not None and outcome == "changed":
                        changed.append(ChangedDay(employee_code=employee.code, name=employee.name, change=change))
                changes.sort(key=lambda c: (c.day, c.after_at))
                sheets[key] = self._header(
                    sheet.model_copy(update={"days": days, "changes": changes}), employee, parsed, version,
                    totals=self._covers(period_key, parsed),
                )  # fmt: skip
        return MergeResult(
            new_days=counts["new"], changed_days=counts["changed"], same_days=counts["same"],
            older_days=counts["older"], changed=changed, timesheets=sheets,
        )  # fmt: skip

    def _merge_day(
        self, day: date, current: DayRecord, incoming: DayRecord, kind: FileKind, version: str
    ) -> tuple[DayRecord, str, DayChange | None]:
        summary = kind is FileKind.SUMMARY
        stored_at = current.code_at if summary else current.punch_at
        before, after = self._texts(current, incoming, summary)
        if stored_at and version < stored_at:  # an older file loaded late: the stored figures stay
            if before == after:
                return current, "same", None
            return current, "older", DayChange(
                day=day, source=kind, before=after, before_at=version, after=before, after_at=stored_at
            )  # fmt: skip
        values = (
            {"code": incoming.code, "code_at": version}
            if summary
            else {name: getattr(incoming, name) for name in PUNCH_FIELDS} | {"punch_at": version}
        )
        merged = current.model_copy(update=values)
        if not stored_at:
            return merged, "new", None
        if before == after:
            return merged, "same", None
        return merged, "changed", DayChange(
            day=day, source=kind, before=before, before_at=stored_at, after=after, after_at=version
        )  # fmt: skip

    def _texts(self, current: DayRecord, incoming: DayRecord, summary: bool) -> tuple[str, str]:
        """Before / after in words. The hours and the shift are named only when the punches alone look the same."""
        if summary:
            return current.code, incoming.code
        before, after = self._punches(current), self._punches(incoming)
        details = [f"{r.punch_hours or 0} giờ, ca {r.shift or '?'} {r.start}-{r.end}" for r in (current, incoming)]
        if before == after and details[0] != details[1]:
            return f"{before or 'không bấm'} ({details[0]})", f"{after or 'không bấm'} ({details[1]})"
        return before, after

    @staticmethod
    def _punches(record: DayRecord) -> str:
        return " – ".join(t or "?" for t in (record.punch_in, record.punch_out)) if (
            record.punch_in or record.punch_out
        ) else ""  # fmt: skip

    @staticmethod
    def _known(change: DayChange, changes: list[DayChange]) -> bool:
        """The same older file loaded again: same words, same closing dates, only the moment of the upload differs."""

        def mark(c: DayChange) -> tuple[object, ...]:
            return c.day, c.source, c.before, c.after, c.before_at[:10], c.after_at[:10]

        return any(mark(change) == mark(c) for c in changes)

    def _covers(self, period_key: str, parsed: ParsedFile) -> bool:
        """The totals of a file reaching over two pay periods belong to neither of them."""
        period = self.periods.period_by_key(period_key)
        return period.first <= parsed.first_day and parsed.last_day <= period.last

    @staticmethod
    def _header(
        sheet: Timesheet, employee: ParsedEmployee, parsed: ParsedFile, version: str, *, totals: bool
    ) -> Timesheet:
        """Name, team and the totals of HR. The team tree is only in the summary file; the machine file has a short
        department code, used until a summary is loaded."""
        values: dict[str, object] = {}
        if employee.name and (not sheet.name or version >= sheet.team_at):
            values["name"] = employee.name
        if employee.team and version >= sheet.team_at and parsed.kind is FileKind.SUMMARY:
            values |= {"team": employee.team, "team_at": version}
        elif employee.team and not sheet.team:
            values["team"] = employee.team
        wider = (
            sheet.hr_first is None
            or sheet.hr_last is None
            or (parsed.first_day <= sheet.hr_first and parsed.last_day >= sheet.hr_last)
        )  # a correction of a few days does not replace the totals of the whole period
        if totals and employee.hr is not None and version >= sheet.hr_at and wider:
            values |= {
                "hr": employee.hr, "hr_at": version, "hr_first": parsed.first_day, "hr_last": parsed.last_day,
            }  # fmt: skip
        return sheet.model_copy(update=values)
