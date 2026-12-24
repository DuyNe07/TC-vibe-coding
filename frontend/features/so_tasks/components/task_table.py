"""Table of tasks: red warnings, optional ticks, the name opens the detail window."""

import zlib
from collections.abc import Callable, Sequence
from typing import Any

import streamlit as st

from backend.features.so_tasks.dto.common_dto import TaskRowDTO
from frontend.core.base_page import BasePage
from frontend.core.components import data_table
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import DATE_FORMAT, PLAN_AFTER_DUE, warnings_of
from frontend.features.so_tasks.components.feedback import nonce

NAME = "Tên việc"
WARNING = "Cảnh báo"
NAME_WIDTH = 300  # px: the dates stay visible on a small laptop
DATE_WIDTH = 120  # px: the whole year and the heading are readable
CHIP_WIDTH = 105  # px: one red warning
ROW_PX = 35  # one line of a table
MAX_VISIBLE_ROWS = 10  # more rows scroll inside the table
SCROLLBAR_PX = 16  # the sideways scrollbar must not cover the last row
SHORT_WARNING = {PLAN_AFTER_DUE: "Sau deadline"}

CELLS: dict[str, Callable[[TaskRowDTO], Any]] = {
    NAME: lambda t: t.title,
    WARNING: lambda t: [SHORT_WARNING.get(w, w) for w in warnings_of(t)],
    "Phân loại": lambda t: t.category.value,
    "Dự án": lambda t: t.project_name,
    "Người làm": lambda t: t.assignee_name,
    "Ngày kế hoạch": lambda t: t.planned_date,
    "Deadline": lambda t: t.due_date,
    "Trạng thái": lambda t: t.status.value,
    "Ưu tiên": lambda t: t.priority.value,
    "Số giờ dự kiến": lambda t: t.estimated_hours,
    "Đang chờ": lambda t: t.waiting_for,
    "Số lần dời": lambda t: t.move_count,
    "Số ngày trễ": lambda t: t.days_late,
}


def ids_mark(ids: Sequence[str]) -> int:
    """Streamlit keeps ticks and edits by row POSITION: other rows or another order must be another table."""
    return zlib.crc32("|".join(ids).encode())


def _column_config(columns: Sequence[str], rows: list[dict[str, Any]]) -> dict[str, Any]:
    config: dict[str, Any] = {}
    for column in columns:
        if column in ("Ngày kế hoạch", "Deadline"):
            config[column] = st.column_config.DateColumn(format=DATE_FORMAT, width=DATE_WIDTH)
        elif column == "Số giờ dự kiến":
            config[column] = st.column_config.NumberColumn(format="localized")
        elif column in ("Số lần dời", "Số ngày trễ"):
            config[column] = st.column_config.NumberColumn(format="%d")
        elif column == WARNING:
            chips = sorted({chip for row in rows for chip in row[WARNING]})
            most = max(len(row[WARNING]) for row in rows)
            config[column] = st.column_config.MultiselectColumn(options=chips, color="red", width=CHIP_WIDTH * most)
    return config


def _open_detail(page: BasePage, key: str, ids: Sequence[str]) -> None:
    click = st.session_state.get(key)
    if click is not None and click.row < len(ids):
        open_dialog(page, "detail", task_id=ids[click.row])


def task_table(
    page: BasePage,
    tasks: Sequence[TaskRowDTO],
    *,
    name: str,
    columns: Sequence[str],
    selectable: bool = True,
    openable: bool = True,
) -> list[TaskRowDTO]:
    """Returns the ticked tasks. ``name`` = which table of the page."""
    ids = [t.id for t in tasks]
    rows = [{"id": t.id, **{column: CELLS[column](t) for column in columns}} for t in tasks]
    shown = [c for c in columns if c != WARNING or any(row[WARNING] for row in rows)]
    key = page.key(f"{name}.{nonce(page)}.{ids_mark(ids)}")
    open_key = f"{key}.open"
    config = _column_config(shown, rows)
    config[NAME] = st.column_config.ButtonColumn(
        type="tertiary",
        alignment="left",
        width=NAME_WIDTH,
        pinned=True,
        key=open_key,
        on_click=_open_detail if openable else None,
        args=(page, open_key, ids) if openable else None,
    )
    ticked = data_table(
        rows,
        selection="multi" if selectable else None,
        key=key,
        column_config=config,
        column_order=shown,
        height=ROW_PX * (min(len(rows), MAX_VISIBLE_ROWS) + 1) + SCROLLBAR_PX,
    )
    ticked_ids = {row["id"] for row in ticked}
    return [t for t in tasks if t.id in ticked_ids]
