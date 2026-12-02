"""Daily report: status (BR-50, BR-51, BR-53, BR-54), section notes (BR-55), mail texts (BR-56, BR-57)."""

from collections.abc import Callable, Iterable, Mapping
from datetime import date, datetime

from backend.core.base import BaseBusiness
from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.business.text_rules import EnglishTextRule
from backend.features.daily_production_report.constants import (
    MAIL_DATE_PLACEHOLDER,
    MAX_SECTION_NOTE_LENGTH,
    SECTION_NAMES,
    UNITS,
)
from backend.features.daily_production_report.models.daily_report import DailyReport
from backend.features.daily_production_report.models.enums import EntryStatus, ReportStatus, UnitCode
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry

VIEWABLE = (ReportStatus.APPROVED, ReportStatus.HISTORY)
DONE_STATUSES = (EntryStatus.SUBMITTED, EntryStatus.NO_PRODUCTION)
MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)  # fmt: skip
WEEKDAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def ordinal_suffix(day: int) -> str:
    """BR-57: 1, 21, 31 -> st; 2, 22 -> nd; 3, 23 -> rd; others th."""
    if day in (1, 21, 31):
        return "st"
    if day in (2, 22):
        return "nd"
    if day in (3, 23):
        return "rd"
    return "th"


class ReportBusiness(BaseBusiness[DailyReport]):
    # ---- status ----
    def status_of(self, report: DailyReport | None) -> ReportStatus:
        """BR-50: a working day without a record is still receiving numbers."""
        return report.status if report is not None else ReportStatus.RECEIVING

    def new_report(self, report_date: date) -> DailyReport:
        """BR-50: (none) -> Đang nhận số."""
        return DailyReport(report_date=report_date)

    def ensure_status(self, report: DailyReport | None, expected: ReportStatus, action: str) -> None:
        """BR-50: refuse an action that the current status does not allow."""
        status = self.status_of(report)
        if status != expected:
            raise BusinessRuleViolation(message=f"Báo cáo đang ở trạng thái {status.value}, không thể {action}.")

    def ensure_working_day(self, report_date: date, is_working_day: bool) -> None:
        """BR-02: a rest day has no report."""
        if not is_working_day:
            raise BusinessRuleViolation(message=self.rest_day_message(report_date))

    @staticmethod
    def rest_day_message(report_date: date) -> str:
        return f"Ngày {report_date:%d/%m/%Y} là ngày nghỉ, không có báo cáo."

    def missing_units(self, entries: Mapping[UnitCode, UnitDailyEntry]) -> list[str]:
        """Units not yet sent or returned (BR-51 list), in the order of section 3."""
        return [
            unit.name for unit in UNITS if unit.code not in entries or entries[unit.code].status not in DONE_STATUSES
        ]

    def approved(
        self,
        report: DailyReport | None,
        report_date: date,
        is_working_day: bool,
        entries: Mapping[UnitCode, UnitDailyEntry],
        by: str,
        now: datetime,
    ) -> DailyReport:
        """BR-51: working day, report receiving numbers, all 11 units Đã gửi or Không sản xuất."""
        self.ensure_working_day(report_date, is_working_day)
        self.ensure_status(report, ReportStatus.RECEIVING, "duyệt")
        missing = self.missing_units(entries)
        if missing:
            raise BusinessRuleViolation(
                message=f"Chưa thể duyệt: còn đơn vị chưa gửi số hoặc đang bị trả lại: {', '.join(missing)}."
            )
        base = report if report is not None else self.new_report(report_date)
        return base.model_copy(update={"status": ReportStatus.APPROVED, "approved_by": by, "approved_at": now})

    def reopened(self, report: DailyReport | None, reason: str, by: str, now: datetime) -> DailyReport:
        """BR-50: Đã duyệt -> Đang nhận số (the previous approval stays visible)."""
        self.ensure_status(report, ReportStatus.APPROVED, "mở lại")
        return report.model_copy(  # type: ignore[union-attr]
            update={"status": ReportStatus.RECEIVING, "reopen_reason": reason, "reopened_by": by, "reopened_at": now}
        )

    def is_viewable(self, report: DailyReport | None, is_approver: bool) -> bool:
        """BR-53: a viewer (no APPROVER role) only sees approved or history reports."""
        return is_approver or (report is not None and report.status in VIEWABLE)

    def latest_viewable(self, reports: Iterable[DailyReport], working_day: Callable[[date], bool]) -> date | None:
        """BR-05 (Screen 4): the latest day with an approved (or history) report."""
        days = [r.report_date for r in reports if r.status in VIEWABLE and working_day(r.report_date)]
        return max(days, default=None)

    def visible_days(
        self, reports: Iterable[DailyReport], working_day: Callable[[date], bool], is_approver: bool, limit: int
    ) -> list[DailyReport]:
        """UC-27: latest report days the user may see (BR-53), newest first."""
        visible = [r for r in reports if working_day(r.report_date) and (is_approver or r.status in VIEWABLE)]
        return sorted(visible, key=lambda r: r.report_date, reverse=True)[:limit]

    @staticmethod
    def not_approved_message(report_date: date) -> str:
        return f"Báo cáo ngày {report_date:%d/%m/%Y} chưa được duyệt."

    def can_copy_mail(self, report: DailyReport | None) -> bool:
        """BR-54: copy the mail subject / body only when the report is approved."""
        return report is not None and report.status == ReportStatus.APPROVED

    # ---- notes ----
    def edited_note(self, text: str | None) -> str | None:
        """UC-10: the approver's note of a section (English, <= 3000 characters); None = use the units' notes."""
        if text is None or not text.strip():
            return None
        if len(text) > MAX_SECTION_NOTE_LENGTH:
            raise BusinessRuleViolation(message=f"Ghi chú tối đa {MAX_SECTION_NOTE_LENGTH} ký tự.")
        EnglishTextRule().check(text)
        return text.strip()

    def section_notes(
        self, report: DailyReport | None, entries: Mapping[UnitCode, UnitDailyEntry]
    ) -> dict[int, tuple[str, bool]]:
        """BR-55: section number -> (note text, edited by the approver)."""
        result: dict[int, tuple[str, bool]] = {}
        for number, name in SECTION_NAMES.items():
            edited = (report.section_notes.get(str(number)) if report else None) or ""
            if edited.strip():
                result[number] = (edited, True)
                continue
            lines: list[str] = []
            for unit in (u for u in UNITS if u.section == number):
                entry = entries.get(unit.code)
                if entry is None:
                    continue
                if entry.status == EntryStatus.NO_PRODUCTION:
                    lines.append(f"- {unit.mail_name}: No production - {entry.no_production_reason}")
                elif entry.has_numbers:
                    lines += [f"- {line.strip()}" for line in entry.note.splitlines() if line.strip()]
            result[number] = ("\n".join(lines) or f"- The control number of {name} is normal.", False)
        return result

    # ---- mail texts ----
    def subject(self, report_date: date) -> str:
        """BR-57: ``[28th NOV] DAILY PRODUCTION REPORT``."""
        month = MONTH_NAMES[report_date.month - 1][:3].upper()
        return f"[{self.day_text(report_date)} {month}] DAILY PRODUCTION REPORT"

    @staticmethod
    def day_text(report_date: date) -> str:
        return f"{report_date.day}{ordinal_suffix(report_date.day)}"

    def long_date(self, report_date: date) -> str:
        """BR-57: ``{date}`` = ``28th November 2026``."""
        return f"{self.day_text(report_date)} {MONTH_NAMES[report_date.month - 1]} {report_date.year}"

    def intro(self, template: str, report_date: date) -> str:
        return template.replace(MAIL_DATE_PLACEHOLDER, self.long_date(report_date))

    def heading(self, number: int, report_date: date) -> str:
        """BR-56: ``1/ Knitting (Saturday – 28th November)``."""
        weekday = WEEKDAY_NAMES[report_date.weekday()]
        day = f"{self.day_text(report_date)} {MONTH_NAMES[report_date.month - 1]}"
        return f"{number}/ {SECTION_NAMES[number]} ({weekday} – {day})"
