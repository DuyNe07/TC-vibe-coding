"""Settings rules: BR-22 (monthly dyeing plan), BR-61 (fixed targets), BR-63 (thresholds), BR-64 (note
templates), BR-65 (holidays), BR-66 (mail settings)."""

from collections import Counter
from collections.abc import Collection, Sequence
from datetime import date
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.business.text_rules import EnglishTextRule
from backend.features.daily_production_report.constants import (
    DEFAULT_MAIL_CLOSING,
    DEFAULT_MAIL_GREETING,
    DEFAULT_MAIL_INTRO,
    DEFAULT_MAIL_SIGNATURE,
    DEFAULT_NOTE_TEMPLATES,
    FIRST_DAY,
    MAIL_DATE_PLACEHOLDER,
    MAIL_LIMITS,
    MAX_PERCENT_THRESHOLD,
    MAX_TEMPLATE_LENGTH,
    THRESHOLD_BY_KEY,
)
from backend.features.daily_production_report.models.dyeing_monthly_plan import DyeingMonthlyPlan
from backend.features.daily_production_report.models.enums import UnitCode
from backend.features.daily_production_report.models.mail_settings import MailSettings
from backend.features.daily_production_report.models.note_template import NoteTemplate

SUNDAY = 6
MAX_WORKING_DAYS = Decimal(31)


class EffectiveDateRule(BaseBusinessRule[date]):
    code = "BR-61"
    message = "Ngày áp dụng phải từ 01/01/2026."
    field = "effective_from"

    def is_satisfied_by(self, target: date) -> bool:
        return target >= FIRST_DAY


class MailIntroRule(BaseBusinessRule[str]):
    code = "BR-66"
    message = "Câu mở đầu phải chứa {date} để app điền ngày báo cáo."
    field = "intro_template"

    def is_satisfied_by(self, target: str) -> bool:
        return MAIL_DATE_PLACEHOLDER in target


class SettingsBusiness(BaseBusiness[date]):
    @staticmethod
    def mail_or_default(stored: MailSettings | None) -> MailSettings:
        """4.7: the stored settings, or the initial texts while nothing was saved."""
        if stored is not None:
            return stored
        return MailSettings(
            greeting=DEFAULT_MAIL_GREETING,
            intro_template=DEFAULT_MAIL_INTRO,
            closing=DEFAULT_MAIL_CLOSING,
            signature=DEFAULT_MAIL_SIGNATURE,
        )

    @staticmethod
    def templates_or_default(stored: Sequence[NoteTemplate], never_saved: bool) -> list[NoteTemplate]:
        """4.8: the initial sentences ("Tất cả") while the approver never saved the list (id "" = not stored)."""
        if never_saved:
            return [NoteTemplate(id="", text=text) for text in DEFAULT_NOTE_TEMPLATES]
        return list(stored)

    @staticmethod
    def templates_for(templates: Sequence[NoteTemplate], unit_code: UnitCode) -> list[str]:
        """Active sentences shown for a unit (its own + "Tất cả")."""
        return [t.text for t in templates if t.active and t.unit_code in (None, unit_code)]

    def ensure_target(self, value: Decimal | None, effective_from: date | None, label: str) -> None:
        """BR-13 (value >= 0) and BR-61 (effective date from 01/01/2026)."""
        if value is None or value < 0:
            raise BusinessRuleViolation(message=f'Ô "{label}" phải là số lớn hơn hoặc bằng 0.')
        if effective_from is None:
            raise BusinessRuleViolation(message="Vui lòng nhập ngày áp dụng.")
        EffectiveDateRule().check(effective_from)

    def ensure_threshold(self, key: str, value: Decimal | None) -> None:
        """BR-63: a threshold is >= 0; a % threshold is <= 1000."""
        definition = THRESHOLD_BY_KEY.get(key)
        if definition is None:
            raise BusinessRuleViolation(message=f"Không có ngưỡng {key}.")
        too_big = definition.is_percent and value is not None and value > MAX_PERCENT_THRESHOLD
        if value is None or value < 0 or too_big:
            raise BusinessRuleViolation(message="Ngưỡng phải từ 0 đến 1000.")

    def ensure_templates(self, templates: Sequence[NoteTemplate]) -> None:
        """BR-12 English, <= 300 characters; BR-64 active sentences unique per unit or "Tất cả" (case-insensitive)."""
        for template in templates:
            if not template.text.strip() or len(template.text) > MAX_TEMPLATE_LENGTH:
                raise BusinessRuleViolation(message=f"Câu mẫu phải có từ 1 đến {MAX_TEMPLATE_LENGTH} ký tự.")
            EnglishTextRule().check(template.text)
        active = [t for t in templates if t.active]
        for template in active:
            same = [
                other
                for other in active
                if other.text.strip().lower() == template.text.strip().lower()
                and (other.unit_code == template.unit_code or None in (other.unit_code, template.unit_code))
            ]
            if len(same) > 1:
                raise BusinessRuleViolation(message="Câu mẫu này đã có.")

    def ensure_holidays(
        self, wanted: Sequence[date], changed: Collection[date], approved_days: Collection[date]
    ) -> None:
        """BR-65: no duplicate, no Sunday, no added / removed holiday on a day with an approved report."""
        for day, count in Counter(wanted).items():
            if count > 1:
                raise BusinessRuleViolation(message=f"Ngày {day:%d/%m/%Y} đã là ngày lễ.")
        for day in wanted:
            if day.weekday() == SUNDAY:
                raise BusinessRuleViolation(message="Chủ nhật đã là ngày nghỉ.")
        for day in sorted(changed):
            if day in approved_days:
                raise BusinessRuleViolation(message=f"Ngày {day:%d/%m/%Y} đã có báo cáo duyệt, mở lại báo cáo trước.")

    def ensure_mail(self, settings: MailSettings) -> None:
        """BR-66: 4 texts not empty, lengths of 4.7, the intro contains {date}."""
        for name, limit in MAIL_LIMITS.items():
            text = getattr(settings, name)
            if not text.strip() or len(text) > limit:
                raise BusinessRuleViolation(message=f"Các ô nội dung mail không được trống và tối đa {limit} ký tự.")
        MailIntroRule().check(settings.intro_template)

    def ensure_plan(self, plan: DyeingMonthlyPlan) -> None:
        """BR-22: 4 monthly totals > 0, working days > 0 and <= 31 with at most 1 decimal."""
        totals = (plan.dyeing_total_kg, plan.presetting_total_kg, plan.finishing_total_kg, plan.inbound_total_kg)
        if any(value <= 0 for value in totals):
            raise BusinessRuleViolation(message="Các tổng mục tiêu tháng phải lớn hơn 0.")
        days = plan.working_days
        if days <= 0 or days > MAX_WORKING_DAYS or days != days.quantize(Decimal("0.1")):
            raise BusinessRuleViolation(message="Số ngày làm việc phải lớn hơn 0 và không quá 31.")

    def ensure_plan_exists(self, plan: DyeingMonthlyPlan | None, unit_code: UnitCode, report_date: date) -> None:
        """BR-22: Nhuộm HCM sends numbers only when the month of the report date has a plan."""
        if unit_code == UnitCode.DYE_HCM and plan is None:
            raise BusinessRuleViolation(
                message=f"Chưa có mục tiêu tháng {report_date:%m/%Y} của Nhuộm HCM. "
                "Vui lòng nhập mục tiêu tháng trước khi gửi số."
            )
