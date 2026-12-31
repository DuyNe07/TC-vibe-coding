"""UC-07: everybody in one pay period, of the whole company or one unit."""

from backend.core.base import BaseService
from backend.features.attendance.builders.change_builder import ChangeBuilder
from backend.features.attendance.builders.overview_builder import OverviewBuilder
from backend.features.attendance.business.pay_period_business import PayPeriodBusiness
from backend.features.attendance.business.period_business import PeriodBusiness
from backend.features.attendance.dto.overview_dto import OverviewRequest, OverviewResponse
from backend.features.attendance.repositories.import_batch_repository import ImportBatchRepository
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository


class GetOverviewService(BaseService[OverviewRequest, OverviewResponse]):
    def __init__(
        self, timesheets: TimesheetRepository | None = None, batches: ImportBatchRepository | None = None
    ) -> None:
        self.timesheets = timesheets or TimesheetRepository()
        self.batches = batches or ImportBatchRepository()
        self.periods, self.rules = PayPeriodBusiness(), PeriodBusiness()

    def execute(self, request: OverviewRequest) -> OverviewResponse:
        by_employee = self.timesheets.by_employee()
        keys = sorted({s.period_key for sheets in by_employee.values() for s in sheets}, reverse=True)
        if not keys:
            return OverviewResponse()
        periods = [self.periods.period_by_key(key) for key in keys]
        period = next((p for p in periods if p.key == request.period_key), periods[0])
        people = self.rules.everybody(period, by_employee, request.team)
        teams = [s.team for sheets in by_employee.values() for s in sheets if s.period_key == period.key and s.team]
        changes = [
            ChangeBuilder(p.employee_code, p.name, c, *self.rules.day_rules.change_entries(c)).build()
            for p in people for d in p.days for c in d.changes
        ]  # fmt: skip
        self.logger.info("Overview of %s, team %r: %s people", period.key, request.team, len(people))
        return OverviewBuilder(period, periods, teams, people, changes, self.batches.last_data_date()).build()
