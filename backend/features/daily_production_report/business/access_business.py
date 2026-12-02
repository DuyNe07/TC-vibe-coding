"""Who may do what: manifest roles APPROVER + one role per unit (replaces 4.1 / UC-20 / BR-60), BR-53, BR-62."""

from collections.abc import Collection

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.core.current_user import CurrentUser
from backend.features.daily_production_report.constants import APPROVER_ROLE, FEATURE_KEY, UNITS
from backend.features.daily_production_report.exceptions import ApproverRequiredError, UnknownUnitError
from backend.features.daily_production_report.models.enums import UnitCode
from backend.features.daily_production_report.models.user_access import UserAccess


class UnitAccessRule(BaseBusinessRule[UnitCode]):
    code = "BR-62"
    message = "Bạn không được nhập số cho đơn vị này."
    field = "unit_code"

    def __init__(self, access: UserAccess) -> None:
        self.access = access

    def is_satisfied_by(self, target: UnitCode) -> bool:
        return target in self.access.units


class AccessBusiness(BaseBusiness[UnitCode]):
    NO_UNIT_MESSAGE = "Bạn chưa được phân đơn vị nào. Liên hệ người phụ trách báo cáo."

    def access_of(self, username: str | None, roles: Collection[str], is_admin: bool) -> UserAccess:
        """No user (tests / system) or an administrator = APPROVER; APPROVER = every unit; else the unit roles held."""
        is_approver = username is None or is_admin or APPROVER_ROLE in roles
        units = tuple(unit.code for unit in UNITS if is_approver or unit.code.value in roles)
        return UserAccess(username=username or "", is_approver=is_approver, units=units)

    def access_from(self, user: CurrentUser | None) -> UserAccess:
        if user is None:
            return self.access_of(None, (), False)
        return self.access_of(user.username, user.roles_in(FEATURE_KEY), user.is_admin or user.all_apps)

    @staticmethod
    def unit_of(code: str | None) -> UnitCode:
        """A unit code typed by the page -> UnitCode (unknown -> error)."""
        try:
            return UnitCode(code or "")
        except ValueError as exc:
            raise UnknownUnitError() from exc

    def ensure_unit(self, access: UserAccess, unit_code: UnitCode) -> None:
        """BR-62: a reporter only opens / sends the units given to them; an approver every unit."""
        UnitAccessRule(access).check(unit_code)

    def ensure_approver(self, access: UserAccess) -> None:
        """Actions of the approver screens (Screens 2, 3, 5, 6) need the APPROVER role."""
        if not access.is_approver:
            raise ApproverRequiredError()
