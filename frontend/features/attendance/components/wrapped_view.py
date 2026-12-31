"""The Wrapped pages: HTML + CSS + JavaScript of ``wrapped/`` drawn over the app (asked for by the framework owner)."""

from functools import cache
from pathlib import Path
from typing import Any

import streamlit as st

_FOLDER = Path(__file__).parent / "wrapped"
_MOUNT = """
export default function ({ data, parentElement, setTriggerValue }) {
  const host = parentElement.querySelector(".wrapped-host");
  mountWrapped(host, data, {
    create() {
      mountWrapped(host, { status: "running" });
      setTriggerValue("create", true);
    },
  });
}
"""


@cache
def _script() -> str:
    """preview.html loads the same files one by one, with the invented data of mock.js."""
    return (
        "\n".join(
            (_FOLDER / f"{n}.js").read_text("utf-8")
            for n in ("fonts", "style", "slides", "faces", "records", "letter", "story", "player")
        )
        + _MOUNT
    )


def wrapped_view(data: dict[str, Any] | None, key: str) -> bool:
    """The card with its button. True once, when the user asks to create their Wrapped."""
    # registered here, not at import: a new Streamlit runtime (every AppTest) starts without components
    mount = st.components.v2.component("tc_wrapped", html='<div class="wrapped-host"></div>', js=_script())
    state = {"status": "ready", "data": data} if data else {"status": "none"}
    return bool(mount(key=key, data=state, on_create_change=lambda: None).get("create"))
