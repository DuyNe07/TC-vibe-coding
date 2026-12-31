"""Sign-up on the login screen: an ordinary account, checked as a whole, logged in at once."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from backend.core.access import AccessManager, User, UserRepository
from backend.core.config import get_settings
from backend.core.current_user import CurrentUser, page_permission, set_current_user
from backend.core.exceptions import AppError, ConflictError, InvalidInputError, PermissionDeniedError
from backend.core.profile import EmployeeProfileManager, EmployeeProfileRepository, sign_up, username_from

APP = str(Path(__file__).resolve().parents[2] / "frontend" / "app.py")
GOOD = ("Nguyễn Văn An", "1234", "An.NV@thanhcong.com.vn", "matkhau")


@pytest.fixture(autouse=True)
def _nobody():
    yield
    set_current_user(None)


def test_the_account_is_ordinary_and_linked_to_the_employee() -> None:
    assert sign_up(*GOOD) == "an.nv"
    user = UserRepository().by_username("an.nv")
    assert (user.full_name, user.is_admin, user.group_ids, user.permissions) == ("Nguyễn Văn An", False, [], [])
    profile = EmployeeProfileManager().of_user(user.id)
    assert (profile.employee_code, profile.email, profile.verified) == ("01234", "an.nv@thanhcong.com.vn", False)
    assert AccessManager().authenticate("an.nv", "matkhau") is not None


@pytest.mark.parametrize(
    "wrong",
    [
        ("An", *GOOD[1:]),
        (GOOD[0], "a b", *GOOD[2:]),
        (*GOOD[:2], "an.nv@gmail.com", GOOD[3]),
        (*GOOD[:2], "an.nv@thanhcong.com.vn.evil.com", GOOD[3]),
        (*GOOD[:2], "u-admin@thanhcong.com.vn", GOOD[3]),
        (*GOOD[:2], "U-Master@thanhcong.com.vn", GOOD[3]),
        (*GOOD[:2], "", GOOD[3]),
        (*GOOD[:3], "12345"),
    ],
)
def test_wrong_input_creates_nothing(wrong: tuple[str, str, str, str]) -> None:
    with pytest.raises(InvalidInputError):
        sign_up(*wrong)
    assert UserRepository().list_all() == [] and EmployeeProfileRepository().list_all() == []


def test_nobody_takes_over_an_account_an_address_or_a_code() -> None:
    old = UserRepository().add(User(username="An.NV", full_name="Người Cũ", password_hash="x"))
    with pytest.raises(ConflictError):
        sign_up(*GOOD)
    assert UserRepository().get(old.id).password_hash == "x"
    UserRepository().delete(old.id)
    with pytest.raises(PermissionDeniedError):  # an administrator removed it: it does not come back by itself
        sign_up(*GOOD)
    sign_up("Trần Thị Bình", "5678", "binh@thanhcong.com.vn", "matkhau")
    with pytest.raises(ConflictError) as refused:
        sign_up("Lê Văn Cường", "5678", "cuong@thanhcong.com.vn", "matkhau")
    assert "binh" not in refused.value.message, "a stranger does not learn who holds the code"
    assert UserRepository().by_username("cuong") is None, "all or nothing"


def test_a_name_given_up_by_a_rename_is_not_up_for_grabs() -> None:
    """The mailbox, sessions and jobs of the first owner are stored under the old name."""
    access = AccessManager()
    old = access.save_user(User(username="an.nv", full_name="Nguyễn Văn An"), "x")
    access.save_user(old.model_copy(update={"username": "an.old"}))
    assert [u.username for u in access.list_users()] == ["an.old"]
    with pytest.raises(PermissionDeniedError):
        sign_up(*GOOD)
    access.save_user(access.users.by_username("an.old").model_copy(update={"username": "an.nv"}))  # back again
    assert access.users.by_username("an.nv").id == old.id


def test_an_address_typed_by_somebody_else_does_not_lock_its_owner_out() -> None:
    sign_up("Trần Thị Ba", "5678", "ba@thanhcong.com.vn", "matkhau")
    set_current_user(CurrentUser("ba"))
    EmployeeProfileManager().save_own("5678", GOOD[2], correct=True)
    set_current_user(None)
    assert sign_up(*GOOD) == "an.nv"
    gone = UserRepository().add(User(username="hoa01"))
    EmployeeProfileManager().save_for(gone.id, "7777", "hoa@thanhcong.com.vn")
    UserRepository().delete(gone.id)
    with pytest.raises(PermissionDeniedError):
        sign_up("Lê Thị Hoa", "8888", "hoa@thanhcong.com.vn", "matkhau")


def test_sign_up_can_be_switched_off(monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "signup_email_domains", "")
    with pytest.raises(PermissionDeniedError):
        sign_up(*GOOD)
    monkeypatch.setattr(get_settings(), "signup_email_domains", "abc.vn, @Congty.com.vn")
    assert username_from("Lan@congty.com.vn") == username_from("lan@abc.vn") == "lan"


def test_a_code_nobody_confirmed_can_be_corrected_by_its_user_only_then() -> None:
    sign_up(*GOOD)
    set_current_user(CurrentUser("an.nv"))
    manager = EmployeeProfileManager()
    with pytest.raises(PermissionDeniedError):
        manager.save_own("4321", GOOD[2])
    assert manager.save_own("4321", GOOD[2], verified=True, correct=True).employee_code == "04321"
    with pytest.raises(PermissionDeniedError):
        manager.save_own("1111", GOOD[2], correct=True)


def _open_sign_up() -> AppTest:
    app = AppTest.from_file(APP, default_timeout=60)
    app.session_state["tc-login-tabs"] = "Đăng ký"
    return app.run()


def test_the_screen_shows_the_user_name_and_logs_in_at_once() -> None:
    from backend.features.attendance import AttendanceController

    key = AttendanceController.feature_key()
    AccessManager().set_rights_in_app(key, {}, {}, everyone={page_permission(key, "")})
    AccessManager().set_rights_in_app("so_tasks", {}, {}, everyone={page_permission("so_tasks", "")})
    app = _open_sign_up()
    labels = {t.label: t for t in app.text_input}
    assert list(labels) == ["Họ và tên", "Mã nhân viên", "Email công ty", "Tên đăng nhập", "Mật khẩu"]
    labels["Họ và tên"].input(GOOD[0])
    labels["Mã nhân viên"].input(GOOD[1])
    labels["Email công ty"].input(GOOD[2]).run()
    assert next(t for t in app.text_input if t.label == "Tên đăng nhập").value == "an.nv"
    next(t for t in app.text_input if t.label == "Mật khẩu").input(GOOD[3])
    next(b for b in app.button if b.label == "Đăng ký").click().run()
    assert not app.exception and not app.error, [e.value for e in [*app.exception, *app.error]]
    assert app.session_state["_tc_username"] == "an.nv"
    assert any("Chấm công của tôi" in t.value for t in app.title), (
        "straight into the app that says start_here, also with several apps"
    )


def test_a_refused_sign_up_says_why_and_stays() -> None:
    app = _open_sign_up()
    next(b for b in app.button if b.label == "Đăng ký").click().run()
    assert app.error and "_tc_username" not in app.session_state
    with pytest.raises(AppError):
        sign_up("", "", "", "")
