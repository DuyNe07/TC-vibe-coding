"""Namespaced wrapper around ``st.session_state`` so features never overwrite each other's keys."""

from typing import Any

import streamlit as st

OPENED = "opened::"  # (stamp of the first drawing, stamp of the last drawing) of a form


class SessionState:
    def __init__(self, namespace: str) -> None:
        self._prefix = f"{namespace}::"

    def key(self, name: str) -> str:
        """Namespaced key; also use it for widget ``key=`` arguments."""
        return f"{self._prefix}{name}"

    def get(self, name: str, default: Any = None) -> Any:
        return st.session_state.get(self.key(name), default)

    def set(self, name: str, value: Any) -> None:
        st.session_state[self.key(name)] = value

    def pop(self, name: str, default: Any = None) -> Any:
        return st.session_state.pop(self.key(name), default)

    def has(self, name: str) -> bool:
        return self.key(name) in st.session_state

    # ---- forms that stay on the page while somebody else saves ----
    def opened_with(self, widget_key: str, stamp: str, *, kept: bool = False) -> str:
        """The ``data_stamp`` of the data the form was FIRST drawn with; put it in the save request.

        A page reads fresh data on every rerun, but its widgets keep the values of their first drawing: only the
        first stamp tells what the user really looked at. ``widget_key``: a widget always drawn with the form (when
        it is not on screen yet, the form is new). After every successful save call ``forms_saved()``.
        ``kept``: the page itself keeps what was typed while the form is not on screen (e.g. another page is open).
        An ``st.dialog`` needs none of this: it keeps the row it was opened with."""
        name = f"{OPENED}{widget_key}"
        first, _ = self.get(name, (None, None))
        if first is None or (widget_key not in st.session_state and not kept):
            first = stamp
        self.set(name, (first, stamp))
        return str(first)

    def forms_saved(self) -> None:
        """The user saved something: the forms of the page are compared with the new data from their next drawing on
        (one save may touch the rows of another form). A form somebody else had already changed stays refused."""
        for name in [str(k) for k in st.session_state if str(k).startswith(self.key(OPENED))]:
            first, last = st.session_state[name]
            if first == last:
                del st.session_state[name]

    def clear(self) -> None:
        for key in [k for k in st.session_state if str(k).startswith(self._prefix)]:
            del st.session_state[key]
