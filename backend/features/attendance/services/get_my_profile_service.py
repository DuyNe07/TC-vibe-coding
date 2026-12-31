"""UC-04: does the logged-in user already have an employee code and an e-mail?"""

from backend.core.base import BaseService, EmptyRequest
from backend.core.mail import MailAccountManager
from backend.core.profile import EmployeeProfileManager
from backend.features.attendance.dto.profile_dto import MyProfileResponse


class GetMyProfileService(BaseService[EmptyRequest, MyProfileResponse]):
    def __init__(self, profiles: EmployeeProfileManager | None = None) -> None:
        self.profiles = profiles or EmployeeProfileManager()

    def execute(self, request: EmptyRequest) -> MyProfileResponse:
        profile = self.profiles.own()
        if profile is not None:
            return MyProfileResponse(complete=True, employee_code=profile.employee_code, email=profile.email)
        self.logger.info("The user has no employee profile yet")
        mailbox = MailAccountManager().own()  # already entered in "Email của tôi": offered as the answer
        return MyProfileResponse(complete=False, suggested_email=mailbox.address if mailbox else "")
