"""UC-11: weave the Wrapped of the logged-in user.

Comparing one person with the company means working out everybody's year, so the first person who presses the button
weaves it for everybody; the next ones only open theirs. New figures of HR start a new round.
"""

import threading
from typing import Any, ClassVar

from backend.core.base import BaseService, EmptyRequest
from backend.core.exceptions import NotFoundError
from backend.core.profile import EmployeeProfileManager
from backend.features.attendance.builders.wrapped_builder import WrappedDataBuilder
from backend.features.attendance.business.profile_rules import OwnCodeRule
from backend.features.attendance.business.wrapped_company_business import WrappedCompanyBusiness
from backend.features.attendance.business.wrapped_person_business import WrappedPersonBusiness, clock
from backend.features.attendance.constants import WRAPPED_YEAR
from backend.features.attendance.dto.wrapped_dto import MyWrappedResponse
from backend.features.attendance.models.name_match import NameMatch
from backend.features.attendance.models.wrapped import PersonYear, Wrapped
from backend.features.attendance.repositories.import_batch_repository import ImportBatchRepository
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository
from backend.features.attendance.repositories.wrapped_repository import WrappedRepository


class CreateMyWrappedService(BaseService[EmptyRequest, MyWrappedResponse]):
    _one_at_a_time: ClassVar[threading.Lock] = threading.Lock()  # the others wait for the result, not compute it too

    def __init__(
        self, profiles: EmployeeProfileManager | None = None, timesheets: TimesheetRepository | None = None,
        batches: ImportBatchRepository | None = None, wrapped: WrappedRepository | None = None,
    ) -> None:  # fmt: skip
        self.profiles = profiles or EmployeeProfileManager()
        self.timesheets = timesheets or TimesheetRepository()
        self.batches = batches or ImportBatchRepository()
        self.wrapped = wrapped or WrappedRepository()
        self.person_rules = WrappedPersonBusiness()

    def execute(self, request: EmptyRequest) -> MyWrappedResponse:
        profile, user = self.profiles.own(), self.current_user
        if profile is None:
            raise NotFoundError("Hãy nhập mã nhân viên ở màn hình Chấm công của tôi trước.")
        code = profile.employee_code
        sheets = self.timesheets.of_employee(code)
        if sheets and not profile.verified and user is not None and not user.is_admin:
            OwnCodeRule().check(NameMatch(account_name=user.full_name, employee_name=sheets[-1].name))
        data_date, key = self.batches.last_data_date(), self.wrapped.id_of(WRAPPED_YEAR, code)
        with self._one_at_a_time:
            mine = self.wrapped.get(key)
            if mine is None or mine.data_date != data_date:
                self._weave_everybody(data_date)
                mine = self.wrapped.get(key)
            if mine is None or mine.data_date != data_date:
                raise NotFoundError(f"Mã {code} chưa có đủ giờ vào ra trong năm {WRAPPED_YEAR} để làm Wrapped.")
            if not mine.opened:
                mine = self.wrapped.save(mine.model_copy(update={"opened": True}))
        return MyWrappedResponse(employee_code=code, data=mine.data, data_date=data_date)

    def _weave_everybody(self, data_date: Any) -> None:
        years = [self.person_rules.year_of(s, WRAPPED_YEAR) for s in self.timesheets.by_employee().values()]
        people = [p for p in years if p.paired]
        company = WrappedCompanyBusiness(people)
        shared = {"company": {"hours": company.company_hours()}, "holidays": company.holidays()}
        opened = {w.id for w in self.wrapped.list_all() if w.opened}
        rows = []
        for p in people:
            key = self.wrapped.id_of(WRAPPED_YEAR, p.code)
            data = WrappedDataBuilder(WRAPPED_YEAR, p.name, self._facts(p, company) | shared).build()
            row = Wrapped(employee_code=p.code, year=WRAPPED_YEAR, data_date=data_date, opened=key in opened, data=data)
            rows.append(row.model_copy(update={"id": key}))
        self.wrapped.save_many(rows)
        self.logger.info("Wrapped %s woven for %s people, %s teams", WRAPPED_YEAR, len(rows), len(company.teams))

    def _facts(self, p: PersonYear, company: WrappedCompanyBusiness) -> dict[str, Any]:
        rules, (team, quiz) = self.person_rules, company.team(p)
        return {
            "workedDays": p.worked_days, "days": rules.letters(p, WRAPPED_YEAR),
            "earliest": company.earliest(p), "latest": company.latest(p), "closeCall": rules.close_call(p),
            "typical": {"in": clock(p.typical_in or 0), "out": clock(p.typical_out or 0)},
            "lucky": rules.lucky(p), "weekdays": rules.weekdays(p), "streak": rules.streak(p.days),
            "leave": rules.leave(p.days), "overtime": {"hours": p.overtime}, "buddy": company.buddy(p),
            "rank": {"early": company.top_percent(p, "early"), "late": company.top_percent(p, "late")},
            "persona": company.character(p), "team": team, "quiz": quiz,
        }  # fmt: skip
