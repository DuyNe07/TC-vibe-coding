"""The employee behind a login account: employee code + e-mail address (``core__employee_profile``).

Kept in its own table, not on ``User``: during an update the old and the new version of the app share the database,
and the old one must keep reading and writing ``core__user``.

A user fills in their own profile once (``save_own``); afterwards only an administrator changes it (``save_for``, page
/admin), so nobody opens a colleague's data by typing another code. One code belongs to one account.
"""

import re

from pydantic import Field

from backend.core.access import User, UserRepository
from backend.core.base import BaseEntity, SqlRepository, exclusive_on
from backend.core.current_user import CurrentUser, get_current_user
from backend.core.exceptions import ConflictError, InvalidInputError, MailError, PermissionDeniedError
from backend.core.logger import get_logger
from backend.core.mail.smtp import clean_address

_CODE = re.compile(r"[0-9A-Z][0-9A-Z._-]{1,19}")
CODE_LENGTH = 5  # codes are written with leading zeros ("01456"); Excel and people drop them


class EmployeeProfile(BaseEntity):
    user_id: str  # the account (its username may be renamed)
    employee_code: str = Field(min_length=1, max_length=20)
    email: str = Field(min_length=3, max_length=200)
    verified: bool = False  # an app compared the name behind the code, or an administrator entered the code


class EmployeeProfileRepository(SqlRepository[EmployeeProfile]):
    table_name = "core__employee_profile"


def clean_employee_code(value: str) -> str:
    """``" 1456 "`` -> ``"01456"``; raises ``InvalidInputError`` when it cannot be an employee code."""
    code = value.strip().upper()
    if code.isdigit():
        code = code.zfill(CODE_LENGTH)
    if not _CODE.fullmatch(code):
        raise InvalidInputError("Mã nhân viên chỉ gồm chữ và số, ví dụ 01234.")
    return code


def _clean_email(value: str) -> str:
    try:
        return clean_address(value)
    except MailError as exc:
        raise InvalidInputError("Email chưa đúng, cần có dạng ten@congty.com.vn.") from exc


class EmployeeProfileManager:
    def __init__(self, profiles: EmployeeProfileRepository | None = None, users: UserRepository | None = None) -> None:
        self.profiles = profiles or EmployeeProfileRepository()
        self.users = users or UserRepository()
        self.logger = get_logger(__name__)

    def own(self) -> EmployeeProfile | None:
        """The profile of the logged-in user (never another user's: there is no parameter)."""
        user = self._account(get_current_user())
        return self.of_user(user.id) if user else None

    def of_user(self, user_id: str) -> EmployeeProfile | None:
        found = self.profiles.find_by(user_id=user_id)
        return found[0] if found else None

    def save_own(self, employee_code: str, email: str, *, verified: bool = False) -> EmployeeProfile:
        """First entry by the user themselves. ``verified``: the app knows the employee behind the code and the name
        fits; otherwise it has to compare the names before it shows anything about that employee."""
        user = self._account(get_current_user())
        if user is None:
            raise PermissionDeniedError("Hãy đăng nhập để lưu mã nhân viên của bạn.")
        with exclusive_on(EmployeeProfileRepository):
            if self.of_user(user.id) is not None:
                raise PermissionDeniedError("Tài khoản đã có mã nhân viên. Muốn đổi, hãy nhờ quản trị viên.")
            return self._save(user, employee_code, email, verified=verified)

    def save_for(self, user_id: str, employee_code: str, email: str) -> EmployeeProfile | None:
        """An administrator sets the profile of an account; both values empty = remove it (delete flag)."""
        actor = get_current_user()
        if actor is not None and not actor.is_admin:
            raise PermissionDeniedError("Only administrators change the employee code of an account.")
        user = self.users.get_or_raise(user_id)
        with exclusive_on(EmployeeProfileRepository):
            stored = self.of_user(user_id)
            if not employee_code.strip() and not email.strip():
                if stored is not None:
                    self.profiles.delete(stored.id)
                    self.logger.info("Employee profile of %s removed", user.username)
                return None
            return self._save(user, employee_code, email, verified=True)

    def _save(self, user: User, employee_code: str, email: str, *, verified: bool) -> EmployeeProfile:
        code, address = clean_employee_code(employee_code), _clean_email(email)
        for other in self.profiles.find_by(employee_code=code):
            # the profile of a deleted account does not block the code
            holder = self.users.get(other.user_id)
            if other.user_id != user.id and holder is not None:
                actor = get_current_user()
                if actor is None or actor.is_admin:  # only administrators learn who it is
                    locked = "" if holder.active else " (đã khoá)"
                    raise ConflictError(f"Mã nhân viên {code} đang gắn với tài khoản {holder.username}{locked}.")
                raise ConflictError(
                    f"Mã nhân viên {code} đã gắn với một tài khoản khác. Hãy kiểm tra lại mã, hoặc báo quản trị viên."
                )
        stored = self.of_user(user.id)
        values = {"employee_code": code, "email": address, "verified": verified}
        self.logger.info("Employee profile of %s saved: code %s", user.username, code)
        if stored is not None:
            return self.profiles.save(stored.model_copy(update=values))
        return self.profiles.save(EmployeeProfile(user_id=user.id, **values))

    def _account(self, current: CurrentUser | None) -> User | None:
        return self.users.by_username(current.username) if current else None
