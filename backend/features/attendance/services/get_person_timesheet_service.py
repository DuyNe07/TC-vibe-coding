"""UC-08: the attendance of one employee (screen "Dữ liệu chấm công")."""

from backend.core.base import BaseService
from backend.features.attendance.builders.person_view_builder import DayBuilder, PersonViewBuilder
from backend.features.attendance.business.pay_period_business import PayPeriodBusiness
from backend.features.attendance.business.period_business import PeriodBusiness
from backend.features.attendance.dto.timesheet_dto import PersonTimesheetRequest, PersonTimesheetResponse
from backend.features.attendance.repositories.import_batch_repository import ImportBatchRepository
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository


class GetPersonTimesheetService(BaseService[PersonTimesheetRequest, PersonTimesheetResponse]):
    def __init__(
        self, timesheets: TimesheetRepository | None = None, batches: ImportBatchRepository | None = None
    ) -> None:
        self.timesheets = timesheets or TimesheetRepository()
        self.batches = batches or ImportBatchRepository()
        self.periods, self.rules = PayPeriodBusiness(), PeriodBusiness()

    def execute(self, request: PersonTimesheetRequest) -> PersonTimesheetResponse:
        code = request.employee_code
        history = self.rules.history(self.timesheets.of_employee(code), self.periods)
        if not history:
            self.logger.info("No attendance data for employee %s", code)
            return PersonTimesheetResponse()
        period, result = next((h for h in history if h[0].key == request.period_key), history[-1])
        days = [DayBuilder(d, [self.rules.day_rules.change_entries(c) for c in d.changes]).build() for d in result.days]
        self.logger.info("Timesheet of %s, period %s", code, period.key)
        return PersonTimesheetResponse(
            person=PersonViewBuilder(period, result, days, history).build(), data_date=self.batches.last_data_date()
        )
