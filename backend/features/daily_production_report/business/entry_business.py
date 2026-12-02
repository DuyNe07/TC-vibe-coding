"""Unit numbers: cell checks (BR-13..BR-17), note (BR-12), status (BR-10, BR-11, BR-19), lock (BR-52)."""

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule, RuleViolation
from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness
from backend.features.daily_production_report.business.entry_rules import (
    AGradeRule,
    MachineTotalRule,
    NonNegativeRule,
    PercentRangeRule,
    SewingPositiveRule,
)
from backend.features.daily_production_report.business.text_rules import EnglishTextRule, FutureDateRule, ReasonRule
from backend.features.daily_production_report.constants import MAX_NOTE_LENGTH, UNIT_FIELDS
from backend.features.daily_production_report.models.daily_report import DailyReport
from backend.features.daily_production_report.models.enums import DisplayStatus, EntryStatus, ReportStatus, UnitCode
from backend.features.daily_production_report.models.field_value import DateCheck, EntryValues, FieldValue
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry

LOCKED_STATUSES = (ReportStatus.APPROVED, ReportStatus.HISTORY)


class EntryBusiness(BaseBusiness[FieldValue]):
    def rules(self) -> Sequence[BaseBusinessRule[FieldValue]]:
        return (NonNegativeRule(), PercentRangeRule(), MachineTotalRule(), SewingPositiveRule())

    # ---- cells ----
    def clean_values(self, unit_code: UnitCode, values: Mapping[str, Decimal | None]) -> dict[str, Decimal | None]:
        """Keep only the cells of the unit (4.2a)."""
        return {field.field: values.get(field.field) for field in UNIT_FIELDS[unit_code]}

    def cell_violations(
        self,
        unit_code: UnitCode,
        values: Mapping[str, Decimal | None],
        targets: Mapping[str, Decimal | None],
        strict_integers: bool = True,
    ) -> list[RuleViolation]:
        """BR-13..BR-17 for every cell of the unit; each violation names its cell (``field``)."""
        violations: list[RuleViolation] = []
        for field in UNIT_FIELDS[unit_code]:
            target = FieldValue(
                field=field,
                value=values.get(field.field),
                machine_total=targets.get(field.max_item) if field.max_item else None,
                strict_integer=strict_integers,
            )
            for violation in self.collect_violations(target):
                violations.append(violation.model_copy(update={"field": field.field}))
        violations += self.collect_violations_of_entry(unit_code, values)
        return violations

    @staticmethod
    def collect_violations_of_entry(unit_code: UnitCode, values: Mapping[str, Decimal | None]) -> list[RuleViolation]:
        violation = AGradeRule().evaluate(EntryValues(unit_code=unit_code, values=dict(values)))
        return [violation] if violation else []

    def ensure_valid_cells(
        self, unit_code: UnitCode, values: Mapping[str, Decimal | None], targets: Mapping[str, Decimal | None]
    ) -> None:
        violations = self.cell_violations(unit_code, values, targets)
        if violations:
            raise BusinessRuleViolation(violations)

    # ---- date / texts ----
    def ensure_not_future(self, report_date: date, today: date) -> None:
        """BR-04."""
        FutureDateRule().check(DateCheck(report_date=report_date, today=today))

    def compose_note(self, selected_templates: Sequence[str], extra_note: str) -> str:
        """UC-02 step 3: selected sentences (one per line) + the extra note; BR-12 English only."""
        lines = [text.strip() for text in selected_templates if text.strip()]
        if extra_note.strip():
            lines.append(extra_note.strip())
        note = "\n".join(lines)
        if len(note) > MAX_NOTE_LENGTH:
            raise BusinessRuleViolation(message=f"Ghi chú tối đa {MAX_NOTE_LENGTH} ký tự.")
        EnglishTextRule().check(note)
        return note

    def ensure_reason(self, reason: str, english: bool) -> str:
        """BR-18 (+ BR-12 for the no-production reason)."""
        ReasonRule().check(reason)
        if english:
            EnglishTextRule().check(reason)
        return reason.strip()

    # ---- status ----
    def ensure_not_locked(self, report: DailyReport | None, is_working_day: bool, report_date: date) -> None:
        """BR-52: no change for a day whose report is approved or history (rest days are never locked)."""
        if self.is_locked(report, is_working_day):
            raise BusinessRuleViolation(
                message=f"Báo cáo ngày {report_date:%d/%m/%Y} đã duyệt, không sửa được. "
                "Liên hệ người phụ trách báo cáo để mở lại."
            )

    @staticmethod
    def is_locked(report: DailyReport | None, is_working_day: bool) -> bool:
        return is_working_day and report is not None and report.status in LOCKED_STATUSES

    def ensure_can_return(self, entry: UnitDailyEntry | None) -> UnitDailyEntry:
        """BR-11: only a unit that sent numbers or reported no production can be returned."""
        if entry is None or entry.status not in (EntryStatus.SUBMITTED, EntryStatus.NO_PRODUCTION):
            raise BusinessRuleViolation(message="Chỉ trả lại được đơn vị đã gửi số hoặc báo không sản xuất.")
        return entry

    def display_status(self, entry: UnitDailyEntry | None, deadline: datetime | None, now: datetime) -> DisplayStatus:
        """BR-19: status shown on Screen 2."""
        if entry is None or entry.status == EntryStatus.NOT_SUBMITTED:
            overdue = deadline is not None and now > deadline
            return DisplayStatus.OVERDUE if overdue else DisplayStatus.NOT_SUBMITTED
        if entry.status == EntryStatus.SUBMITTED:
            return DisplayStatus.LATE if entry.is_late else DisplayStatus.SUBMITTED
        if entry.status == EntryStatus.NO_PRODUCTION:
            return DisplayStatus.NO_PRODUCTION
        return DisplayStatus.RETURNED

    # ---- transitions (BR-10: one record per day and unit, sending again overwrites it) ----
    def submitted(
        self,
        existing: UnitDailyEntry | None,
        draft: UnitDailyEntry,
        now: datetime,
        calendar: CalendarBusiness,
    ) -> UnitDailyEntry:
        """BR-11 -> Đã gửi / Không sản xuất. BR-03: first sending time and lateness are set once."""
        first_at = existing.first_submitted_at if existing and existing.first_submitted_at else None
        is_late = existing.is_late if first_at else calendar.is_late(draft.report_date, now)
        update = {
            "status": draft.status,
            "values": draft.values,
            "note": draft.note,
            "no_production_reason": draft.no_production_reason,
            "return_reason": "",
            "first_submitted_at": first_at or now,
            "last_edited_at": now,
            "last_edited_by": draft.last_edited_by,
            "is_late": is_late,
            "source": draft.source,
            "is_rest_day": calendar.is_rest_day(draft.report_date),
        }
        base = existing if existing is not None else draft
        return base.model_copy(update=update)

    @staticmethod
    def is_first_sending(existing: UnitDailyEntry | None) -> bool:
        return existing is None or existing.first_submitted_at is None

    def returned(self, entry: UnitDailyEntry, reason: str) -> UnitDailyEntry:
        """BR-11: Đã gửi / Không sản xuất -> Trả lại; the numbers are kept for the unit to fix."""
        return self.ensure_can_return(entry).model_copy(
            update={"status": EntryStatus.RETURNED, "return_reason": reason}
        )
