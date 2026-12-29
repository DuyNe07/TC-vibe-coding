"""The week: one row per person, Monday to Friday, every task with a tick box (Screen 2)."""

from collections.abc import Sequence

import streamlit as st

from backend.features.so_tasks.dto.common_dto import TaskRowDTO
from backend.features.so_tasks.dto.week_dto import WeekCellDTO, WeekDayDTO, WeekResponse, WeekRowDTO
from frontend.core.base_page import BasePage
from frontend.core.components import ruled_grid
from frontend.features.so_tasks.components.day_board import DayBoard, first_tasks
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import (
    CLASH,
    day_month,
    hours_text,
    is_red,
    md_escape,
    part_copy,
    warning_text,
)

NAME_WIDTH, DAY_WIDTH = 0.9, 2


def week_grid(page: BasePage, board: DayBoard, week: WeekResponse, *, mark: str) -> list[TaskRowDTO]:
    """Returns the ticked tasks. ``mark`` = part of the tick keys: another week or filter starts without ticks."""
    with ruled_grid(key=page.key("week")):
        names, *columns = st.columns(_widths(len(week.days)), vertical_alignment="center")
        names.markdown("**Người làm**")
        for column, day in zip(columns, week.days, strict=True):
            column.markdown(_day_title(day))
        return [task for row in week.rows for task in _person(page, board, week.days, row, mark)]


def _widths(days: int) -> list[float]:
    """Five days, or up to Sunday when somebody works then (BR-54)."""
    return [NAME_WIDTH, *([DAY_WIDTH] * days)]


def _day_title(day: WeekDayDTO) -> str:
    today = " :primary-badge[Hôm nay]" if day.is_today else ""
    holiday = f" :gray-badge[{md_escape(day.holiday_name)}]" if day.holiday_name else ""
    return f"**{day.label}** · {day_month(day.date)}{today}{holiday}"


def _person(
    page: BasePage, board: DayBoard, days: Sequence[WeekDayDTO], row: WeekRowDTO, mark: str
) -> list[TaskRowDTO]:
    ticked: list[TaskRowDTO] = []
    name, *columns = st.columns(_widths(len(row.cells)))
    name.markdown(f"**{md_escape(row.full_name)}**")
    for column, day, cell in zip(columns, days, row.cells, strict=True):
        off = bool(day.holiday_name)
        with column, board.day(cell.date, person=row.member_id, is_today=day.is_today, is_off=off):
            ticked += _cell(page, board, cell, mark, row.member_id)
    return ticked


def _cell(page: BasePage, board: DayBoard, cell: WeekCellDTO, mark: str, person: str) -> list[TaskRowDTO]:
    load = []
    if cell.hours > 0 or cell.overtime_hours:
        load.append(f":small[{hours_text(cell.hours)}/{hours_text(cell.limit_hours)} giờ]")
    if cell.overloaded:
        load.append(":red-badge[Quá tải]")
    if cell.overtime_hours:
        load.append(f":green-badge[Tăng ca {hours_text(cell.overtime_hours)} giờ]")
    if load:
        st.markdown(" ".join(load))
    return first_tasks(cell.tasks, lambda task: _task(page, board, task, mark, person))


def _task(page: BasePage, board: DayBoard, task: TaskRowDTO, mark: str, person: str) -> bool:
    """``person``: a task of several people is in the row of each (BR-41)."""
    title = md_escape(task.part_title)
    copy = f"{part_copy(task)}.{person}"
    due = f"hạn {day_month(task.due_date)}"
    if task.time_text:
        title = f"**{task.time_text}** {title}"
    if not task.part_open:
        title = f"~~{title}~~"
    if is_red(task):
        title, due = f":red[{title}]", f":red[{due}]"
    notes = [task.status.value, due]
    if warning := warning_text(task):
        notes.append(f":red[{warning}]")
    if task.clashes:
        notes.append(f":red[{CLASH}]")
    with board.task(task, person=person, gap=None):
        with st.container(horizontal=True, wrap=False, gap="xxsmall", vertical_alignment="center"):
            ticked = st.checkbox(
                task.part_title,
                label_visibility="collapsed",
                width="content",
                key=page.key(f"pick.{mark}.{task.id}{copy}"),
            )
            st.button(
                f":small[{title}]",
                type="tertiary",
                wrap=True,
                width="stretch",
                key=page.key(f"open.{task.id}{copy}"),
                on_click=open_dialog,
                args=(page, "detail"),
                kwargs={"task_id": task.id},
            )
        st.markdown(f":small[:gray[{' · '.join(notes)}]]")
    return ticked
