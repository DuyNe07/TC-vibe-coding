"""Short success message (and warnings) that survive the rerun done after an action."""

from collections.abc import Sequence
from typing import Any

import streamlit as st

from frontend.core.components import show_success
from frontend.core.session_state import SessionState

FLASH_KEY = "flash"
FLASH_WARNINGS_KEY = "flash_warnings"


def set_flash(state: SessionState, message: str, warnings: Sequence[str] = ()) -> None:
    if message:
        current = state.get(FLASH_KEY)
        state.set(FLASH_KEY, f"{current} {message}" if current else message)
    if warnings:
        state.set(FLASH_WARNINGS_KEY, [*state.get(FLASH_WARNINGS_KEY, []), *warnings])


def with_mail(response: Any, warnings: Sequence[str] = ()) -> tuple[str, list[str]]:
    """E-mail extension 2026-12-03: the message + "Đã gửi email cho <n> người." and the yellow warning (BR-152)."""
    note, warning = getattr(response, "email_note", ""), getattr(response, "email_warning", "")
    message = f"{response.message} {note}".strip() if note else response.message
    return message, [*warnings, *([warning] if warning else [])]


def show_flash(state: SessionState) -> None:
    message = state.pop(FLASH_KEY)
    if message:
        show_success(message)
    for warning in state.pop(FLASH_WARNINGS_KEY, None) or []:
        st.warning(warning, icon="⚠️")
