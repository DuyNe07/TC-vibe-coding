"""Where the text stands inside buttons and input fields (Streamlit has no option for it).

with align_text("left", key=self.key("names")):
    st.button("Tên việc rất dài", width="stretch")
with align_text("right", key=self.key("numbers")):
    st.number_input("Số lượng", key=self.key("quantity"))
"""

from typing import Any, Literal

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

TextAlign = Literal["left", "center", "right"]


def align_text(align: TextAlign, *, key: str, **container: Any) -> DeltaGenerator:
    """A container: every button and field in it gets this alignment, an ``align_text`` inside another one wins.

    ``container``: the options of ``st.container``. The CSS is in ``frontend/core/theme.py``."""
    if align not in ("left", "center", "right"):
        raise ValueError(f"align must be left, center or right, not {align!r}")
    return st.container(key=f"tc-text-{align}-{key}", **container)
