"""Screen 2, "Tháng": Monday to Friday, every task on its planned date (BR-33)."""

import streamlit as st

from backend.features.so_tasks.dto.common_dto import TaskRowDTO, TaskStatus
from backend.features.so_tasks.dto.week_dto import MonthDayDTO, MonthDTO
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.display import CATEGORY_COLORS, day_month, is_red, md_escape
from frontend.features.so_tasks.components.task_card import title_button

DAY_TASKS = 4


def month_grid(page: BasePage, month: MonthDTO, *, show_person: bool) -> None:
    for column, name in zip(st.columns(5, gap="xsmall"), range(2, 7), strict=True):
        column.markdown(f"**Thứ {name}**")
    for week in month.weeks:
        for column, day in zip(st.columns(5, gap="xsmall"), week, strict=True):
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
    label = md_escape(f"{task.assignee_name}: {task.title}" if show_person else task.title)
    if task.status == TaskStatus.DONE:
        label = f"~~{label}~~"
    color = "red" if is_red(task) else CATEGORY_COLORS[task.category]
    title_button(page, task, spot="month", label=f":small[:{color}[{label}]]")
