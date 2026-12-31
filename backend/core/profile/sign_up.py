"""Sign-up on the login screen: an employee makes their own ordinary account (no group, no right, never an administrator).

What the account opens is what administrators opened for everyone on /admin. The e-mail address is NOT proven by a mail,
so an address, a code or a name typed here is only a claim: a code the employee directory lists under another name is
refused, a code it does not list yet is identified by the next HR file (``employee_profile.py``).
"""

import re

from backend.core.access import BUILTIN_USERNAMES, User, UserRepository, hash_password
from backend.core.base import exclusive_on
from backend.core.config import get_settings
from backend.core.exceptions import ConflictError, InvalidInputError, PermissionDeniedError
from backend.core.logger import get_logger
from backend.core.mail.accounts import MailAccountKind, MailAccountRepository
from backend.core.people import same_person
from backend.core.profile.employee_profile import (
    EmployeeProfile,
    EmployeeProfileManager,
    EmployeeProfileRepository,
    clean_email,
    clean_employee_code,
)

MIN_PASSWORD = 6
_USERNAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,49}")


def signup_domains() -> list[str]:
    """Company domains that may sign up; [] = sign-up is off."""
    return [d.strip().lower().lstrip("@") for d in get_settings().signup_email_domains.split(",") if d.strip()]


def username_from(email: str) -> str:
    """``"DuyLVD@congty.com.vn"`` -> ``"duylvd"``; raises ``InvalidInputError`` for an address outside the company."""
    name, _, domain = clean_email(email).partition("@")
    domains = signup_domains()
    if domain not in domains:
        raise InvalidInputError(f"Hãy dùng email công ty, đuôi @{' hoặc @'.join(domains)}.")
    if not _USERNAME.fullmatch(name) or name in BUILTIN_USERNAMES:
        raise InvalidInputError("Không tạo được tên đăng nhập từ email này. Hãy nhờ quản trị viên tạo tài khoản.")
    return name


def sign_up(full_name: str, employee_code: str, email: str, password: str) -> str:
    """Create the account and its employee profile; returns the username. All or nothing: everything is checked first."""
    if not signup_domains():
        raise PermissionDeniedError("Ứng dụng không mở đăng ký. Hãy nhờ quản trị viên tạo tài khoản.")
    name = " ".join(full_name.split())
    if len(name.split()) < 2 or len(name) > 100:
        raise InvalidInputError("Điền đủ họ và tên như trong bảng chấm công, ví dụ Nguyễn Văn An.")
    code, username, address = clean_employee_code(employee_code), username_from(email), clean_email(email)
    if len(password) < MIN_PASSWORD:
        raise InvalidInputError(f"Mật khẩu cần ít nhất {MIN_PASSWORD} ký tự.")
    hashed = hash_password(password)  # slow on purpose: outside the lock
    users, profiles = UserRepository(), EmployeeProfileManager()
    with exclusive_on(UserRepository, EmployeeProfileRepository):
        if users.by_username(username) is not None:
            raise ConflictError("Email này đã có tài khoản. Hãy đăng nhập; quên mật khẩu thì nhờ quản trị viên.")
        # removed or renamed by an administrator: neither the name nor the address comes back by itself. The profile of a
        # live account does not count, its user may have typed this address by mistake (the code tells the same person)
        gone = any(u.username.lower() == username for u in users.list_deleted())
        if gone or any(users.get(p.user_id) is None for p in profiles.profiles.find_by(email=address)):
            raise PermissionDeniedError("Email này từng có tài khoản, nay đã đóng. Hãy nhờ quản trị viên mở lại.")
        if MailAccountRepository().find_by(kind=MailAccountKind.USER, owner=username):  # renamed before names were kept
            raise PermissionDeniedError("Tên đăng nhập này đã được dùng. Hãy nhờ quản trị viên tạo tài khoản.")
        user = User(username=username, full_name=name, password_hash=hashed)
        profiles.refuse_taken_code(code, user, signing_up=True)
        employee = profiles.directory.get(code)
        if employee is not None and employee.name and not same_person(name, employee.name):
            raise InvalidInputError(
                "Mã nhân viên và họ tên không khớp với danh sách nhân sự. Hãy điền đúng mã và đủ họ tên trên bảng "
                "chấm công, hoặc báo quản trị viên."
            )
        profile = EmployeeProfile(user_id=user.id, employee_code=code, email=address)
        users.add(user)
        profiles.profiles.add(profile)
    get_logger(__name__).info("User %s signed up with employee code %s", username, code)
    return username
