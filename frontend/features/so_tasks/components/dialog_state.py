"""One pending window per page: asked for anywhere in a run, opened once at the end of that run.

The request is removed before the window opens: the window then lives by its own reruns, and closing it never opens it
again. ``number`` counts the openings: it is part of the widget keys, so every opening starts from fresh data.
"""

from dataclasses import dataclass, field
from typing import Any

import streamlit as st

from frontend.core.base_page import BasePage


@dataclass(frozen=True)
class Window:
    """One opened window: its widget keys and its small notes (e.g. "a reason is needed")."""

    page: BasePage
    kind: str
    number: int
    data: dict[str, Any] = field(default_factory=dict)

    def key(self, name: str) -> str:
        return self.page.key(f"dlg{self.number}.{name}")

    @property
    def _name(self) -> str:
        return f"window.{type(self.page).__name__}"

    def note(self, name: str, default: Any = None) -> Any:
        return self.page.state.get(self._name, {}).get(name, default)

    def set_note(self, name: str, value: Any) -> None:
        self.page.state.set(self._name, {**self.page.state.get(self._name, {}), name: value})

    def pop_note(self, name: str) -> Any:
        value = self.note(name)
        if value is not None:
            self.set_note(name, None)
        return value


def _pending(page: BasePage) -> str:
    return f"dialog.{type(page).__name__}"


def open_dialog(page: BasePage, kind: str, **data: Any) -> None:
    """Ask for a window; a second request in the same run replaces the first."""
    page.state.set(_pending(page), {"kind": kind, "data": data})


def take_dialog(page: BasePage) -> Window | None:
    request = page.state.pop(_pending(page))
    if request is None:
        return None
    counter = f"dialog_count.{type(page).__name__}"
    number = page.state.get(counter, 0) + 1
    page.state.set(counter, number)
    page.state.set(f"window.{type(page).__name__}", {})
    return Window(page, request["kind"], number, request["data"])


def rerun_window() -> None:
    """Draw only the window again: it stays open."""
    st.rerun(scope="fragment")
