"""Short success message (and warnings) that survive the rerun done after an action."""

from collections.abc import Sequence
from typing import Any

from frontend.core.session_state import SessionState
from frontend.features.woven_costing.components.i18n import show_success, st

FLASH_KEY = "flash"
FLASH_WARNINGS_KEY = "flash_warnings"


def set_flash(state: SessionState, message: str, warnings: Sequence[str] = (), key: str = FLASH_KEY) -> None:
    """`key` other than the default = a message shown next to its own button (`show_flash(state, key)` there)."""
    state.forms_saved()  # the forms still on the page now show the saved data
    warnings_key = FLASH_WARNINGS_KEY if key == FLASH_KEY else f"{key}_warnings"
    if message:
        current = state.get(key)
        state.set(key, f"{current} {message}" if current else message)
    if warnings:
        state.set(warnings_key, [*state.get(warnings_key, []), *warnings])


def with_mail(response: Any, warnings: Sequence[str] = ()) -> tuple[str, list[str]]:
    """E-mail extension 2026-12-03: the message + "Đã gửi email cho <n> người." and the yellow warning (BR-152)."""
    note, warning = getattr(response, "email_note", ""), getattr(response, "email_warning", "")
    message = f"{response.message} {note}".strip() if note else response.message
    return message, [*warnings, *([warning] if warning else [])]


def show_flash(state: SessionState, key: str = FLASH_KEY) -> None:
    warnings_key = FLASH_WARNINGS_KEY if key == FLASH_KEY else f"{key}_warnings"
    message = state.pop(key)
    if message:
        show_success(message)
    for warning in state.pop(warnings_key, None) or []:
        st.warning(warning, icon="⚠️")
