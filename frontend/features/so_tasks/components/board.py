"""Tasks as cards in columns (Screens 1 and 3)."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import TaskRowDTO, TaskStatus
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import STATUS_COLORS
from frontend.features.so_tasks.components.task_card import task_card

STEP = 15  # BR-35: cards shown first, and added by every "Xem thêm"
LANES_PER_ROW = 5
LANE_CARDS, LANE_HEIGHT = 2, 620  # a lane with more cards scrolls inside this height (px)
BOARD_STATUSES = (TaskStatus.TODO, TaskStatus.DOING, TaskStatus.WAITING, TaskStatus.DONE)


@dataclass(frozen=True)
class Lane:
    code: str
    title: str  # Markdown
    tasks: Sequence[TaskRowDTO]
    note: str = ""  # Markdown, under the title
    add: dict[str, Any] | None = field(default=None)  # what "Thêm việc" fills in; None = no button
    personal: bool = False  # the lane of one person: a task of several people is in several lanes


def status_lanes(tasks: Sequence[TaskRowDTO], *, add: dict[str, Any] | None) -> list[Lane]:
    return [
        Lane(
            code=status.name,
            title=f":{STATUS_COLORS[status]}[●] **{status.value}**",
            tasks=[t for t in tasks if t.status == status],
            add=add if status == TaskStatus.TODO else None,
        )
        for status in BOARD_STATUSES
    ]


def board(page: BasePage, feature: SoTasksController, lanes: Sequence[Lane], *, locked: bool = False) -> None:
    for first in range(0, len(lanes), LANES_PER_ROW):
        row = lanes[first : first + LANES_PER_ROW]
        for column, lane in zip(st.columns(len(row), gap="small"), row, strict=True):
            with column, st.container(border=True, height="stretch", gap="small"):
                _lane(page, feature, lane, locked)


def limit_of(page: BasePage, name: str) -> int:
    return page.state.get(f"shown.{type(page).__name__}.{name}", STEP)


def more_button(page: BasePage, name: str, total: int) -> None:
    """ "Xem thêm" while something is left."""
    shown = limit_of(page, name)
    if total > shown:
        st.button(
            f"Xem thêm ({total - shown})",
            key=page.key(f"more.{name}"),
            on_click=page.state.set,
            args=(f"shown.{type(page).__name__}.{name}", shown + STEP),
        )


def _lane(page: BasePage, feature: SoTasksController, lane: Lane, locked: bool) -> None:
    st.markdown(f"{lane.title} · {len(lane.tasks)}")
    if lane.note:
        st.markdown(lane.note)
    if not lane.tasks:
        st.caption("Không có việc")
    height = LANE_HEIGHT if len(lane.tasks) > LANE_CARDS else "content"
    with st.container(height=height, border=False, gap="small"):
        for task in lane.tasks[: limit_of(page, lane.code)]:
            task_card(page, feature, task, locked=locked, copy=f".{lane.code}" if lane.personal else "")
        more_button(page, lane.code, len(lane.tasks))
    if lane.add is not None:
        st.button(
            "Thêm việc",
            icon=":material/add:",
            type="tertiary",
            disabled=locked,
            key=page.key(f"add.{lane.code}"),
            on_click=open_dialog,
            args=(page, "add"),
            kwargs=lane.add,
        )
