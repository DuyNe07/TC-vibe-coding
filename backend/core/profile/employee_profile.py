"""The employee behind a login account: employee code + e-mail address (``core__employee_profile``).

Kept in its own table, not on ``User``: during an update the old and the new version of the app share the database,
and the old one must keep reading and writing ``core__user``.

A user fills in their own profile once (``sign_up`` or ``save_own``); afterwards only an administrator changes it
(``save_for``, page /admin), so nobody opens a colleague's data by typing another code. A code that does
not identify them yet (e.g. mistyped at sign-up) can still be corrected by its user. One code belongs to one account.

An account is IDENTIFIED when the employee directory (``backend.core.people``) lists the code under the name of the
account. That is worked out on every read, never stored: a new HR file identifies the waiting accounts at once, and a
code HR gives to somebody else stops matching. A code an administrator entered (``verified``) counts as it is, until an
administrator changes it. Apps ask ``current_employee()``.
"""

import re
from dataclasses import dataclass
from enum import StrEnum

from pydantic import Field

from backend.core.access import BUILTIN_USERNAMES, User, UserRepository
from backend.core.base import BaseEntity, SqlRepository, exclusive_on
from backend.core.current_user import CurrentUser, get_current_user
from backend.core.exceptions import ConflictError, InvalidInputError, MailError, PermissionDeniedError
from backend.core.logger import get_logger
from backend.core.mail.smtp import clean_address
from backend.core.people import Employee, EmployeeDirectory, same_person

_CODE = re.compile(r"[0-9A-Z][0-9A-Z._-]{1,19}")
CODE_LENGTH = 5  # codes are written with leading zeros ("01456"); Excel and people drop them


class EmployeeProfile(BaseEntity):
    user_id: str  # the account (its username may be renamed)
    employee_code: str = Field(min_length=1, max_length=20)
    email: str = Field(min_length=3, max_length=200)
    verified: bool = False  # an administrator entered the code: their word counts more than the names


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


def clean_email(value: str) -> str:
    try:
        return clean_address(value)
    except MailError as exc:
        raise InvalidInputError("Email chưa đúng, cần có dạng ten@congty.com.vn.") from exc


class AccountStatus(StrEnum):
    IDENTIFIED = "Đã xác định"
    OTHER_NAME = "Khác tên"
    NOT_LISTED = "Chưa có trong danh sách"
    NO_CODE = "Chưa có mã"
    NO_ACCOUNT = "Chưa đăng ký"


@dataclass(frozen=True)
class Person:
    """An account and / or the employee behind it."""

    status: AccountStatus
    user: User | None = None
    profile: EmployeeProfile | None = None
    employee: Employee | None = None  # with an account: only when it is identified


def current_employee() -> Employee | None:
    """The logged-in user as an employee (code, name, unit) for the rules of any app; None = not identified (yet).
    The name and the code are what the user typed at sign-up: show them their own things with it, never open somebody
    else's data or give a role because of the unit it names."""
    manager = EmployeeProfileManager()
    profile = manager.own()
    return manager.employee_of(profile) if profile else None


class EmployeeProfileManager:
    def __init__(
        self, profiles: EmployeeProfileRepository | None = None, users: UserRepository | None = None,
        directory: EmployeeDirectory | None = None,
    ) -> None:  # fmt: skip
        self.profiles = profiles or EmployeeProfileRepository()
        self.users = users or UserRepository()
        self.directory = directory or EmployeeDirectory()
        self.logger = get_logger(__name__)

    def own(self) -> EmployeeProfile | None:
        """The profile of the logged-in user (never another user's: there is no parameter)."""
        user = self._account(get_current_user())
        return self.of_user(user.id) if user else None

    def of_user(self, user_id: str) -> EmployeeProfile | None:
        found = self.profiles.find_by(user_id=user_id)
        return found[0] if found else None

    def status_of(self, user: User, profile: EmployeeProfile | None) -> AccountStatus:
        if profile is None:
            return AccountStatus.NO_CODE
        if profile.verified:
            return AccountStatus.IDENTIFIED
        employee = self.directory.get(profile.employee_code)
        if employee is None or not employee.name:
            return AccountStatus.NOT_LISTED
        same = same_person(user.full_name, employee.name)
        return AccountStatus.IDENTIFIED if same else AccountStatus.OTHER_NAME

    def is_identified(self, profile: EmployeeProfile) -> bool:
        user = self.users.get(profile.user_id)
        return user is not None and self.status_of(user, profile) == AccountStatus.IDENTIFIED

    def employee_of(self, profile: EmployeeProfile) -> Employee | None:
        return self.directory.get(profile.employee_code) if self.is_identified(profile) else None

    def everybody(self) -> list[Person]:
        """Every account except the built-in ones, then the employees without an account (administrators only)."""
        actor = get_current_user()
        if actor is not None and not actor.is_admin:
            raise PermissionDeniedError("Only administrators see the accounts of everybody.")
        by_user = {p.user_id: p for p in self.profiles.list_all()}
        people = []
        for user in sorted(self.users.list_all(), key=lambda u: u.username.lower()):
            if user.username not in BUILTIN_USERNAMES:
                profile = by_user.get(user.id)
                status = self.status_of(user, profile)
                known = profile is not None and status == AccountStatus.IDENTIFIED
                employee = self.directory.get(profile.employee_code) if profile and known else None
                people.append(Person(status, user, profile, employee))
        taken = {p.employee.employee_code for p in people if p.employee}
        people += [
            Person(AccountStatus.NO_ACCOUNT, employee=e)
            for e in self.directory.list_all()
            if e.employee_code not in taken
        ]
        return people

    def save_own(
        self, employee_code: str, email: str, *, verified: bool = False, correct: bool = False
    ) -> EmployeeProfile:
        """First entry by the user themselves. ``correct``: replace a code that does not identify them. ``verified``:
        only when the user is an administrator, whose word is enough."""
        user = self._account(get_current_user())
        if user is None:
            raise PermissionDeniedError("Hãy đăng nhập để lưu mã nhân viên của bạn.")
        with exclusive_on(UserRepository, EmployeeProfileRepository):  # the holder of a code is read fresh too
            stored = self.of_user(user.id)
            if stored is not None and not (correct and not self.is_identified(stored)):
                raise PermissionDeniedError("Tài khoản đã có mã nhân viên. Muốn đổi, hãy nhờ quản trị viên.")
            return self._save(user, employee_code, email, verified=verified)

    def save_for(self, user_id: str, employee_code: str, email: str) -> EmployeeProfile | None:
        """An administrator sets the profile of an account; both values empty = remove it (delete flag)."""
        actor = get_current_user()
        if actor is not None and not actor.is_admin:
            raise PermissionDeniedError("Only administrators change the employee code of an account.")
        user = self.users.get_or_raise(user_id)
        with exclusive_on(UserRepository, EmployeeProfileRepository):  # the holder of a code is read fresh too
            stored = self.of_user(user_id)
            if not employee_code.strip() and not email.strip():
                if stored is not None:
                    self.profiles.delete(stored.id)
                    self.logger.info("Employee profile of %s removed", user.username)
                return None
            # the same code again (only the address was corrected) confirms nothing about the code
            same = stored is not None and stored.employee_code == clean_employee_code(employee_code)
            return self._save(user, employee_code, email, verified=stored.verified if stored and same else True)

    def _save(self, user: User, employee_code: str, email: str, *, verified: bool) -> EmployeeProfile:
        code, address = clean_employee_code(employee_code), clean_email(email)
        self.refuse_taken_code(code, user)
        stored = self.of_user(user.id)
        values = {"employee_code": code, "email": address, "verified": verified}
        self.logger.info("Employee profile of %s saved: code %s", user.username, code)
        if stored is not None:
            return self.profiles.save(stored.model_copy(update=values))
        return self.profiles.save(EmployeeProfile(user_id=user.id, **values))

    def refuse_taken_code(self, code: str, user: User, *, signing_up: bool = False) -> None:
        listed = self.directory.get(code)
        is_owner = listed is not None and same_person(user.full_name, listed.name)
        for other in self.profiles.find_by(employee_code=code):
            # the profile of a deleted account does not block the code
            holder = self.users.get(other.user_id)
            if other.user_id == user.id or holder is None:
                continue
            if is_owner and self.status_of(holder, other) == AccountStatus.OTHER_NAME:
                continue  # a claim the HR file proved wrong never keeps the real employee out
            actor = get_current_user()
            if not signing_up and (actor is None or actor.is_admin):  # only administrators learn who it is
                locked = "" if holder.active else " (đã khoá)"
                raise ConflictError(f"Mã nhân viên {code} đang gắn với tài khoản {holder.username}{locked}.")
            raise ConflictError(
                f"Mã nhân viên {code} đã gắn với một tài khoản khác. Hãy kiểm tra lại mã, hoặc báo quản trị viên."
            )

    def _account(self, current: CurrentUser | None) -> User | None:
        return self.users.by_username(current.username) if current else None
