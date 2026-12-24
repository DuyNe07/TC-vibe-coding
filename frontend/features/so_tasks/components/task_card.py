"""One task as a card: what matters at a glance, its next statuses in one click, its planned date one day away."""

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import MoveMode, Priority, TaskRowDTO, TaskStatus
from backend.features.so_tasks.dto.task_dto import ChangeStatusRequest, MoveTasksRequest
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import (
    CATEGORY_COLORS,
    PLAN_AFTER_DUE,
    day_month,
    md_escape,
    today_vn,
)
from frontend.features.so_tasks.components.feedback import finish, guarded
from frontend.features.so_tasks.components.task_actions import move_tasks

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


def title_button(page: BasePage, task: TaskRowDTO, *, spot: str, label: str = "") -> None:
    """The name opens the detail window. ``spot`` = where on the page: one task may be shown twice."""
    st.button(
        label or md_escape(task.title),
        type="tertiary",
        wrap=True,
        width="content",
        key=page.key(f"open.{spot}.{task.id}"),
        on_click=open_dialog,
        args=(page, "detail"),
        kwargs={"task_id": task.id},
    )


def task_card(page: BasePage, feature: SoTasksController, task: TaskRowDTO, *, locked: bool = False) -> None:
    """``locked``: the buttons that change the task are off."""
    with st.container(border=True, gap="xxsmall"):
        high = " :red-badge[Ưu tiên cao]" if task.priority == Priority.HIGH and is_open(task) else ""
        st.markdown(f":{CATEGORY_COLORS[task.category]}-badge[{task.category.value}]{high}")
        title_button(page, task, spot="card")
        if task.project_name:
            st.caption(md_escape(task.project_name))
        if task.waiting_for:
            st.caption(f"Đang chờ: {md_escape(task.waiting_for)}")
        st.markdown(f":small[{due_text(task)} · {md_escape(task.assignee_name)}]")
        if is_open(task):
            _planned_date(page, feature, task, locked)
        if task.can_edit_plan:
            _steps(page, feature, task, locked)


def _planned_date(page: BasePage, feature: SoTasksController, task: TaskRowDTO, locked: bool) -> None:
    if task.plan_after_due:
        st.markdown(f":small[:red[{PLAN_AFTER_DUE}]]")
    row = st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="xxsmall")
    day = day_month(task.planned_date)
    row.markdown(f":small[Làm\u00a0{day}]", width="content")
    if not task.can_edit_plan:
        return
    with row.container(horizontal=True, wrap=False, width="content", gap="xxsmall"):  # both buttons stay together
        for mode, icon, help_text in (
            (MoveMode.PREVIOUS_DAY, ":material/remove:", "Làm sớm 1 ngày"),
            (MoveMode.NEXT_DAY, ":material/add:", "Lùi 1 ngày"),
        ):
            if st.button("", icon=icon, help=help_text, disabled=locked, key=page.key(f"card.{mode.name}.{task.id}")):
                move_tasks(page, feature, MoveTasksRequest(mode=mode, task_ids=[task.id]))


def _steps(page: BasePage, feature: SoTasksController, task: TaskRowDTO, locked: bool) -> None:
    with st.container(horizontal=True, gap="xsmall"):
        for status, label in NEXT_STEPS[task.status]:
            if st.button(label, width="stretch", disabled=locked, key=page.key(f"card.{status.name}.{task.id}")):
                request = ChangeStatusRequest(task_ids=[task.id], status=status)
                result = guarded(lambda request=request: feature.change_status(request))
                if result is not None:
                    finish(page, result.message)
