"""UC-09: the overview as an Excel file."""

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.attendance.builders.overview_builder import OverviewFileBuilder
from backend.features.attendance.builders.person_view_builder import DayBuilder
from backend.features.attendance.business.pay_period_business import PayPeriodBusiness
from backend.features.attendance.business.period_business import PeriodBusiness
from backend.features.attendance.dto.export_dto import ExportOverviewRequest
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository


class ExportOverviewService(BaseService[ExportOverviewRequest, FileDownloadDTO]):
    def __init__(self, timesheets: TimesheetRepository | None = None) -> None:
        self.timesheets = timesheets or TimesheetRepository()
        self.rules = PeriodBusiness()

    def execute(self, request: ExportOverviewRequest) -> FileDownloadDTO:
        period = PayPeriodBusiness().period_by_key(request.period_key)
        people = self.rules.everybody(period, self.timesheets.by_employee(), request.team)
        entries = self.rules.day_rules.change_entries
        days = [(p, DayBuilder(d, [entries(c) for c in d.changes]).build()) for p in people for d in p.days]
        self.logger.info("Excel report of %s: %s people, %s days", period.key, len(people), len(days))
        return OverviewFileBuilder(period, people, days).build()
