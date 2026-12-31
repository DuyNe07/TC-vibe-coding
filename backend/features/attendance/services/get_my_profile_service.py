"""UC-04: does the logged-in user already have an employee code and an e-mail?"""

from backend.core.base import BaseService, EmptyRequest
from backend.core.mail import MailAccountManager
from backend.core.people import EmployeeDirectory
from backend.core.profile import EmployeeProfileManager
from backend.features.attendance.builders.employee_builder import employees_of
from backend.features.attendance.dto.profile_dto import MyProfileResponse
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository


class GetMyProfileService(BaseService[EmptyRequest, MyProfileResponse]):
    def __init__(self, profiles: EmployeeProfileManager | None = None) -> None:
        self.profiles = profiles or EmployeeProfileManager()

    def execute(self, request: EmptyRequest) -> MyProfileResponse:
        self._fill_directory()
        profile = self.profiles.own()
        if profile is not None:
            return MyProfileResponse(
                complete=True, can_correct=not self.profiles.is_identified(profile), employee_code=profile.employee_code, email=profile.email,
                suggested_email=profile.email,
            )  # fmt: skip
        self.logger.info("The user has no employee profile yet")
        mailbox = MailAccountManager().own()  # already entered in "Email của tôi": offered as the answer
        return MyProfileResponse(complete=False, suggested_email=mailbox.address if mailbox else "")

    def _fill_directory(self) -> None:
        """Files stored before the shared directory existed: their people are entered once, nobody uploads again."""
        directory = EmployeeDirectory()
        if not directory.list_all() and (stored := TimesheetRepository().by_employee()):
            directory.publish(employees_of(sorted(s, key=lambda x: x.period_key) for s in stored.values()))
