"""Pages opened for every account: they reach new accounts, open the page only, and never make anybody a manager."""

import pytest
from streamlit.testing.v1 import AppTest

from backend.core.access import EVERYONE_ID, MASTER_USERNAME, AccessManager, User, UserGroup, hash_password
from backend.core.base import BaseController, EmptyRequest
from backend.core.current_user import get_current_user, page_permission, role_permission, set_current_user
from backend.core.exceptions import ConflictError, InvalidInputError, PermissionDeniedError
from backend.core.gateway import Gateway, PermissionMiddleware

APP = "attendance"
MINE, IMPORT = page_permission(APP, ""), page_permission(APP, "import")


@pytest.fixture
def access():
    manager = AccessManager()
    manager.ensure_admin()
    yield manager
    set_current_user(None)


def test_every_account_opens_the_page_also_one_created_later(access) -> None:
    access.save_user(User(username="cu"), "x")
    assert access.set_rights_in_app(APP, {}, {}, everyone={MINE}) == 1
    access.save_user(User(username="moi"), "x")
    for name in ("cu", "moi"):
        user = access.refresh(name)
        assert user.can_open_feature(APP) and user.can_open_page(APP, "") and not user.can_open_page(APP, "import")
        assert not user.can_open_feature("other") and user.group_ids == frozenset()
    access.set_rights_in_app(APP, {}, {})
    assert access.refresh("moi").can_open_page(APP, ""), "not mentioned: kept"
    access.set_rights_in_app("other", {}, {}, everyone={page_permission("other", "")})
    assert access.everyone_rights() == {MINE, page_permission("other", "")}, "one app at a time"
    access.set_rights_in_app(APP, {}, {}, everyone=set())
    assert not access.refresh("moi").can_open_feature(APP)


def test_only_single_pages_are_opened_for_everyone(access) -> None:
    for wrong in (APP, role_permission(APP, "HR"), page_permission("other", "")):
        with pytest.raises(InvalidInputError):
            access.set_rights_in_app(APP, {}, {}, everyone={wrong})
    assert access.everyone_rights() == frozenset()


def test_the_reserved_row_is_no_group(access) -> None:
    access.set_rights_in_app(APP, {}, {}, everyone={MINE})
    assert access.list_groups() == []
    for change in (
        lambda: access.delete_group(EVERYONE_ID),
        lambda: access.save_group(UserGroup(id=EVERYONE_ID, name="x")),
        lambda: access.set_group_members(EVERYONE_ID, set()),
    ):
        with pytest.raises(ConflictError):
            change()


def test_a_scoped_administrator_opens_the_page_but_does_not_manage_the_app(access) -> None:
    access.users.add(User(username=MASTER_USERNAME, is_admin=True, password_hash=hash_password("m")))
    access.set_rights_in_app(APP, {}, {}, everyone={MINE})
    admin = access.refresh("u-admin")
    assert admin.admin_scoped and admin.can_open_page(APP, "") and not admin.can_manage_feature(APP)
    assert not admin.can_open_page(APP, "import")
    set_current_user(admin)
    with pytest.raises(PermissionDeniedError):
        access.set_rights_in_app(APP, {}, {}, everyone={MINE, IMPORT})
    assert access.refresh(MASTER_USERNAME).can_manage_feature(APP)


def test_an_ordinary_account_opens_nothing_for_others(access) -> None:
    access.save_user(User(username="thu", permissions=[APP]), "x")
    user = access.refresh("thu")
    assert not user.can_manage_feature(APP)
    set_current_user(user)
    with pytest.raises(PermissionDeniedError):
        access.set_rights_in_app(APP, {}, {}, everyone={MINE})


class WhoController(BaseController):
    def who(self, request: EmptyRequest):
        return get_current_user()

    @classmethod
    def feature_key(cls) -> str:
        return APP


def test_inside_an_app_they_do_not_manage_an_administrator_is_an_ordinary_user(access) -> None:
    access.users.add(User(username=MASTER_USERNAME, is_admin=True, password_hash=hash_password("m")))
    access.set_rights_in_app(APP, {}, {}, everyone={MINE})
    gateway = Gateway()
    gateway.use(PermissionMiddleware())
    admin = access.refresh("u-admin")
    set_current_user(admin)
    assert not gateway.open(WhoController).who(EmptyRequest()).is_admin, "features let is_admin do everything"
    assert get_current_user() is admin, "only for the length of the call"
    set_current_user(access.refresh(MASTER_USERNAME))
    assert gateway.open(WhoController).who(EmptyRequest()).is_admin
    set_current_user(None)
    access.set_rights_in_app(APP, {access.users.by_username("u-admin").id: {MINE}}, {})
    set_current_user(access.refresh("u-admin"))
    assert gateway.open(WhoController).who(EmptyRequest()).is_admin, "the master gave them the app"


def test_membership_of_the_reserved_row_gives_nothing(access) -> None:
    """An older app version lists the row as a group and may put accounts in it."""
    access.users.add(User(username=MASTER_USERNAME, is_admin=True, password_hash=hash_password("m")))
    access.set_rights_in_app(APP, {}, {}, everyone={MINE})
    row = access.users.by_username("u-admin")
    access.users.update(row.model_copy(update={"group_ids": [EVERYONE_ID]}))
    admin = access.refresh("u-admin")
    assert not admin.can_manage_feature(APP) and admin.group_ids == frozenset()


def test_an_untouched_save_keeps_what_another_administrator_opened(access) -> None:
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

    mine = AppTest.from_function(rights_page, default_timeout=60).run()
    app = mine.button_group[0].value
    app = app[0] if isinstance(app, list) else app
    page = page_permission(app, "")
    access.set_rights_in_app(app, {}, {}, everyone={page})  # another administrator, meanwhile
    next(b for b in mine.button if b.label.startswith("Lưu quyền")).click().run()
    assert not mine.exception
    assert access.everyone_rights() == {page}
