"""UC-01: open the entry form of a unit for a report date."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.builders.entry_rows_builder import EntryRowsBuilder
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.business.threshold_business import ThresholdBusiness
from backend.features.daily_production_report.constants import SEWING_UNITS, UNIT_BY_CODE
from backend.features.daily_production_report.dto.common_dto import UnitOptionDTO
from backend.features.daily_production_report.dto.entry_dto import (
    DyeingPlanDTO,
    EntryFormResponse,
    OpenEntryFormRequest,
)
from backend.features.daily_production_report.models.dyeing_monthly_plan import DyeingMonthlyPlan
from backend.features.daily_production_report.models.enums import EntryStatus, UnitCode
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.note_template_repository import NoteTemplateRepository
from backend.features.daily_production_report.repositories.note_threshold_repository import NoteThresholdRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)

REST_DAY_MESSAGE = "Ngày nghỉ - số được lưu nhưng không đưa vào báo cáo."
LOCKED_MESSAGE = "Báo cáo ngày này đã duyệt, không sửa được."


class OpenEntryFormService(BaseService[OpenEntryFormRequest, EntryFormResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()
        self.holidays = HolidayRepository()
        self.thresholds = NoteThresholdRepository()
        self.templates = NoteTemplateRepository()
        self.access = AccessBusiness()
        self.calculation = CalculationBusiness()

    def execute(self, request: OpenEntryFormRequest) -> EntryFormResponse:
        access = self.access.access_from(self.current_user)
        options = [UnitOptionDTO(code=code.value, name=UNIT_BY_CODE[code].name) for code in access.units]
        if not access.units:
            self.logger.info("Entry form refused: user %s has no unit", access.username)
            return EntryFormResponse(message=AccessBusiness.NO_UNIT_MESSAGE)
        unit = self.access.unit_of(request.unit_code) if request.unit_code else access.units[0]
        self.access.ensure_unit(access, unit)
        now = self.clock()
        calendar = CalendarBusiness(self.holidays.dates())
        day = request.report_date or calendar.default_date(now.date())
        entry = self.entries.get_entry(day, unit)
        report = self.reports.by_date(day)
        plan = self.plans.by_month(f"{day:%Y-%m}")
        targets = self.calculation.targets(unit, day, self.targets.list_all(), plan)
        has_numbers = entry is not None and entry.status in (EntryStatus.SUBMITTED, EntryStatus.RETURNED)
        values = entry.values if entry is not None and has_numbers else {}
        metrics = self.calculation.calculate(unit, values, targets)
        threshold = ThresholdBusiness()
        breaches = threshold.breaches(unit, metrics, threshold.settings(self.thresholds.list_all())) if values else []
        settings = SettingsBusiness()
        templates = settings.templates_for(
            settings.templates_or_default(self.templates.list_all(), self.templates.never_saved()), unit
        )
        note_lines = entry.note.splitlines() if entry else []
        working = calendar.is_working_day(day)
        locked = EntryBusiness.is_locked(report, working)
        deadline = calendar.deadline(day)
        messages = [] if working else [REST_DAY_MESSAGE]
        if entry is not None and entry.status == EntryStatus.RETURNED:
            messages.append(f"Số bị trả lại: {entry.return_reason}")
        if locked:
            messages.append(LOCKED_MESSAGE)
        self.logger.info(
            "Entry form %s %s: status=%s locked=%s", unit.value, day, entry.status if entry else "-", locked
        )
        return EntryFormResponse(
            allowed_units=options,
            unit_code=unit.value,
            unit_name=UNIT_BY_CODE[unit].name,
            report_date=day,
            is_rest_day=not working,
            deadline=deadline,
            status=(entry.status if entry else EntryStatus.NOT_SUBMITTED).value,
            status_label=EntryBusiness().display_status(entry, deadline, now).value,
            is_late=bool(entry and entry.is_late),
            first_submitted_at=entry.first_submitted_at if entry else None,
            last_edited_at=entry.last_edited_at if entry else None,
            last_edited_by=entry.last_edited_by if entry else "",
            report_status=ReportBusiness().status_of(report).value if working else "",
            locked=locked,
            return_reason=entry.return_reason if entry and entry.status == EntryStatus.RETURNED else "",
            no_production_reason=entry.no_production_reason if entry else "",
            rows=EntryRowsBuilder(unit, metrics, {b.metric for b in breaches}).build(),
            note=entry.note if entry else "",
            note_templates=templates,
            selected_templates=[line for line in note_lines if line in templates],
            extra_note="\n".join(line for line in note_lines if line not in templates),
            breaches=[b.message for b in breaches],
            is_sewing=unit in SEWING_UNITS,
            is_dyeing_hcm=unit == UnitCode.DYE_HCM,
            dyeing_plan=self._plan(plan) if unit == UnitCode.DYE_HCM else None,
            message="\n".join(messages),
            already_submitted=entry is not None and entry.first_submitted_at is not None,
        )

    def _plan(self, plan: DyeingMonthlyPlan | None) -> DyeingPlanDTO | None:
        if plan is None:
            return None
        daily = self.calculation.dyeing_daily_targets(plan)
        return DyeingPlanDTO(
            month=plan.month,
            dyeing_total_kg=plan.dyeing_total_kg,
            presetting_total_kg=plan.presetting_total_kg,
            finishing_total_kg=plan.finishing_total_kg,
            inbound_total_kg=plan.inbound_total_kg,
            working_days=plan.working_days,
            daily_dyeing_kg=daily.get("daily_dyeing_kg"),
            daily_presetting_kg=daily.get("daily_presetting_kg"),
            daily_finishing_kg=daily.get("daily_finishing_kg"),
            daily_inbound_kg=daily.get("daily_inbound_kg"),
        )
