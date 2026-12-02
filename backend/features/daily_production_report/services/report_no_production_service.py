"""UC-03: report that a unit did not produce on a report date."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.constants import UNIT_BY_CODE
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.entry_dto import NoProductionRequest
from backend.features.daily_production_report.models.action_log import ActionLog
from backend.features.daily_production_report.models.enums import ActionType, EntrySource, EntryStatus
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry
from backend.features.daily_production_report.repositories.action_log_repository import ActionLogRepository
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)


class ReportNoProductionService(BaseService[NoProductionRequest, ActionResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.holidays = HolidayRepository()
        self.logs = ActionLogRepository()
        self.access = AccessBusiness()
        self.entry = EntryBusiness()

    def execute(self, request: NoProductionRequest) -> ActionResponse:
        unit = self.access.unit_of(request.unit_code)
        day = request.report_date
        now = self.clock()
        access = self.access.access_from(self.current_user)
        self.entry.ensure_not_future(day, now.date())
        self.access.ensure_unit(access, unit)
        calendar = CalendarBusiness(self.holidays.dates())
        report = self.reports.by_date(day)
        self.entry.ensure_not_locked(report, calendar.is_working_day(day), day)
        reason = self.entry.ensure_reason(request.reason, english=True)
        existing = self.entries.get_entry(day, unit)
        draft = UnitDailyEntry(
            report_date=day,
            unit_code=unit,
            status=EntryStatus.NO_PRODUCTION,
            values={},  # UC-03: the numbers typed for that day are cleared
            no_production_reason=reason,
            last_edited_by=access.username,
            source=EntrySource.SCREEN,
        )
        self.entries.save(self.entry.submitted(existing, draft, now, calendar))
        if calendar.is_working_day(day) and report is None:
            self.reports.save(ReportBusiness().new_report(day))
        self.logs.add(
            ActionLog(
                at=now,
                username=access.username,
                action=ActionType.NO_PRODUCTION,
                report_date=day,
                unit_code=unit,
                detail=reason[:500],
            )
        )
        self.logger.info("No production %s %s by %s", unit.value, day, access.username or "system")
        return ActionResponse(message=f"Đã báo {UNIT_BY_CODE[unit].name} không sản xuất ngày {day:%d/%m/%Y}.")
