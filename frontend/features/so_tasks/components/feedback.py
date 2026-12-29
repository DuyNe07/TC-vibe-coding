"""Messages after an action, the "start afresh" counter in widget keys, and backend calls that may be refused."""

from collections.abc import Callable
from typing import NoReturn, TypeVar

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from backend.core.exceptions import AppError
from frontend.core.base_page import BasePage
from frontend.core.components import show_error
from frontend.core.session_state import SessionState
from frontend.features.so_tasks.components.display import md_escape

T = TypeVar("T")

REASON_REQUIRED = "REASON_REQUIRED"  # code of the backend error that asks for a reason (BR-13)
TIME_CLASH = "TIME_CLASH"  # code of the backend error that asks for other times (BR-47)
STEPS_LEFT = "STEPS_LEFT"  # code of the backend error that asks "finish anyway?" (BR-42)
REASON_MAX = 500
WRONG_INPUT = "Thông tin nhập chưa đúng. Hãy kiểm tra lại các ô vừa nhập."


# ---- success messages ----
def set_flash(state: SessionState, message: str) -> None:
    """The message is shown by the next run of the page."""
    state.forms_saved()  # the forms still on the page now show the saved data
    state.set("flash", message)


def show_flash(state: SessionState) -> None:
    message = state.pop("flash")
    if message:
        st.toast(md_escape(message), icon=":material/check:", duration="long")


# ---- widgets that restart empty ----
def _nonce_name(page: BasePage, scope: str) -> str:
    return f"nonce.{type(page).__name__}.{scope}"


def nonce(page: BasePage, scope: str = "") -> int:
    """Part of the widget keys: ticks and typed values are cleared by ``bump``, never by writing widget state."""
    return page.state.get(_nonce_name(page, scope), 0)


def bump(page: BasePage, scope: str = "") -> None:
    page.state.set(_nonce_name(page, scope), nonce(page, scope) + 1)


def finish(page: BasePage, message: str, scope: str = "") -> NoReturn:
    """After a saved action: clear the ticks / typed values of ``scope``, reload the page, show the message."""
    set_flash(page.state, message)
    bump(page, scope)
    st.rerun()


# ---- refused calls ----
def plain_lines(message: str) -> str:
    """A backend message as plain text (``D:\\`` keeps its backslash), one line per line."""
    return "  \n".join(md_escape(line) for line in message.splitlines() if line.strip())


def show_problem(exc: AppError) -> None:
    show_error(AppError(plain_lines(exc.message)))  # without the technical details of the rule
    if any(getattr(v, "rule_code", "") == "BR-05" for v in getattr(exc, "violations", ())):
        st.caption("Muốn làm ngày nghỉ thì khai tăng ca trước: màn hình Lịch, nút Tăng ca.")


def attempt(call: Callable[[], T]) -> tuple[T | None, AppError | None]:
    try:
        return call(), None
    except AppError as exc:
        return None, exc
    except PydanticValidationError:
        return None, AppError(WRONG_INPUT)


def guarded(call: Callable[[], T]) -> T | None:
    """The result, or None after showing why the backend refused."""
    result, problem = attempt(call)
    if problem is not None:
        show_problem(problem)
    return result


def needs_reason(problem: AppError | None) -> bool:
    return problem is not None and problem.code == REASON_REQUIRED


# ---- the reason asked directly above a "Lưu" button of the page ----
def _reason_name(page: BasePage, scope: str) -> str:
    return f"reason.{type(page).__name__}.{scope}"


def ask_reason(page: BasePage, scope: str, problem: AppError) -> NoReturn:
    page.state.set(_reason_name(page, scope), problem.message)
    st.rerun()


def forget_reason(page: BasePage, scope: str) -> None:
    page.state.pop(_reason_name(page, scope))


def reason_field(page: BasePage, scope: str) -> str:
    """Draws the field only after the backend asked for a reason; returns what was typed."""
    message = page.state.get(_reason_name(page, scope))
    if not message:
        return ""
    st.warning(plain_lines(message), icon=":material/edit_note:")
    return st.text_area("Lý do", max_chars=REASON_MAX, key=page.key(f"reason.{scope}.{nonce(page, scope)}"))
