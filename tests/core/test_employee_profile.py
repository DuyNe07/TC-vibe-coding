"""Employee code + e-mail of an account (backend/core/profile)."""

import pytest

from backend.core import migrate
from backend.core.access import User, UserRepository
from backend.core.current_user import CurrentUser, set_current_user
from backend.core.exceptions import ConflictError, InvalidInputError, PermissionDeniedError
from backend.core.profile import EmployeeProfileManager, clean_employee_code


@pytest.fixture(autouse=True)
def _nobody():
    yield
    set_current_user(None)


def _user(name: str) -> User:
    return UserRepository().add(User(username=name))


def test_codes_keep_their_leading_zeros() -> None:
    assert clean_employee_code(" 1456 ") == "01456"
    assert clean_employee_code("tc-12") == "TC-12"
    for wrong in ("", "a b", "x" * 30):
        with pytest.raises(InvalidInputError):
            clean_employee_code(wrong)


def test_a_user_enters_it_once_and_an_administrator_changes_it() -> None:
    manager, user = EmployeeProfileManager(), _user("an")
    assert manager.own() is None, "nobody logged in"
    set_current_user(CurrentUser("an"))
    with pytest.raises(InvalidInputError):
        manager.save_own("01234", "not an address")
    assert manager.save_own("1234", " An@Congty.vn ").email == "an@congty.vn"
    with pytest.raises(PermissionDeniedError):
        manager.save_own("5678", "an@congty.vn")
    with pytest.raises(PermissionDeniedError):
        manager.save_for(user.id, "5678", "an@congty.vn")
    set_current_user(CurrentUser("boss", is_admin=True))
    assert manager.save_for(user.id, "5678", "an@congty.vn").employee_code == "05678"
    assert manager.save_for(user.id, "", "") is None
    assert manager.of_user(user.id) is None


def test_one_code_belongs_to_one_live_account() -> None:
    manager, first, second = EmployeeProfileManager(), _user("an"), _user("binh")
    manager.save_for(first.id, "1234", "an@congty.vn")
    with pytest.raises(ConflictError):
        manager.save_for(second.id, "01234", "binh@congty.vn")
    UserRepository().delete(first.id)
    assert manager.save_for(second.id, "01234", "binh@congty.vn").user_id == second.id


def test_the_table_has_its_own_migration_chain() -> None:
    assert "core_profile: trống -> 0001" in migrate.upgrade() and migrate.pending() == {}
