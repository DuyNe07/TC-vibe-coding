"""The calendar as a board: a task is dragged from one day to another (UC-05), in "Tháng" and in "Tuần"."""

import datetime as dt
from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from typing import Any

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import MoveMode, TaskRowDTO
from backend.features.so_tasks.dto.task_dto import MoveTasksRequest
from frontend.core.base_page import BasePage
from frontend.core.components import DragBoard
from frontend.features.so_tasks.components.display import CATEGORY_COLORS, part_copy
from frontend.features.so_tasks.components.submit import submit

DAY_TASKS = 4  # a day stays short: the others are one click away
LEGEND = " ".join(f":{color}-badge[{category.value}]" for category, color in CATEGORY_COLORS.items())
LEGEND += " · :red[chữ đỏ]: trễ hạn hoặc sau deadline"


def first_tasks(tasks: Sequence[TaskRowDTO], draw: Callable[[TaskRowDTO], bool]) -> list[TaskRowDTO]:
    """The first tasks of a day, the others behind "+N việc nữa". Returns those whose ``draw`` said True (ticked)."""
    ticked = [task for task in tasks[:DAY_TASKS] if draw(task)]
    if rest := tasks[DAY_TASKS:]:
        with st.popover(f"+{len(rest)} việc nữa", type="tertiary"):
            ticked += [task for task in rest if draw(task)]
    return ticked


class DayBoard:
    """``person``: the row of one person in "Tuần"; a task stays in its row, dragging never changes who does it."""

    def __init__(self, page: BasePage, name: str) -> None:
        self._page = page
        self._drag = DragBoard(page.key(name))
        self._days: dict[str, dt.date] = {}
        self._tasks: dict[str, TaskRowDTO] = {}

    def day(
        self, day: dt.date, *, person: str = "", is_today: bool = False, is_off: bool = False
    ) -> AbstractContextManager[None]:
        zone = f"{day.isoformat()}.{person}"
        self._days[zone] = day
        tone = "today" if is_today else "off" if is_off else None
        return self._drag.zone(zone, group=person, tone=tone, gap="xxsmall", height="stretch")

    def task(self, task: TaskRowDTO, *, person: str = "", **container: Any) -> AbstractContextManager[None]:
        card = f"{task.id}{part_copy(task)}.{person}"
        self._tasks[card] = task
        locked = not (task.can_edit_plan and task.part_open)
        return self._drag.card(card, locked=locked, tone=CATEGORY_COLORS[task.category], **container)

    def move_dropped(self, feature: SoTasksController) -> None:
        """After every day is drawn: the dropped task keeps its hours, the tasks in its way make room (BR-47)."""
        drop = self._drag.dropped()
        if drop is None:
            return
        task = self._tasks[drop.card]
        request = MoveTasksRequest(
            mode=MoveMode.PICK_DATE,
            task_ids=[] if task.step_id else [task.id],
            step_ids=[task.step_id] if task.step_id else [],
            target_date=self._days[drop.zone],
        )
        submit(self._page, feature, request, make_room=True)
