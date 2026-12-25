"""The week: one row per person, Monday to Friday, every task with a tick box (Screen 2)."""

import streamlit as st

from backend.features.so_tasks.dto.common_dto import TaskRowDTO
from backend.features.so_tasks.dto.week_dto import WeekCellDTO, WeekDayDTO, WeekResponse, WeekRowDTO
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import (
    CATEGORY_COLORS,
    day_month,
    hours_text,
    is_red,
    md_escape,
    warning_text,
)

WIDTHS = [0.9, 2, 2, 2, 2, 2]


def week_grid(page: BasePage, week: WeekResponse, *, mark: str) -> list[TaskRowDTO]:
    """Returns the ticked tasks. ``mark`` = part of the tick keys: another week or filter starts without ticks."""
    with st.container(border=True):
        columns = st.columns(WIDTHS, gap="xsmall", vertical_alignment="center")
        for column, day in zip(columns[1:], week.days, strict=True):
            column.markdown(_day_title(day))
    return [task for row in week.rows for task in _person(page, row, mark)]


def _day_title(day: WeekDayDTO) -> str:
    today = " :primary-badge[Hôm nay]" if day.is_today else ""
    holiday = f" :gray-badge[{md_escape(day.holiday_name)}]" if day.holiday_name else ""
    return f"**{day.label}** · {day_month(day.date)}{today}{holiday}"


def _person(page: BasePage, row: WeekRowDTO, mark: str) -> list[TaskRowDTO]:
    ticked: list[TaskRowDTO] = []
    with st.container(border=True):
        columns = st.columns(WIDTHS, gap="xsmall")
        columns[0].markdown(f"**{md_escape(row.full_name)}**")
        for column, cell in zip(columns[1:], row.cells, strict=True):
            with column:
                ticked += _cell(page, cell, mark, row.member_id)
    return ticked


def _cell(page: BasePage, cell: WeekCellDTO, mark: str, person: str) -> list[TaskRowDTO]:
    if cell.hours > 0:
        st.markdown(f"{hours_text(cell.hours)} giờ" + (" :red-badge[Quá tải]" if cell.overloaded else ""))
    return [task for task in cell.tasks if _task(page, task, mark, person)]


def _task(page: BasePage, task: TaskRowDTO, mark: str, person: str) -> bool:
    """``person``: a task of several people is in the row of each (BR-41)."""
    title = md_escape(task.title)
    due = day_month(task.due_date)
    warning = warning_text(task)
    if is_red(task):
        title, due = f":red[{title}]", f":red[{due}]"
    with st.container(border=True, gap="xxsmall"):
        ticked = st.checkbox(
            f":{CATEGORY_COLORS[task.category]}-badge[{task.category.value}]",
            key=page.key(f"pick.{mark}.{task.id}.{person}"),
        )
        st.button(
            title,
            type="tertiary",
            wrap=True,
            width="stretch",
            key=page.key(f"open.{task.id}.{person}"),
            on_click=open_dialog,
            args=(page, "detail"),
            kwargs={"task_id": task.id},
        )
        st.markdown(f":small[{task.status.value} · {due}" + (f" · :red[{warning}]]" if warning else "]"))
    return ticked
