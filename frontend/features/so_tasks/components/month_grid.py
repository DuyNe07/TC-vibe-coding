"""Screen 2, "Tháng": Monday to Friday, every task on its planned date (BR-33)."""

import streamlit as st

from backend.features.so_tasks.dto.common_dto import TaskRowDTO
from backend.features.so_tasks.dto.week_dto import MonthDayDTO, MonthDTO
from frontend.core.base_page import BasePage
from frontend.core.components import ruled_grid
from frontend.features.so_tasks.components.day_board import DayBoard, first_tasks
from frontend.features.so_tasks.components.display import (
    day_month,
    is_red,
    md_escape,
    part_copy,
    weekday_text,
)
from frontend.features.so_tasks.components.task_card import title_button


def month_grid(page: BasePage, board: DayBoard, month: MonthDTO, *, show_person: bool) -> None:
    width = len(month.weeks[0])  # to Friday, or longer when somebody works at the weekend (BR-54)
    with ruled_grid(key=page.key("month")):
        for column, day in zip(st.columns(width), month.weeks[0], strict=True):
            column.markdown(f"**{weekday_text(day.date)}**", text_alignment="center")
        for week in month.weeks:
            for column, day in zip(st.columns(width), week, strict=True):
                off = not day.in_month or bool(day.holiday_name)
                with column, board.day(day.date, is_today=day.is_today, is_off=off):
                    _day(page, board, day, show_person)


def _day(page: BasePage, board: DayBoard, day: MonthDayDTO, show_person: bool) -> None:
    number = f"**{day_month(day.date)}**" if day.in_month else f":gray[{day_month(day.date)}]"
    today = " :primary-badge[Hôm nay]" if day.is_today else ""
    holiday = f" :gray-badge[{md_escape(day.holiday_name)}]" if day.holiday_name else ""
    st.markdown(f":small[{number}]{today}{holiday}")
    first_tasks(day.tasks, lambda task: _task(page, board, task, show_person))


def _task(page: BasePage, board: DayBoard, task: TaskRowDTO, show_person: bool) -> bool:
    label = md_escape(f"{task.people_names}: {task.part_title}" if show_person else task.part_title)
    if task.time_text:
        label = f"**{task.time_text}** {label}"
    if not task.part_open:
        label = f"~~{label}~~"
    if is_red(task):
        label = f":red[{label}]"
    clash = " :small[:red[(trùng giờ)]]" if task.clashes else ""
    with board.task(task):
        title_button(page, task, spot="month", label=f":small[{label}]{clash}", copy=part_copy(task))
    return False
