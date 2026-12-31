"""UC-05: the user links their account to their employee code and e-mail (once)."""

from backend.core.base import BaseService
from backend.core.profile import EmployeeProfileManager, clean_employee_code
from backend.features.attendance.builders.person_view_builder import team_label
from backend.features.attendance.business.profile_rules import OwnCodeRule
from backend.features.attendance.dto.profile_dto import SaveMyProfileRequest, SaveMyProfileResponse
from backend.features.attendance.models.name_match import NameMatch
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository


class SaveMyProfileService(BaseService[SaveMyProfileRequest, SaveMyProfileResponse]):
    def __init__(
        self, profiles: EmployeeProfileManager | None = None, timesheets: TimesheetRepository | None = None
    ) -> None:
        self.profiles = profiles or EmployeeProfileManager()
        self.timesheets = timesheets or TimesheetRepository()

    def execute(self, request: SaveMyProfileRequest) -> SaveMyProfileResponse:
        code = clean_employee_code(request.employee_code)
        sheets = self.timesheets.of_employee(code)
        if not sheets and not request.accept_unknown:
            self.logger.info("Employee code %s is in no uploaded file: asking to confirm", code)
            return SaveMyProfileResponse(saved=False, employee_code=code, email=request.email)
        user = self.current_user
        is_admin = user is not None and user.is_admin  # administrators see everybody's data anyway
        if sheets and user is not None and not is_admin:
            OwnCodeRule().check(NameMatch(account_name=user.full_name, employee_name=sheets[-1].name))
        profile = self.profiles.save_own(code, request.email, verified=bool(sheets) and is_admin, correct=True)
        return SaveMyProfileResponse(
            saved=True, employee_code=profile.employee_code, email=profile.email,
            name=sheets[-1].name if sheets else "", team=team_label(sheets[-1].team) if sheets else "",
        )  # fmt: skip
