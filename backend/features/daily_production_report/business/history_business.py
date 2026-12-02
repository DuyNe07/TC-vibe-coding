"""History rows: checks BR-12..BR-17 + BR-75 and decisions BR-74 (new / overwrite / skip)."""

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal

from backend.core.base import BaseBusiness
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.text_rules import EnglishTextRule
from backend.features.daily_production_report.constants import FIRST_DAY
from backend.features.daily_production_report.models.daily_report import DailyReport
from backend.features.daily_production_report.models.enums import (
    EntrySource,
    EntryStatus,
    HistoryResult,
    ReportStatus,
    UnitCode,
)
from backend.features.daily_production_report.models.history_record import HistoryDecision, HistoryRecord
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry

TargetsOf = Callable[[UnitCode, date], Mapping[str, Decimal | None]]
DUPLICATE_REASON = "Ngày bị trùng trong file"
APPROVED_REASON = "Ngày đã duyệt, mở lại báo cáo trước khi ghi đè"
UNIT_SENT_REASON = "Đã có số do ngành gửi, không ghi đè"


class HistoryBusiness(BaseBusiness[HistoryRecord]):
    def __init__(self) -> None:
        self.entries = EntryBusiness()

    def decide(
        self,
        records: Sequence[HistoryRecord],
        today: date,
        existing: Mapping[tuple[date, UnitCode], UnitDailyEntry],
        reports: Mapping[date, DailyReport],
        targets_of: TargetsOf,
    ) -> list[HistoryDecision]:
        """BR-74 / BR-75 for every row read from the file."""
        counts = Counter((r.unit_code, r.report_date) for r in records if r.report_date is not None)
        return [self._decide(record, today, existing, reports, targets_of, counts) for record in records]

    def _decide(
        self,
        record: HistoryRecord,
        today: date,
        existing: Mapping[tuple[date, UnitCode], UnitDailyEntry],
        reports: Mapping[date, DailyReport],
        targets_of: TargetsOf,
        counts: Counter,
    ) -> HistoryDecision:
        reason = self._problem(record, today, targets_of, counts)
        if reason is None:
            report = reports.get(record.report_date)  # type: ignore[arg-type]
            stored = existing.get((record.report_date, record.unit_code))  # type: ignore[arg-type]
            if report is not None and report.status == ReportStatus.APPROVED:
                reason = APPROVED_REASON
            elif stored is not None and stored.source != EntrySource.HISTORY:
                reason = UNIT_SENT_REASON
            else:
                result = HistoryResult.OVERWRITE if stored is not None else HistoryResult.NEW
                return HistoryDecision(record=record, result=result)
        return HistoryDecision(record=record, result=HistoryResult.SKIP, reason=reason)

    def _problem(self, record: HistoryRecord, today: date, targets_of: TargetsOf, counts: Counter) -> str | None:
        if record.errors:
            return "; ".join(record.errors)
        day = record.report_date
        if day is None:
            return "Ngày không hợp lệ"
        if day < FIRST_DAY or day > today - timedelta(days=1):
            return "Ngày phải từ 01/01/2026 đến hôm qua"
        if counts[(record.unit_code, day)] > 1:
            return DUPLICATE_REASON
        violations = self.entries.cell_violations(
            record.unit_code, record.values, targets_of(record.unit_code, day), record.strict_integers
        )
        if violations:
            return "; ".join(v.message for v in violations)
        violation = EnglishTextRule().evaluate(record.note)
        return violation.message if violation else None

    def to_entry(
        self, decision: HistoryDecision, stored: UnitDailyEntry | None, now: datetime, by: str, is_rest_day: bool
    ) -> UnitDailyEntry:
        """UC-23: saved as Đã gửi, source Lịch sử, not late, sent at the saving time, note from the file."""
        record = decision.record
        update = {
            "status": EntryStatus.SUBMITTED,
            "values": self.entries.clean_values(record.unit_code, record.values),
            "note": record.note,
            "no_production_reason": "",
            "return_reason": "",
            "first_submitted_at": now,
            "last_edited_at": now,
            "last_edited_by": by,
            "is_late": False,
            "source": EntrySource.HISTORY,
            "is_rest_day": is_rest_day,
        }
        if stored is not None:
            return stored.model_copy(update=update)
        return UnitDailyEntry(report_date=record.report_date, unit_code=record.unit_code, **update)  # type: ignore[arg-type]

    def history_report(self, report: DailyReport | None, report_date: date) -> DailyReport:
        """BR-74: the report of a working day with saved rows becomes Lịch sử (never an approved one)."""
        base = report if report is not None else DailyReport(report_date=report_date)
        return base.model_copy(update={"status": ReportStatus.HISTORY})
