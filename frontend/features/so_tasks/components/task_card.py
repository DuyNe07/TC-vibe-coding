"""One task as a card: what matters at a glance, its next statuses in one click, its planned date one day away."""

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import MoveMode, Priority, TaskRowDTO, TaskStatus
from backend.features.so_tasks.dto.task_dto import ChangeStatusRequest, MoveTasksRequest
from frontend.core.base_page import BasePage
from frontend.core.components import align_text
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import (
    CATEGORY_COLORS,
    CLASH,
    PLAN_AFTER_DUE,
    day_month,
    md_escape,
    today_vn,
)
from frontend.features.so_tasks.components.task_actions import change_status, move_tasks

# BR-31: the buttons of a card, by its status
NEXT_STEPS: dict[TaskStatus, tuple[tuple[TaskStatus, str], ...]] = {
    TaskStatus.TODO: ((TaskStatus.DOING, "Bắt đầu"), (TaskStatus.DONE, "Xong")),
    TaskStatus.DOING: ((TaskStatus.WAITING, "Chờ"), (TaskStatus.DONE, "Xong")),
    TaskStatus.WAITING: ((TaskStatus.DOING, "Làm tiếp"), (TaskStatus.DONE, "Xong")),
    TaskStatus.DONE: ((TaskStatus.DOING, "Mở lại"),),
    TaskStatus.CANCELLED: (),
}


def is_open(task: TaskRowDTO) -> bool:
    return task.status not in (TaskStatus.DONE, TaskStatus.CANCELLED)


def due_text(task: TaskRowDTO) -> str:
    """The deadline in words, red when late (Markdown)."""
    if task.status == TaskStatus.DONE:
        return ":green[Đã xong]"
    if task.is_late:
        return f":red[**Trễ {task.days_late} ngày**]"
    if task.due_date == today_vn():
        return "**Hạn hôm nay**"
    return f"Hạn {day_month(task.due_date)}"


def title_button(page: BasePage, task: TaskRowDTO, *, spot: str, label: str = "", copy: str = "") -> None:
    """The name opens the detail window. ``spot`` = where on the page, ``copy`` = whose copy: a task of several people is shown to each."""
    st.button(
        label or md_escape(task.title),
        type="tertiary",
        wrap=True,
        width="content",
        key=page.key(f"open.{spot}.{task.id}{copy}"),
        on_click=open_dialog,
        args=(page, "detail"),
        kwargs={"task_id": task.id},
    )


def task_card(
    page: BasePage, feature: SoTasksController, task: TaskRowDTO, *, locked: bool = False, copy: str = ""
) -> None:
    """``locked``: the buttons that change the task are off. ``copy``: see ``title_button``."""
    with st.container(border=True, gap="xxsmall"):
        high = " :red-badge[Ưu tiên cao]" if task.priority == Priority.HIGH and is_open(task) else ""
        st.markdown(f":{CATEGORY_COLORS[task.category]}-badge[{task.category.value}]{high}")
        with align_text("left", key=page.key(f"name.{task.id}{copy}")):
            title_button(page, task, spot="card", copy=copy)
        if task.project_name:
            st.caption(md_escape(task.project_name))
        if task.waiting_for:
            st.caption(f"Đang chờ: {md_escape(task.waiting_for)}")
        st.markdown(f":small[{due_text(task)} · {md_escape(task.people_names)}]")
        if task.step_count:
            _progress(task)
        if is_open(task):
            _planned_date(page, feature, task, locked, copy)
        if task.can_edit_plan:
            _steps(page, feature, task, locked, copy)


def _progress(task: TaskRowDTO) -> None:
    """BR-42."""
    st.progress(task.steps_done / task.step_count, text=f":small[{task.steps_done}/{task.step_count} bước xong]")
    if task.next_step and is_open(task):
        st.caption(f"Đang ở: {md_escape(task.next_step)}")


def _planned_date(page: BasePage, feature: SoTasksController, task: TaskRowDTO, locked: bool, copy: str) -> None:
    if task.plan_after_due:
        st.markdown(f":small[:red[{PLAN_AFTER_DUE}]]")
    if task.clashes:
        st.markdown(f":small[:red[{CLASH}]]")
    row = st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="xxsmall")
    when = f"Làm\u00a0{day_month(task.part_date)}" + (f", {task.time_text}" if task.time_text else "")
    if not task.can_edit_plan:
        row.markdown(f":small[{when}]", width="content")
        return
    row.button(
        f":small[{when}]",
        type="tertiary",
        width="content",
        help="Đổi ngày và giờ",
        disabled=locked,
        key=page.key(f"card.when.{task.id}{copy}"),
        on_click=open_dialog,
        args=(page, "move"),
        kwargs={"task": task},
    )
    with row.container(horizontal=True, wrap=False, width="content", gap="xxsmall"):  # both buttons stay together
        for mode, icon, help_text in (
            (MoveMode.PREVIOUS_DAY, ":material/remove:", "Làm sớm 1 ngày"),
            (MoveMode.NEXT_DAY, ":material/add:", "Lùi 1 ngày"),
        ):
            key = page.key(f"card.{mode.name}.{task.id}{copy}")
            if st.button("", icon=icon, help=help_text, disabled=locked, key=key):
                move_tasks(page, feature, MoveTasksRequest(mode=mode, task_ids=[task.id]))


def _steps(page: BasePage, feature: SoTasksController, task: TaskRowDTO, locked: bool, copy: str) -> None:
    with st.container(horizontal=True, gap="xsmall"):
        for status, label in NEXT_STEPS[task.status]:
            key = page.key(f"card.{status.name}.{task.id}{copy}")
            if st.button(label, width="stretch", disabled=locked, key=key):
                request = ChangeStatusRequest(task_ids=[task.id], status=status)
                change_status(page, feature, request)
