"""UC-11: the approver approves the report of a day."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.dto.common_dto import ActionResponse, ReportDateRequest
from backend.features.daily_production_report.models.action_log import ActionLog
from backend.features.daily_production_report.models.enums import ActionType
from backend.features.daily_production_report.repositories.action_log_repository import ActionLogRepository
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)


class ApproveReportService(BaseService[ReportDateRequest, ActionResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.entries = UnitDailyEntryRepository()
        self.reports = DailyReportRepository()
        self.holidays = HolidayRepository()
        self.logs = ActionLogRepository()

    def execute(self, request: ReportDateRequest) -> ActionResponse:
        access_business = AccessBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_approver(access)
        now = self.clock()
        calendar = CalendarBusiness(self.holidays.dates())
        day = request.report_date or calendar.default_date(now.date())
        approved = ReportBusiness().approved(
            self.reports.by_date(day),
            day,
            calendar.is_working_day(day),
            self.entries.by_date(day),
            access.username,
            now,
        )  # BR-51
        self.reports.save(approved)
        self.logs.add(ActionLog(at=now, username=access.username, action=ActionType.APPROVE, report_date=day))
        self.logger.info("Report %s approved by %s", day, access.username or "system")
        return ActionResponse(message=f'Đã duyệt báo cáo ngày {day:%d/%m/%Y}. Bấm "Chép nội dung mail" để gửi.')
