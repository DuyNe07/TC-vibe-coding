"""UC-24: action log of a report date, newest first."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness, vietnam_now
from backend.features.daily_production_report.constants import UNIT_BY_CODE
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.report_dto import ActionLogResponse, ActionLogRowDTO
from backend.features.daily_production_report.repositories.action_log_repository import ActionLogRepository
from backend.features.daily_production_report.repositories.holiday_repository import HolidayRepository


class ListActionLogService(BaseService[ReportDateRequest, ActionLogResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.logs = ActionLogRepository()
        self.holidays = HolidayRepository()

    def execute(self, request: ReportDateRequest) -> ActionLogResponse:
        day = request.report_date or CalendarBusiness(self.holidays.dates()).default_date(self.clock().date())
        rows = [
            ActionLogRowDTO(
                at=log.at,
                username=log.username,
                action=log.action.value,
                unit_name=UNIT_BY_CODE[log.unit_code].name if log.unit_code else "",
                detail=log.detail,
            )
            for log in self.logs.by_date(day)
        ]
        self.logger.info("Action log %s: %s rows", day, len(rows))
        return ActionLogResponse(rows=rows)
