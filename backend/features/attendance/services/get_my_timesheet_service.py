"""UC-06: the attendance of the logged-in user, and of nobody else."""

from backend.core.base import BaseService
from backend.core.profile import EmployeeProfileManager
from backend.features.attendance.builders.person_view_builder import DayBuilder, PersonViewBuilder
from backend.features.attendance.business.pay_period_business import PayPeriodBusiness
from backend.features.attendance.business.period_business import PeriodBusiness
from backend.features.attendance.business.profile_rules import OwnCodeRule
from backend.features.attendance.dto.timesheet_dto import MyTimesheetRequest, PersonTimesheetResponse
from backend.features.attendance.models.name_match import NameMatch
from backend.features.attendance.repositories.import_batch_repository import ImportBatchRepository
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository


class GetMyTimesheetService(BaseService[MyTimesheetRequest, PersonTimesheetResponse]):
    def __init__(
        self, profiles: EmployeeProfileManager | None = None, timesheets: TimesheetRepository | None = None,
        batches: ImportBatchRepository | None = None,
    ) -> None:  # fmt: skip
        self.profiles = profiles or EmployeeProfileManager()
        self.timesheets = timesheets or TimesheetRepository()
        self.batches = batches or ImportBatchRepository()
        self.periods, self.rules = PayPeriodBusiness(), PeriodBusiness()

    def execute(self, request: MyTimesheetRequest) -> PersonTimesheetResponse:
        profile = self.profiles.own()
        if profile is None:
            return PersonTimesheetResponse()
        code = profile.employee_code
        sheets, user = self.timesheets.of_employee(code), self.current_user
        if sheets and not profile.verified and user is not None and not user.is_admin:
            # the code was entered before any file contained it: whose data it is shows only now
            OwnCodeRule().check(NameMatch(account_name=user.full_name, employee_name=sheets[-1].name))
        history = self.rules.history(sheets, self.periods)
        if not history:
            self.logger.info("No attendance data for employee %s", code)
            return PersonTimesheetResponse()
        period, result = next((h for h in history if h[0].key == request.period_key), history[-1])
        days = [DayBuilder(d, [self.rules.day_rules.change_entries(c) for c in d.changes]).build() for d in result.days]
        self.logger.info("Timesheet of %s, period %s", code, period.key)
        return PersonTimesheetResponse(
            person=PersonViewBuilder(period, result, days, history).build(), data_date=self.batches.last_data_date()
        )
