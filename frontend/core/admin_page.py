"""Admin page (/admin, administrators only, typed by hand).

Tab 1 - rights per app: public (every account opens it) or private, then tick which further screens each user / group may
open (one grid like an Excel sheet).
Tab 2 - accounts, tab 3 - groups: a list on the left (one click opens it), the details on the right.
Tab 4 - the mailbox each app sends e-mail from (frontend/core/mail_settings.py).
Tab 5 - the scheduled jobs of each app: on / off, last run, run now (frontend/core/job_settings.py).
Tab 6 - employees and their accounts (frontend/core/people_tab.py).
Effective rights of a user = personal rights + rights of all their groups + the screens of public apps.
Administrators open everything until a master account exists; then the master ticks the apps of each administrator and only the master manages them.
"""

from collections.abc import Callable, Sequence
from typing import Any

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from backend.core.access import BUILTIN_USERNAMES, AccessManager, User, UserGroup
from backend.core.current_user import CurrentUser, in_app, page_permission, role_permission
from backend.core.exceptions import AppError, InvalidInputError
from backend.core.profile import EmployeeProfileManager
from frontend.core.base_page import BasePage
from frontend.core.components import editable_table, empty_state, section_title, show_error
from frontend.core.feature_manifest import FeatureManifest
from frontend.core.job_settings import render_jobs_tab
from frontend.core.mail_settings import render_app_mail_tab
from frontend.core.people_tab import MARKS, render_people_tab

WHOLE_APP = "Toàn bộ"
GIVEN = "Đã được mở"
UNIT = "Phòng ban"
PUBLIC, PRIVATE = "Công khai", "Riêng tư"
SCOPE_ICONS = {PUBLIC: "🌐", PRIVATE: "🔒"}
LONG_LIST = 8  # more items than this: a search box above the list


class AdminPage(BasePage):
    title = "Người dùng & phân quyền"
    icon = "🛡️"
    description = "Đặt ứng dụng công khai hay riêng tư, cấp quyền, quản lý tài khoản và nhân sự."

    def __init__(self) -> None:
        super().__init__("admin")

    def render(self) -> None:
        if (flash := self.state.pop("flash")) is not None:
            st.toast(flash, icon=":material/check_circle:")
        access = AccessManager()
        users, groups = access.list_users(), access.list_groups()
        people = EmployeeProfileManager().everybody()
        self.units = {p.user.id: p.employee.unit for p in people if p.user and p.employee}
        rights_tab, users_tab, people_tab, groups_tab, mail_tab, jobs_tab = st.tabs(
            ["🔐 Quyền theo ứng dụng", "👤 Tài khoản", "🪪 Nhân sự", "👥 Nhóm", "✉️ Email ứng dụng", "⏰ Tác vụ tự động"]
        )
        with people_tab:
            render_people_tab(self, people)
        with mail_tab:
            render_app_mail_tab(self)
        with jobs_tab:
            render_jobs_tab(self)
        with rights_tab:
            self._rights_tab(access, users, groups)
        with users_tab:
            self._users_tab(access, users, groups)
        with groups_tab:
            self._groups_tab(access, users, groups)

    # ---- rights per app ----
    def _rights_tab(self, access: AccessManager, users: list[User], groups: list[UserGroup]) -> None:
        from frontend.core.router import get_router

        actor = self.current_user
        apps = {
            m.key: m
            for m in get_router().registry.visible_features()
            if actor is None or actor.can_manage_feature(m.key)
        }
        if not apps:
            empty_state("Chưa có ứng dụng nào để phân quyền.", icon="🧩")
            return
        public = access.public_apps()
        app = apps[
            st.pills(
                "Ứng dụng",
                list(apps),
                format_func=lambda k: f"{SCOPE_ICONS[PUBLIC if k in public else PRIVATE]} {apps[k].title}",
                default=next(iter(apps)),
                required=True,
                key=self.key("app"),
            )  # fmt: skip
        ]
        pages = {page_permission(app.key, p.slug): p for p in app.pages}
        roles = {role_permission(app.key, code): label for code, label in app.roles}
        is_master = actor is None or actor.is_master
        has_master = access.has_master()
        admins = [u.username for u in users if u.is_admin and not u.is_master]
        st.caption(
            f"Tick ô để cho mở màn hình. **{WHOLE_APP}** = mọi màn hình của {app.title}, kể cả màn hình thêm sau này"
            + (" (không gồm vai trò; cột **Vai trò** do ứng dụng quyết định được làm gì). " if roles else ". ")
            + "Quyền của nhóm được cộng cho mọi thành viên. "
            + (
                "Quản trị viên chỉ mở được các ứng dụng master tick cho họ."
                if has_master
                else f"Quản trị viên ({', '.join(admins)}) luôn mở được tất cả."
            )
        )
        version = self.state.get("rights_version", 0)  # new grids after a save
        columns: dict[str, Any] = {
            "Tên đăng nhập": st.column_config.TextColumn(pinned=True),
            "Nhóm": st.column_config.TextColumn(pinned=True),
            GIVEN: st.column_config.TextColumn(help="Mở được nhờ nhóm hoặc vì mở cho mọi người (không sửa ở đây)"),
            WHOLE_APP: st.column_config.CheckboxColumn(WHOLE_APP, help="Mọi màn hình của ứng dụng"),
        }
        columns |= {k: st.column_config.CheckboxColumn(p.title, help=p.menu_group or None) for k, p in pages.items()}
        columns |= {k: st.column_config.CheckboxColumn(f"Vai trò {label}", help="Vai trò trong ứng dụng") for k, label in roles.items()}  # fmt: skip
        ticks = [*pages, *roles]

        everyone = access.everyone_rights()
        opened = [k for k in pages if k in everyone]
        # the keys name what is stored: when another administrator changes it, these choices start again from theirs
        stored = f"rights.{app.key}.{version}.everyone.{'+'.join(opened)}"
        scope = st.segmented_control(
            "Loại ứng dụng", [PRIVATE, PUBLIC], default=PUBLIC if opened else PRIVATE, required=True,
            key=self.key(f"{stored}.scope"), format_func=lambda s: f"{SCOPE_ICONS[s]} {s}",
            help="Công khai: mọi tài khoản đều mở được, kể cả tài khoản tạo sau này. Riêng tư: chỉ người được tick.",
        )  # fmt: skip
        for_all: list[str] = []
        if scope == PUBLIC:
            offered = [k for k in pages if k in opened or not pages[k].private]
            for_all = st.pills(
                "Màn hình ai cũng mở được", offered, format_func=lambda k: pages[k].title, selection_mode="multi",
                default=opened or offered[:1],  # the first screen; the administrator adds others
                key=self.key(stored),
                help="Màn hình không chọn, và màn hình ứng dụng giữ riêng, vẫn cấp cho từng người ở dưới.",
            )  # fmt: skip
        user_rows: list[dict[str, Any]] = []
        group_rows: list[dict[str, Any]] = []
        # the master also ticks the apps of administrators (they are scoped once a master exists)
        people = [u for u in users if not u.is_master and (not u.is_admin or (is_master and has_master))]
        section_title("Người dùng")
        if people:
            keyword = self._search(len(people), "rights.search", "Tìm theo tên hoặc phòng ban")
            group_rights = {g.id: {p for p in g.permissions if in_app(p, app.key)} for g in groups}
            user_rows = editable_table(
                [
                    {
                        "id": u.id,
                        "Tên đăng nhập": u.username,
                        "Họ tên": u.full_name,
                        UNIT: self.units.get(u.id, ""),
                        GIVEN: self._summary(
                            app, pages, roles, everyone.union(*(group_rights.get(g, set()) for g in u.group_ids))
                        ),
                        **self._ticks(app.key, pages, roles, u.permissions),
                    }
                    for u in people
                    if self._found(keyword, u.username, u.full_name, self.units.get(u.id, ""))
                ],
                key=self.key(f"rights.{app.key}.{version}.users.{keyword}"),
                columns=["id", "Tên đăng nhập", "Họ tên", UNIT, GIVEN, WHOLE_APP, *ticks],
                column_order=["Tên đăng nhập", "Họ tên", UNIT, GIVEN, WHOLE_APP, *ticks],
                column_config=columns,
                disabled=["Tên đăng nhập", "Họ tên", UNIT, GIVEN],
            )
        else:
            st.caption("Chưa có người dùng nào ngoài quản trị viên. Thêm ở thẻ 👤 Tài khoản.")
        section_title("Nhóm")
        if groups:
            group_rows = editable_table(
                [{"id": g.id, "Nhóm": g.name, **self._ticks(app.key, pages, roles, g.permissions)} for g in groups],
                key=self.key(f"rights.{app.key}.{version}.groups"),
                columns=["id", "Nhóm", WHOLE_APP, *ticks],
                column_order=["Nhóm", WHOLE_APP, *ticks],
                column_config=columns,
                disabled=["Nhóm"],
            )
        else:
            st.caption("Chưa có nhóm. Tạo nhóm ở thẻ 👥 Nhóm để cấp quyền cho nhiều người một lần.")
        if st.button(f"Lưu quyền {app.title}", type="primary", icon=":material/save:", key=self.key("rights.save")):

            def save() -> None:
                if scope == PUBLIC and not for_all:
                    raise InvalidInputError("Chọn ít nhất một màn hình cho mọi người, hoặc để ứng dụng riêng tư.")
                count = access.set_rights_in_app(
                    app.key,
                    self._wanted(app.key, pages, roles, user_rows),
                    self._wanted(app.key, pages, roles, group_rows),
                    everyone=set(for_all),
                )
                self.state.set("rights_version", version + 1)
                self.state.set("flash", f"Đã lưu quyền {app.title}: {count} mục thay đổi.")

            self._run(save, None)

    @staticmethod
    def _ticks(
        app_key: str, pages: dict[str, Any], roles: dict[str, str], permissions: Sequence[str]
    ) -> dict[str, bool]:
        whole = app_key in permissions
        return {
            WHOLE_APP: whole,
            **{k: whole or k in permissions for k in pages},
            **{k: k in permissions for k in roles},
        }

    @staticmethod
    def _wanted(
        app_key: str, pages: dict[str, Any], roles: dict[str, str], rows: list[dict[str, Any]]
    ) -> dict[str, set[str]]:
        """Grid rows -> rights in the app: the whole app when ticked, otherwise the ticked screens; plus ticked roles."""
        return {
            r["id"]: ({app_key} if r[WHOLE_APP] else {k for k in pages if r[k]}) | {k for k in roles if r[k]}
            for r in rows
        }

    @staticmethod
    def _summary(app: FeatureManifest, pages: dict[str, Any], roles: dict[str, str], rights: set[str]) -> str:
        screens = [WHOLE_APP] if app.key in rights else [p.title for k, p in pages.items() if k in rights]
        return ", ".join([*screens, *(f"vai trò {label}" for k, label in roles.items() if k in rights)])

    # ---- accounts ----
    def _users_tab(self, access: AccessManager, users: list[User], groups: list[UserGroup]) -> None:
        group_names = {g.id: g.name for g in groups}
        left, right = st.columns([1, 2], gap="large")
        with left:
            if st.button("Thêm người dùng", icon=":material/person_add:", key=self.key("user.new"), width="stretch"):
                self._new_user_dialog(access, groups)
            picked = self._pick(
                "user", users,
                label=lambda u: (":material/workspace_premium: " if u.is_master else ":material/shield_person: " if u.is_admin else "")
                + u.username
                + ("" if u.active else " :gray[(đã khoá)]"),
                caption=lambda u: ", ".join(filter(None, [u.full_name, *(group_names.get(g, "") for g in u.group_ids)])),
                search=lambda u: f"{u.username} {u.full_name} {self.units.get(u.id, '')}",
            )  # fmt: skip
        with right:
            user = next((u for u in users if u.id == picked), None)
            if user is None:
                st.info("Chọn một người dùng trong danh sách để xem và sửa.", icon=":material/arrow_back:")
                return
            self._user_form(access, user, groups, users)

    def _user_form(self, access: AccessManager, user: User, groups: list[UserGroup], users: list[User]) -> None:
        builtin = user.username in BUILTIN_USERNAMES
        actor = self.current_user
        is_master = actor is None or actor.is_master
        # administrators and the master are managed by the master only (an administrator edits their own profile)
        profiles = EmployeeProfileManager()
        profile = profiles.of_user(user.id)
        locked = (
            (user.is_admin or user.is_master) and not is_master and (actor is None or actor.username != user.username)
        )
        with st.container(border=True), st.form(self.key(f"user.form.{user.id}"), border=False):
            st.subheader(user.username, anchor=False)
            if not builtin:
                status = profiles.status_of(user, profile)
                st.caption(" · ".join(filter(None, [f"{MARKS[status]} {status}", self.units.get(user.id, "")])))
            left, right = st.columns(2)
            username = left.text_input("Tên đăng nhập", value=user.username, disabled=builtin)
            full_name = right.text_input("Họ tên", value=user.full_name)
            left, right = st.columns(2)
            code = left.text_input(
                "Mã nhân viên", value=profile.employee_code if profile else "",
                help="Mỗi mã gắn với một tài khoản. Để trống cả mã và email: người dùng tự điền khi mở ứng dụng cần đến.",
            )  # fmt: skip
            email = right.text_input("Email", value=profile.email if profile else "")
            password = st.text_input("Mật khẩu mới", type="password", help="Để trống nếu không đổi mật khẩu.")
            left, right = st.columns(2)
            active = left.toggle("Đang hoạt động", value=user.active, disabled=builtin)
            is_admin = right.toggle(
                "Quản trị viên", value=user.is_admin, disabled=builtin or not is_master,
                help="Chỉ tài khoản master cấp hoặc gỡ quyền quản trị.",
            )  # fmt: skip
            group_ids = self._groups_input(groups, user.group_ids)
            st.caption(self._apps_of(user, groups, access.everyone_rights(), any(u.is_master for u in users)))
            saved = st.form_submit_button("Lưu thay đổi", type="primary", icon=":material/save:", disabled=locked)
        if locked:
            st.caption("Chỉ tài khoản master được sửa hoặc xoá quản trị viên.")
        if saved:
            values = {"username": username.strip(), "full_name": full_name.strip(), "active": active,
                      "is_admin": is_admin, "group_ids": group_ids}  # fmt: skip

            def save() -> None:
                if (code.strip(), email.strip()) != ((profile.employee_code, profile.email) if profile else ("", "")):
                    profiles.save_for(user.id, code, email)  # first: a refused code leaves the account unchanged
                access.save_user(User.model_validate({**user.model_dump(), **values}), password)

            self._run(save, f"Đã lưu người dùng {username}.")
        if (
            not builtin
            and not locked
            and st.button("Xoá người dùng", icon=":material/delete:", key=self.key(f"user.del.{user.id}"))
        ):
            self._confirm_delete(f"người dùng **{user.username}**", lambda: access.delete_user(user.id), "user")

    def _new_user_dialog(self, access: AccessManager, groups: list[UserGroup]) -> None:
        @st.dialog("Thêm người dùng", icon=":material/person_add:")
        def dialog() -> None:
            with st.form(self.key("user.new.form"), border=False):
                username = st.text_input("Tên đăng nhập")
                full_name = st.text_input("Họ tên")
                password = st.text_input("Mật khẩu", type="password")
                group_ids = self._groups_input(groups, [])
                created = st.form_submit_button("Tạo người dùng", type="primary", icon=":material/person_add:")
            if created:

                def create() -> None:
                    user = User(username=username.strip(), full_name=full_name.strip(), group_ids=group_ids)
                    self.state.set("user.select", access.save_user(user, password).id)

                self._run(create, f"Đã tạo {username}. Cấp quyền ở thẻ 🔐 Quyền theo ứng dụng.")

        dialog()

    # ---- groups ----
    def _groups_tab(self, access: AccessManager, users: list[User], groups: list[UserGroup]) -> None:
        left, right = st.columns([1, 2], gap="large")
        with left:
            if st.button("Thêm nhóm", icon=":material/group_add:", key=self.key("group.new"), width="stretch"):
                self._new_group_dialog(access, users)
            picked = self._pick(
                "group", groups,
                label=lambda g: g.name,
                caption=lambda g: ", ".join(filter(None, [f"{sum(g.id in u.group_ids for u in users)} thành viên", g.description])),
                search=lambda g: f"{g.name} {g.description}",
            )  # fmt: skip
        with right:
            group = next((g for g in groups if g.id == picked), None)
            if group is None:
                if groups:
                    st.info("Chọn một nhóm trong danh sách để xem và sửa.", icon=":material/arrow_back:")
                else:
                    empty_state("Chưa có nhóm nào.", "Nhóm giúp cấp quyền cho nhiều người một lần.", icon="👥")
                return
            with st.container(border=True), st.form(self.key(f"group.form.{group.id}"), border=False):
                st.subheader(group.name, anchor=False)
                name = st.text_input("Tên nhóm", value=group.name)
                description = st.text_input("Mô tả", value=group.description)
                members = self._members_input(users, group)
                saved = st.form_submit_button("Lưu thay đổi", type="primary", icon=":material/save:")
            if saved:
                self._run(lambda: self._save_group(access, group, name, description, members), f"Đã lưu nhóm {name}.")
            if st.button("Xoá nhóm", icon=":material/delete:", key=self.key(f"group.del.{group.id}")):
                self._confirm_delete(f"nhóm **{group.name}**", lambda: access.delete_group(group.id), "group")

    def _new_group_dialog(self, access: AccessManager, users: list[User]) -> None:
        @st.dialog("Thêm nhóm", icon=":material/group_add:")
        def dialog() -> None:
            with st.form(self.key("group.new.form"), border=False):
                name = st.text_input("Tên nhóm", placeholder="Ví dụ: Phòng Kinh doanh")
                description = st.text_input("Mô tả")
                members = self._members_input(users, None)
                created = st.form_submit_button("Tạo nhóm", type="primary", icon=":material/group_add:")
            if created:
                self._run(lambda: self._save_group(access, None, name, description, members),
                          f"Đã tạo nhóm {name}. Cấp quyền ở thẻ 🔐 Quyền theo ứng dụng.")  # fmt: skip

        dialog()

    def _save_group(
        self, access: AccessManager, group: UserGroup | None, name: str, description: str, members: list[str]
    ) -> None:
        current = group.model_dump() if group else {}
        stored = access.save_group(
            UserGroup.model_validate({**current, "name": name.strip(), "description": description.strip()})
        )
        access.set_group_members(stored.id, set(members))
        self.state.set("group.select", stored.id)

    @staticmethod
    def _groups_input(groups: list[UserGroup], current: list[str]) -> list[str]:
        """Group picker; nothing is shown while no group exists (keeps the user's stale ids out)."""
        if not groups:
            return []
        return st.multiselect(
            "Thuộc nhóm",
            [g.id for g in groups],
            default=[g for g in current if any(x.id == g for x in groups)],
            format_func={g.id: g.name for g in groups}.get,
            placeholder="Chưa thuộc nhóm nào",
        )

    def _members_input(self, users: list[User], group: UserGroup | None) -> list[str]:
        return st.multiselect(
            "Thành viên",
            [u.id for u in users],
            default=[u.id for u in users if group and group.id in u.group_ids],
            format_func={
                u.id: " · ".join(filter(None, [u.username, u.full_name, self.units.get(u.id, "")])) for u in users
            }.get,
            placeholder="Chọn người dùng",
        )

    # ---- shared pieces ----
    def _pick(
        self,
        kind: str,
        items: Sequence[Any],
        *,
        label: Callable[[Any], str],
        caption: Callable[[Any], str],
        search: Callable[[Any], str],
    ) -> str | None:
        """Clickable list (one click = open). Returns the id of the open item."""
        key = self.key(f"{kind}.pick")
        if (pending := self.state.pop(f"{kind}.select")) is not None:  # set by a create / delete action
            st.session_state[key] = pending or None
        keyword = self._search(len(items), f"{kind}.search", "Tìm theo tên")
        current = st.session_state.get(key)
        shown = [i for i in items if i.id == current or self._found(keyword, search(i))]
        if not shown:
            st.caption("Không có kết quả." if items else "Danh sách trống.")
            return None
        by_id = {i.id: i for i in shown}
        with st.container(height=480 if len(shown) > LONG_LIST else "content"):
            return st.radio(
                "Danh sách",
                list(by_id),
                index=None,
                format_func=lambda i: label(by_id[i]),
                captions=[caption(i) for i in shown],
                key=key,
                label_visibility="collapsed",
            )

    def _search(self, count: int, name: str, placeholder: str) -> str:
        if count <= LONG_LIST:
            return ""
        return st.text_input(
            placeholder, key=self.key(name), placeholder=placeholder, icon=":material/search:",
            label_visibility="collapsed",
        ).strip()  # fmt: skip

    @staticmethod
    def _found(keyword: str, *texts: str) -> bool:
        return not keyword or keyword.lower() in " ".join(texts).lower()

    def _confirm_delete(self, what: str, action: Callable[[], None], kind: str) -> None:
        @st.dialog("Xác nhận xoá", icon=":material/delete:")
        def dialog() -> None:
            st.markdown(f"Xoá {what}? Thao tác này không hoàn tác được.")
            with st.container(horizontal=True):
                if st.button("Xoá", type="primary", icon=":material/delete:"):
                    self.state.set(f"{kind}.select", "")
                    self._run(action, "Đã xoá.")
                if st.button("Huỷ"):
                    st.rerun()

        dialog()

    @staticmethod
    def _apps_of(user: User, groups: list[UserGroup], everyone: frozenset[str], has_master: bool) -> str:
        from frontend.core.router import get_router

        if user.is_master:
            return "Được mở: mọi ứng dụng (master)."
        if user.is_admin and not has_master:
            return "Được mở: mọi ứng dụng (quản trị)."
        rights = {*user.permissions, *(p for g in groups if g.id in user.group_ids for p in g.permissions)}
        who = CurrentUser(user.username, permissions=frozenset(rights), for_everyone=everyone)
        opened = []
        for m in get_router().registry.visible_features():
            if who.can_open_feature(m.key):
                roles = ", ".join(label for code, label in m.roles if code in who.roles_in(m.key))
                screens = f"{sum(who.can_open_page(m.key, p.slug) for p in m.pages)}/{len(m.pages)} màn hình"
                opened.append(f"{m.icon} {m.title} ({screens}{', vai trò ' + roles if roles else ''})")
        return "Được mở: " + (", ".join(opened) if opened else "chưa có ứng dụng nào.")

    def _run(self, action: Callable[[], Any], message: str | None) -> None:
        try:
            action()
        except AppError as exc:
            show_error(exc)
            return
        except PydanticValidationError as exc:
            show_error(InvalidInputError.from_pydantic(exc))
            return
        if message:
            self.state.set("flash", message)
        st.rerun()
