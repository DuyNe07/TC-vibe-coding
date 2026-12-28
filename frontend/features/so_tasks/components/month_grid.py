"""Screen 2, "Tháng": Monday to Friday, every task on its planned date (BR-33)."""

import streamlit as st

from backend.features.so_tasks.dto.common_dto import TaskRowDTO
from backend.features.so_tasks.dto.week_dto import MonthDayDTO, MonthDTO
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.display import (
    CATEGORY_COLORS,
    day_month,
    is_red,
    md_escape,
    part_copy,
    weekday_text,
)
from frontend.features.so_tasks.components.task_card import title_button

DAY_TASKS = 4


def month_grid(page: BasePage, month: MonthDTO, *, show_person: bool) -> None:
    width = len(month.weeks[0])  # to Friday, or longer when somebody works at the weekend (BR-54)
    for column, day in zip(st.columns(width, gap="xsmall"), month.weeks[0], strict=True):
        column.markdown(f"**{weekday_text(day.date)}**")
    for week in month.weeks:
        for column, day in zip(st.columns(width, gap="xsmall"), week, strict=True):
            with column, st.container(border=True, gap="xxsmall", height="stretch"):
                _day(page, day, show_person)


def _day(page: BasePage, day: MonthDayDTO, show_person: bool) -> None:
    number = f"**{day_month(day.date)}**" if day.in_month else f":gray[{day_month(day.date)}]"
    today = " :primary-badge[Hôm nay]" if day.is_today else ""
    holiday = f" :gray-badge[{md_escape(day.holiday_name)}]" if day.holiday_name else ""
    st.markdown(f"{number}{today}{holiday}")
    for task in day.tasks[:DAY_TASKS]:
        _task(page, task, show_person)
    rest = day.tasks[DAY_TASKS:]
    if rest:
        with st.popover(f"+{len(rest)} việc nữa", type="tertiary"):
            for task in rest:
                _task(page, task, show_person)


def _task(page: BasePage, task: TaskRowDTO, show_person: bool) -> None:
    label = md_escape(f"{task.people_names}: {task.part_title}" if show_person else task.part_title)
    if task.time_text:
        label = f"**{task.time_text}** {label}"
    if not task.part_open:
        label = f"~~{label}~~"
    color = "red" if is_red(task) else CATEGORY_COLORS[task.category]
    clash = " :small[:red[(trùng giờ)]]" if task.clashes else ""
    title_button(page, task, spot="month", label=f":small[:{color}[{label}]]{clash}", copy=part_copy(task))
