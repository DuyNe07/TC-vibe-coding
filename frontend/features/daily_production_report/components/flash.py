"""One-shot success message shown after a write + rerun (the message survives st.rerun())."""

import streamlit as st

from frontend.core.components import show_success
from frontend.core.session_state import SessionState


def set_flash(state: SessionState, page: str, message: str) -> None:
    """Remember a success message to show at the top of ``page`` on the next run."""
    state.set(f"flash.{page}", message)


def show_flash(state: SessionState, page: str) -> None:
    """Show (once) the message remembered by ``set_flash``."""
    message = state.pop(f"flash.{page}")
    if message:
        show_success(message)
        st.toast(message, icon=":material/check:")


def bump(state: SessionState, name: str) -> None:
    """Increase a version counter used in widget keys, so the widgets start again from the stored data."""
    state.set(f"ver.{name}", version(state, name) + 1)


def version(state: SessionState, name: str) -> int:
    return int(state.get(f"ver.{name}", 0))
