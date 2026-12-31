"""Where mailboxes are entered (backend/core/mail): "Email của tôi" in the sidebar (every user, their own mailbox)
and the tab "Email ứng dụng" of the admin page (the mailbox of an app). A saved password is never shown again."""

from collections.abc import Callable
from typing import TYPE_CHECKING

import streamlit as st

from backend.core.config import get_settings
from backend.core.exceptions import AppError
from backend.core.mail import MailAccount, MailAccountManager, send_test
from frontend.core.components import empty_state

if TYPE_CHECKING:
    from frontend.core.base_page import BasePage


def _server_warning() -> None:
    if not get_settings().mail_host:
        st.warning(
            "Máy chủ email chưa được cài đặt trên máy này nên chưa gửi được. Hãy báo người phụ trách khung sườn.",
            icon=":material/warning:",
        )


def _mailbox_form(key: str, account: MailAccount | None, *, with_name: bool) -> tuple[str, str, str, str] | None:
    """Mailbox inputs; returns (address, password, login name, shown name) when the user pressed save."""
    with st.form(key, border=False, clear_on_submit=True):  # the typed password does not stay on the screen
        address = st.text_input(
            "Địa chỉ email công ty", value=account.address if account else "", placeholder="ten@congty.com.vn"
        )
        password = st.text_input(
            "Mật khẩu email", type="password", help="Mật khẩu được mã hoá khi lưu, không ai xem lại được."
        )
        name = ""
        if with_name:
            name = st.text_input(
                "Tên hiển thị với người nhận", value=account.display_name if account else "",
                placeholder="Ví dụ: Báo cáo sản xuất",
            )  # fmt: skip
        login = st.text_input(
            "Tên đăng nhập email (nếu khác địa chỉ email)", value=account.username if account else "",
            help="Thường để trống. Chỉ điền khi công ty cho tên đăng nhập riêng.",
        )  # fmt: skip
        if st.form_submit_button("Lưu hộp thư", type="primary", icon=":material/save:"):
            return address, password, login, name
    return None


def _attempt(action: Callable[[], object], done: str) -> bool:
    try:
        action()
    except AppError as exc:
        st.error(f"Chưa làm được: {exc.message}", icon=":material/error:")
        return False
    st.success(done, icon=":material/check_circle:")
    return True


@st.dialog("Email của tôi", icon=":material/mail:")
def own_mail_dialog() -> None:
    manager = MailAccountManager()
    st.caption("Các ứng dụng dùng hộp thư này để gửi email dưới tên bạn (ví dụ gửi báo cáo bạn vừa tổng hợp).")
    _server_warning()
    values = _mailbox_form("tc-own-mail-form", manager.own(), with_name=False)
    if values is not None:
        _attempt(lambda: manager.save_own(values[0], values[1], values[2]), "Đã lưu. Bấm Gửi thử để kiểm tra.")
    account = manager.own()
    if account is None:
        return
    with st.container(horizontal=True):
        if st.button("Gửi thử cho tôi", key="tc-own-mail-test", icon=":material/send:"):
            _attempt(lambda: send_test(account), f"Đã gửi một email thử tới {account.address}.")
        if st.button("Xoá hộp thư", key="tc-own-mail-delete", icon=":material/delete:", type="tertiary"):
            manager.delete_own()
            st.rerun()


def render_app_mail_tab(page: "BasePage") -> None:
    """Admin page: the mailbox of each app the administrator manages."""
    from frontend.core.router import get_router

    actor = page.current_user
    apps = {
        m.key: m for m in get_router().registry.visible_features() if actor is None or actor.can_manage_feature(m.key)
    }
    if not apps:
        empty_state("Chưa có ứng dụng nào.", icon="🧩")
        return
    _server_warning()
    key = st.pills(
        "Ứng dụng", list(apps), format_func=lambda k: f"{apps[k].icon} {apps[k].title}", default=next(iter(apps)),
        required=True, key=page.key("mail.app"),
    )  # fmt: skip
    app, manager = apps[key], MailAccountManager()
    account = manager.of_app(app.key)
    if account is None:
        st.info(
            f"{app.title} chưa có hộp thư riêng: email được gửi bằng hộp thư của người đang đăng nhập "
            "(mỗi người tự điền ở **Email của tôi**). Điền hộp thư dưới đây để ứng dụng gửi bằng tên của chính nó.",
            icon=":material/person:",
        )
    else:
        st.success(f"{app.title} đang gửi email bằng hộp thư **{account.address}**.", icon=":material/mail:")
    values = _mailbox_form(page.key(f"mail.form.{app.key}"), account, with_name=True)
    if values is not None and _attempt(
        lambda: manager.save_for_app(app.key, values[0], values[1], values[2], values[3]),
        "Đã lưu hộp thư của ứng dụng.",
    ):
        page.state.set("flash", f"Đã lưu hộp thư của {app.title}. Bấm Gửi thử để kiểm tra.")
        st.rerun()  # the status line above shows the new mailbox
    if account is None:
        return
    with st.container(horizontal=True):
        if st.button("Gửi thử", key=page.key(f"mail.test.{app.key}"), icon=":material/send:"):
            _attempt(lambda: send_test(account), f"Đã gửi một email thử tới {account.address}.")
        if st.button("Gỡ hộp thư", key=page.key(f"mail.delete.{app.key}"), icon=":material/delete:", type="tertiary"):
            manager.delete_for_app(app.key)
            st.rerun()
