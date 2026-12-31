"""Login screen + the logged-in user of this browser session (applied to every run by AppShell).

A page reload (F5) opens a new Streamlit session: the user is then restored from the ``tc_session`` cookie, whose
token points to a ``LoginSession`` in the database (expires after ``APP_SESSION_HOURS``; logout deletes it).
Somebody without an account makes one on the tab "Đăng ký" (``backend/core/profile/sign_up.py``) and is logged in at once.
"""

from dataclasses import replace
from urllib.parse import urlsplit

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

from backend.core.access import AccessManager
from backend.core.config import get_settings
from backend.core.current_user import CurrentUser, set_current_user, set_session_user_source
from backend.core.exceptions import AppError
from backend.core.jobs import start_scheduler
from backend.core.profile import sign_up, signup_domains, username_from
from frontend.core.warm_up import start_warm_up

COOKIE_NAME = "tc_session"
_USER_KEY = "_tc_username"
_CURRENT_KEY = "_tc_current_user"  # the CurrentUser of the last full run (read by dialogs / fragments)
_TOKEN_KEY = "_tc_session_token"
_COOKIE_JS_KEY = "_tc_cookie_js"  # cookie change to send to the browser on the next run
_NEW_ACCOUNT_KEY = "_tc_new_account"  # signed up a moment ago: AppShell opens their app


def require_login() -> CurrentUser:
    """Return the logged-in user (rights refreshed on every run); otherwise draw the login form and stop."""
    start_warm_up()  # fresh server: load the apps and their tables in the background (while the user types)
    start_scheduler()  # where APP_JOBS_ENABLED: the clock of the @scheduled use cases (once per process)
    access = AccessManager()
    username = st.session_state.get(_USER_KEY)
    user = access.refresh(username) if username else None
    token = st.context.cookies.get(COOKIE_NAME)
    if user is None and not username and isinstance(token, str) and token:
        user = access.resume(token)  # page reloaded: same login while the session is valid
        if user is not None:
            st.session_state[_USER_KEY], st.session_state[_TOKEN_KEY] = user.username, token
    if user is None:
        st.session_state.pop(_USER_KEY, None)
        st.session_state.pop(_CURRENT_KEY, None)
        set_current_user(None)
        send_cookie_change()
        access.ensure_admin()  # first start: create u-admin
        _login_screen(access)
        st.stop()
    if _NEW_ACCOUNT_KEY not in st.session_state:  # else after the jump to their app, which would drop the script
        send_cookie_change()
    address = urlsplit(st.context.url or "")
    if address.scheme and address.netloc:
        user = replace(user, origin=f"{address.scheme}://{address.netloc}")
    st.session_state[_CURRENT_KEY] = user
    set_current_user(user)
    return user


def _session_user() -> CurrentUser | None:
    """The user of this browser session, for runs that did not pass ``require_login``: a dialog or fragment reruns
    alone on a new thread (rights as of the last full run of the page)."""
    if get_script_run_ctx(suppress_warning=True) is None:
        return None  # not a Streamlit run: tests, scripts, background threads
    return st.session_state.get(_CURRENT_KEY)


set_session_user_source(_session_user)


def logout() -> None:
    token = st.session_state.get(_TOKEN_KEY)
    if token:
        AccessManager().end_session(token)
    st.session_state.clear()
    st.session_state[_COOKIE_JS_KEY] = f"document.cookie = '{COOKIE_NAME}=; Path=/; Max-Age=0; SameSite=Strict';"
    set_current_user(None)
    st.rerun()


def new_account() -> bool:
    """True once, on the first run after a sign-up."""
    return bool(st.session_state.pop(_NEW_ACCOUNT_KEY, False))


def _start(access: AccessManager, username: str) -> None:
    token = access.start_session(username)
    max_age = get_settings().session_hours * 3600
    st.session_state[_USER_KEY], st.session_state[_TOKEN_KEY] = username, token
    st.session_state[_COOKIE_JS_KEY] = (
        f"document.cookie = '{COOKIE_NAME}={token}; Path=/; Max-Age={max_age}; SameSite=Strict';"
    )


def _login_screen(access: AccessManager) -> None:
    _, center, _ = st.columns([1, 1.2, 1])
    with center:
        st.markdown(f"### 🔐 {get_settings().name}")
        if not signup_domains():
            _login_form(access)
            return
        login, register = st.tabs(["Đăng nhập", "Đăng ký"], key="tc-login-tabs", on_change="rerun")
        if login.open:
            with login:
                _login_form(access)
        if register.open:
            with register:
                _sign_up_form(access)


def _sign_up_form(access: AccessManager) -> None:
    """No ``st.form``: the user name follows the e-mail address while it is typed."""
    with st.container(border=True):
        st.caption("Dành cho nhân viên chưa có tài khoản. Đăng ký xong là dùng được ngay.")
        full_name = st.text_input("Họ và tên", placeholder="Nguyễn Văn An", key="tc-signup.name")
        code = st.text_input("Mã nhân viên", placeholder="Ví dụ: 01234", key="tc-signup.code")
        email = _company_email()
        username = problem = ""
        if email:
            try:
                username = username_from(email)
            except AppError as exc:
                problem = exc.message
        st.text_input("Tên đăng nhập", value=username, disabled=True, placeholder="Tự lấy từ email của bạn")
        if problem:
            st.caption(f":red[{problem}]")
        password = st.text_input("Mật khẩu", type="password", key="tc-signup.password", autocomplete="new-password")
        if st.button("Đăng ký", type="primary", width="stretch", key="tc-signup.send"):
            try:
                _start(access, sign_up(full_name, code, email, password))
            except AppError as exc:
                st.error(exc.message)
                return
            for name in ("name", "code", "email", "password"):
                st.session_state.pop(f"tc-signup.{name}", None)
            st.session_state[_NEW_ACCOUNT_KEY] = True
            st.rerun()


def _company_email() -> str:
    """Only the part before the @ is typed, the company's part is fixed. "" = nothing typed yet."""
    domains = signup_domains()
    typed, fixed = st.columns([1.1, 1], gap="small", vertical_alignment="bottom")
    name = typed.text_input("Email công ty", placeholder="ten", key="tc-signup.email").strip()
    if len(domains) == 1:
        domain = domains[0]
        fixed.markdown(f"**@{domain}**")
    else:
        domain = fixed.selectbox("Đuôi email", domains, format_func="@{}".format, key="tc-signup.domain")
    return name if not name or "@" in name else f"{name}@{domain}"  # a whole address is checked as it was typed


def _login_form(access: AccessManager) -> None:
    with st.form("tc-login"):
        username = st.text_input("Tên đăng nhập")
        password = st.text_input("Mật khẩu", type="password")
        if st.form_submit_button("Đăng nhập", type="primary", width="stretch"):
            user = access.authenticate(username, password)
            if user is None:
                st.error("Sai tên đăng nhập hoặc mật khẩu, hoặc tài khoản đã bị khoá.")
            else:
                _start(access, user.username)
                st.rerun()


def send_cookie_change() -> None:
    """Write / delete the cookie in the browser (a rerun would drop a script sent in the same run as st.rerun)."""
    script = st.session_state.pop(_COOKIE_JS_KEY, None)
    if script:
        st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)
