"""UC-02: send (or correct) the numbers of a unit for a report date."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.business.threshold_business import ThresholdBusiness
from backend.features.daily_production_report.constants import UNIT_BY_CODE
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.entry_dto import SubmitEntryRequest
from backend.features.daily_production_report.models.action_log import ActionLog
from backend.features.daily_production_report.models.enums import ActionType, EntrySource, EntryStatus
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry
from backend.features.daily_production_report.repositories.action_log_repository import ActionLogRepository
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.dyeing_plan_repository import DyeingPlanRepository
from backend.features.daily_production_report.repositories.fixed_target_repository import FixedTargetRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.note_threshold_repository import NoteThresholdRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)

REST_DAY_MESSAGE = " Ngày nghỉ - số được lưu nhưng không đưa vào báo cáo."


class SubmitEntryService(BaseService[SubmitEntryRequest, ActionResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.targets = FixedTargetRepository()
        self.plans = DyeingPlanRepository()
        self.holidays = HolidayRepository()
        self.thresholds = NoteThresholdRepository()
        self.logs = ActionLogRepository()
        self.access = AccessBusiness()
        self.entry = EntryBusiness()
        self.calculation = CalculationBusiness()
        self.threshold = ThresholdBusiness()

    def execute(self, request: SubmitEntryRequest) -> ActionResponse:
        unit = self.access.unit_of(request.unit_code)
        day = request.report_date
        now = self.clock()
        access = self.access.access_from(self.current_user)
        self.logger.info("Submit %s %s by %s", unit.value, day, access.username or "system")
        self.entry.ensure_not_future(day, now.date())
        self.access.ensure_unit(access, unit)
        calendar = CalendarBusiness(self.holidays.dates())
        report = self.reports.by_date(day)
        self.entry.ensure_not_locked(report, calendar.is_working_day(day), day)
        plan = self.plans.by_month(f"{day:%Y-%m}")
        targets = self.calculation.targets(unit, day, self.targets.list_all(), plan)
        values = self.entry.clean_values(unit, request.values)
        self.entry.ensure_valid_cells(unit, values, targets)
        SettingsBusiness().ensure_plan_exists(plan, unit, day)
        note = self.entry.compose_note(request.selected_templates, request.extra_note)
        metrics = self.calculation.calculate(unit, values, targets)
        breaches = self.threshold.breaches(unit, metrics, self.threshold.settings(self.thresholds.list_all()))
        self.threshold.ensure_note_when_breached(breaches, note)

        existing = self.entries.get_entry(day, unit)
        draft = UnitDailyEntry(
            report_date=day,
            unit_code=unit,
            status=EntryStatus.SUBMITTED,
            values=values,
            note=note,
            last_edited_by=access.username,
            source=EntrySource.SEWING_FILE if request.from_file else EntrySource.SCREEN,
        )
        first = self.entry.is_first_sending(existing)
        saved = self.entries.save(self.entry.submitted(existing, draft, now, calendar))
        if calendar.is_working_day(day) and report is None:
            self.reports.save(ReportBusiness().new_report(day))  # BR-50: first numbers of the day
        action = ActionType.SUBMIT if first else ActionType.EDIT
        self.logs.add(ActionLog(at=now, username=access.username, action=action, report_date=day, unit_code=unit))
        self.logger.info("Saved %s %s: late=%s, %s breaches", unit.value, day, saved.is_late, len(breaches))
        message = f"Đã gửi số của {UNIT_BY_CODE[unit].name} ngày {day:%d/%m/%Y}."
        if saved.is_late:
            message = message[:-1] + " (gửi trễ)."
        if saved.is_rest_day:
            message += REST_DAY_MESSAGE
        return ActionResponse(message=message)
