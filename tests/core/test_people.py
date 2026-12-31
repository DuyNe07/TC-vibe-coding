"""The employee directory identifies login accounts; administrators make an app public or private."""

from datetime import date, timedelta

import pytest
from streamlit.testing.v1 import AppTest

from backend.core import migrate
from backend.core.access import AccessManager, User, UserRepository
from backend.core.current_user import CurrentUser, page_permission, set_current_user
from backend.core.exceptions import ConflictError, InvalidInputError, PermissionDeniedError
from backend.core.people import Employee, EmployeeDirectory
from backend.core.profile import AccountStatus, EmployeeProfileManager, current_employee, sign_up
from frontend.core.people_tab import working_codes

TODAY = date(2026, 12, 31)


@pytest.fixture(autouse=True)
def _nobody():
    yield
    set_current_user(None)


def listed(code: str, name: str, *team: str, seen_on: date = TODAY) -> Employee:
    return Employee(employee_code=code, name=name, team=list(team), seen_on=seen_on)


def statuses() -> dict[str, AccountStatus]:
    return {
        p.user.username if p.user else p.employee.employee_code: p.status for p in EmployeeProfileManager().everybody()
    }


def test_a_listed_employee_is_identified_the_moment_they_sign_up() -> None:
    EmployeeDirectory().publish([listed("01234", "NGUYỄN VĂN AN", "Phòng Thử", "Nhóm A")])
    assert statuses() == {"01234": AccountStatus.NO_ACCOUNT}
    username = sign_up("Nguyễn Văn An", "1234", "an@thanhcong.com.vn", "matkhau")
    assert statuses() == {username: AccountStatus.IDENTIFIED}
    assert current_employee() is None, "nobody is logged in"
    set_current_user(CurrentUser(username))
    assert (current_employee().employee_code, current_employee().unit) == ("01234", "Phòng Thử › Nhóm A")
    with pytest.raises(PermissionDeniedError):  # identified: the code is theirs, no second choice
        EmployeeProfileManager().save_own("5678", "an@thanhcong.com.vn", correct=True)


def test_a_code_listed_under_another_name_is_refused_and_creates_nothing() -> None:
    EmployeeDirectory().publish([listed("01234", "Trần Thị Bình")])
    with pytest.raises(InvalidInputError) as refused:
        sign_up("Nguyễn Văn An", "1234", "an@thanhcong.com.vn", "matkhau")
    assert "Bình" not in refused.value.message, "the login screen never tells whose code it is"
    assert UserRepository().list_all() == []


def test_the_next_hr_file_identifies_the_accounts_that_were_waiting() -> None:
    sign_up("Nguyễn Văn An", "1234", "an@thanhcong.com.vn", "matkhau")
    sign_up("Lê Văn Sai", "5678", "sai@thanhcong.com.vn", "matkhau")
    UserRepository().add(User(username="khongma", full_name="Không Mã"))
    assert set(statuses().values()) == {AccountStatus.NOT_LISTED, AccountStatus.NO_CODE}
    EmployeeDirectory().publish([listed("01234", "Nguyễn Văn An"), listed("05678", "Trần Thị Bình")])
    assert statuses() == {
        "an": AccountStatus.IDENTIFIED, "sai": AccountStatus.OTHER_NAME, "khongma": AccountStatus.NO_CODE,
        "05678": AccountStatus.NO_ACCOUNT,
    }  # fmt: skip
    set_current_user(CurrentUser("sai"))
    assert current_employee() is None, "a claimed code gives nothing of its owner"


def test_a_wrong_claim_neither_becomes_true_nor_keeps_the_owner_out() -> None:
    wrong = sign_up("Lê Văn Sai", "5678", "sai@thanhcong.com.vn", "matkhau")
    EmployeeDirectory().publish([listed("05678", "Trần Thị Bình")])
    manager = EmployeeProfileManager()
    account = UserRepository().by_username(wrong)
    manager.save_for(account.id, "5678", "saivan@thanhcong.com.vn")  # an administrator corrects the address only
    assert statuses()[wrong] == AccountStatus.OTHER_NAME
    owner = sign_up("Trần Thị Bình", "5678", "binh@thanhcong.com.vn", "matkhau")
    assert statuses() == {wrong: AccountStatus.OTHER_NAME, owner: AccountStatus.IDENTIFIED}
    with pytest.raises(ConflictError):
        manager.save_for(account.id, "5678", "sai@thanhcong.com.vn")


def test_a_code_given_to_somebody_else_stops_matching() -> None:
    username = sign_up("Nguyễn Văn An", "1234", "an@thanhcong.com.vn", "matkhau")
    EmployeeDirectory().publish([listed("01234", "Nguyễn Văn An (TV)")])
    assert statuses() == {username: AccountStatus.IDENTIFIED}, "a remark is no part of the name"
    EmployeeDirectory().publish([listed("01234", "Hoàng Thị Mới", seen_on=TODAY + timedelta(days=90))])
    assert statuses()[username] == AccountStatus.OTHER_NAME


def test_only_administrators_see_everybody() -> None:
    set_current_user(CurrentUser("an"))
    with pytest.raises(PermissionDeniedError):
        EmployeeProfileManager().everybody()


def test_an_older_file_changes_nothing_and_an_empty_unit_keeps_the_known_one() -> None:
    directory = EmployeeDirectory()
    assert directory.publish([listed("01234", "Nguyễn Văn An", "Phòng Mới")]) == 1
    assert directory.publish([listed("01234", "Nguyễn Văn An", "Phòng Cũ", seen_on=TODAY - timedelta(days=30))]) == 0
    assert directory.publish([listed("01234", "Nguyễn Văn An", seen_on=TODAY + timedelta(days=1))]) == 1
    assert [e.team for e in directory.list_all()] == [["Phòng Mới"]]


def test_who_left_long_ago_is_not_expected_to_sign_up() -> None:
    EmployeeDirectory().publish(
        [listed("00001", "Còn Làm"), listed("00002", "Đã Nghỉ", seen_on=TODAY - timedelta(days=90))]
    )
    assert working_codes(EmployeeProfileManager().everybody()) == {"00001"}


def test_the_table_has_its_own_migration_chain() -> None:
    assert "core_people: trống -> 0001" in migrate.upgrade() and migrate.pending() == {}


def test_a_public_app_opens_for_new_accounts_without_its_private_screen() -> None:
    def rights_page() -> None:
        from backend.core.access import AccessManager
        from backend.core.current_user import set_current_user
        from frontend.core.admin_page import AdminPage
        from frontend.core.registry import FeatureRegistry
        from frontend.core.router import Router, set_current_router
        from frontend.home.home_page import HomePage

        user = AccessManager().refresh("u-admin")
        set_current_user(user)
        set_current_router(Router(FeatureRegistry.discover(), HomePage(), user))
        AdminPage().run()

    access = AccessManager()
    access.ensure_admin()
    page = AppTest.from_function(rights_page, default_timeout=60).run()

    def save() -> None:
        next(b for b in page.button if b.label.startswith("Lưu quyền")).click().run()
        assert not page.exception

    def scope(value: str) -> None:
        next(b for b in page.button_group if b.key.endswith(".scope")).set_value(value).run()

    page.button_group[0].set_value("attendance").run()
    scope("Công khai")
    offered = next(b for b in page.button_group if b.label == "Màn hình ai cũng mở được")
    shown = ["Chấm công của tôi", "Wrapped đi làm 2026", "Dữ liệu chấm công"]
    assert offered.options == shown, "the import screen is private: not offered"
    save()
    assert access.everyone_rights() == {page_permission("attendance", "")}, "the administrator adds the others"
    assert access.public_apps() == {"attendance"}
    set_current_user(None)
    access.save_user(User(username="moi"), "x")
    assert access.refresh("moi").can_open_page("attendance", "")

    scope("Riêng tư")
    save()
    assert access.public_apps() == frozenset() and not access.refresh("moi").can_open_feature("attendance")
