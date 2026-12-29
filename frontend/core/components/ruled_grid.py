"""A grid with ruled lines, like a calendar or a printed timetable: rows of ``st.columns`` drawn without gaps.

with ruled_grid(key=self.key("week")):
    for column, day in zip(st.columns(5), days, strict=True):     # the first row = the shaded header, always in view
        column.markdown(f"**{day}**")
    for row in rows:
        for column, cell in zip(st.columns(5), row, strict=True):
            with column:
                ...                                               # or: with column, board.zone(...): (DragBoard)

Keep the content of a cell short: show the first few entries and put the rest in ``st.popover("+3 nữa")``.
"""

import streamlit as st
from streamlit.delta_generator import DeltaGenerator


def ruled_grid(*, key: str) -> DeltaGenerator:
    """The CSS is in ``frontend/core/theme.py``."""
    return st.container(key=f"tc-grid-{key}", gap=None)
