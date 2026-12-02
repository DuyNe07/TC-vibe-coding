"""UC-12: the approver reopens an approved report with a reason."""

from collections.abc import Callable
from datetime import datetime

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calendar_business import vietnam_now
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.report_dto import ReopenReportRequest
from backend.features.daily_production_report.models.action_log import ActionLog
from backend.features.daily_production_report.models.enums import ActionType
from backend.features.daily_production_report.repositories.action_log_repository import ActionLogRepository
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository


class ReopenReportService(BaseService[ReopenReportRequest, ActionResponse]):
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self.clock = clock or vietnam_now
        self.reports = DailyReportRepository()
        self.logs = ActionLogRepository()

    def execute(self, request: ReopenReportRequest) -> ActionResponse:
        access_business = AccessBusiness()
        access = access_business.access_from(self.current_user)
        access_business.ensure_approver(access)
        day, now = request.report_date, self.clock()
        reason = EntryBusiness().ensure_reason(request.reason, english=False)  # BR-18
        reopened = ReportBusiness().reopened(self.reports.by_date(day), reason, access.username, now)  # BR-50
        self.reports.save(reopened)
        self.logs.add(
            ActionLog(at=now, username=access.username, action=ActionType.REOPEN, report_date=day, detail=reason[:500])
        )
        self.logger.info("Report %s reopened by %s", day, access.username or "system")
        return ActionResponse(message=f"Đã mở lại báo cáo ngày {day:%d/%m/%Y}. Các đơn vị sửa được số.")
