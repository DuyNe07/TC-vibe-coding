"""UC-09: the approver returns the numbers of a unit with a reason."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.constants import UNIT_BY_CODE
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.status_dto import ReturnEntryRequest
from backend.features.daily_production_report.models.action_log import ActionLog
from backend.features.daily_production_report.models.enums import ActionType
from backend.features.daily_production_report.repositories.action_log_repository import ActionLogRepository
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)


class ReturnEntryService(BaseService[ReturnEntryRequest, ActionResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.holidays = HolidayRepository()
        self.logs = ActionLogRepository()

    def execute(self, request: ReturnEntryRequest) -> ActionResponse:
        access_business, entry_business = AccessBusiness(), EntryBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_approver(access)
        unit = access_business.unit_of(request.unit_code)
        day = request.report_date
        calendar = CalendarBusiness(self.holidays.dates())
        entry_business.ensure_not_locked(self.reports.by_date(day), calendar.is_working_day(day), day)  # BR-52
        reason = entry_business.ensure_reason(request.reason, english=False)  # BR-18
        returned = entry_business.returned(entry_business.ensure_can_return(self.entries.get_entry(day, unit)), reason)
        self.entries.save(returned)
        self.logs.add(
            ActionLog(
                at=self.clock(),
                username=access.username,
                action=ActionType.RETURN,
                report_date=day,
                unit_code=unit,
                detail=f"Trả lại: {reason}"[:500],
            )
        )
        self.logger.info("Returned %s %s by %s", unit.value, day, access.username or "system")
        return ActionResponse(message=f"Đã trả lại số của {UNIT_BY_CODE[unit].name}.")
