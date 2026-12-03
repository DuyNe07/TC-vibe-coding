"""The logged-in user survives partial reruns: a dialog or fragment reruns alone on a new thread, where
``set_current_user`` was never called, and must still act as the user of the browser session (never as nobody)."""

import threading
from pathlib import Path

from streamlit.testing.v1 import AppTest

from backend.core import current_user
from backend.core.current_user import CurrentUser, get_current_user, set_current_user

APP = str(Path(__file__).resolve().parents[2] / "frontend" / "app.py")


def test_a_run_without_its_own_user_gets_the_user_of_the_session(monkeypatch) -> None:
    session_user = CurrentUser("an")
    monkeypatch.setattr(current_user, "_session_source", lambda: session_user)
    seen: list[CurrentUser | None] = []
    thread = threading.Thread(target=lambda: seen.append(get_current_user()))  # like a dialog rerun: a new thread
    thread.start()
    thread.join()
    assert seen == [session_user]
    set_current_user(CurrentUser("binh"))
    assert get_current_user().username == "binh", "the user set for this run wins"
    set_current_user(None)


def test_outside_streamlit_nobody_is_logged_in() -> None:
    from frontend.core import auth

    assert auth._session_user() is None, "tests, scripts, background threads: system code"
    assert get_current_user() is None


def test_login_keeps_the_user_in_the_browser_session() -> None:
    app = AppTest.from_file(APP, default_timeout=60)
    app.run()
    app.text_input[0].input("u-admin")
    app.text_input[1].input("u-admin")
    app.button[0].click().run()
    assert not app.exception, [e.value for e in app.exception]
    assert app.session_state["_tc_current_user"].username == "u-admin", "what a dialog rerun reads"
