"""Windows about tasks: add, detail, reason of a move, confirm a cancellation. Opened by ``render_task_dialog``."""

from collections.abc import Callable, Sequence

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, TaskRowDTO, TaskStatus
from backend.features.so_tasks.dto.task_dto import (
    AddTaskRequest,
    ChangeStatusRequest,
    GetTaskRequest,
    MoveTasksRequest,
)
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import Window, open_dialog, take_dialog
from frontend.features.so_tasks.components.display import (
    CATEGORY_COLORS,
    PRIORITY_COLORS,
    STATUS_COLORS,
    date_text,
    md_escape,
    warnings_of,
)
from frontend.features.so_tasks.components.feedback import REASON_MAX, finish, guarded, plain_lines
from frontend.features.so_tasks.components.task_detail_tabs import (
    history_tab,
    info_tab,
    links_tab,
    notes_tab,
    step_list_tab,
)
from frontend.features.so_tasks.components.task_fields import EVERY_FIELD, TaskFields, task_fields

NAMES_SHOWN = 10

WindowBody = Callable[[Window, SoTasksController, FormOptionsDTO], None]


def render_task_dialog(
    page: BasePage,
    feature: SoTasksController,
    options: FormOptionsDTO,
    more: dict[str, WindowBody] | None = None,
) -> None:
    """Last line of a page: opens the window asked for in this run. ``more`` = windows of that page only."""
    window = take_dialog(page)
    if window is not None:
        {**WINDOWS, **(more or {})}[window.kind](window, feature, options)


def add_task_button(page: BasePage, options: FormOptionsDTO) -> None:
    if (options.is_member or options.is_manager) and st.button(
        "Thêm việc", type="primary", icon=":material/add:", key=page.key("add_task")
    ):
        open_dialog(page, "add")


@st.dialog("Thêm việc", width="large", icon=":material/add_task:")
def _add_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    start = TaskFields(
        **{"assignee_id": options.my_member_id, "planned_date": options.default_planned_date, **window.data}
    )
    fields = task_fields(
        options,
        start,
        key=window.key,
        editable=EVERY_FIELD if options.is_manager else EVERY_FIELD - {"assignee_id"},
        names=(options.my_name, ""),
        assign=True,
    )
    if not st.button("Lưu", type="primary", key=window.key("save")):
        return
    if fields.planned_date is None or fields.due_date is None:
        st.warning("Hãy chọn ngày kế hoạch và deadline.")
        return
    if fields.assignee_id is None:
        st.warning("Hãy chọn người làm.")
        return
    result = guarded(lambda: feature.add_task(AddTaskRequest(**vars(fields))))
    if result is not None:
        finish(window.page, result.message)


@st.dialog("Chi tiết việc", width="large", icon=":material/task:", on_dismiss="rerun")
def _detail_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    # BR-37: a page of the whole team says so, its windows then open every task to look at
    team_view = getattr(window.page, "team_view", False)
    request = GetTaskRequest(task_id=window.data["task_id"], team_view=team_view)
    detail = guarded(lambda: feature.get_task(request))
    if detail is None:
        return
    _detail_head(detail.task)
    info, steps, notes, links, history = st.tabs(
        ["Thông tin", "Các bước", "Tiến trình", "Đường dẫn", "Lịch sử đổi ngày"], key=window.key("tabs")
    )
    with info:
        info_tab(window, feature, detail)
    with steps:
        step_list_tab(window, feature, detail)
    with links:
        links_tab(window, feature, detail)
    with notes:
        notes_tab(window, feature, detail)
    with history:
        history_tab(window, detail)


def _detail_head(task: TaskRowDTO) -> None:
    st.markdown(f"#### {md_escape(task.title)}")
    with st.container(horizontal=True, gap="small"):
        st.badge(task.category.value, color=CATEGORY_COLORS[task.category])
        st.badge(task.status.value, color=STATUS_COLORS[task.status])
        st.badge(f"Ưu tiên {task.priority.value.lower()}", color=PRIORITY_COLORS[task.priority])
        for warning in warnings_of(task):
            st.badge(warning, color="red", icon=":material/warning:")
    parts = [
        f"Người tạo: {md_escape(task.created_by_name)}" if task.created_by_name else "",
        f"Số lần dời ngày: {task.move_count}",
        f"Ngày hoàn thành: {date_text(task.completed_date)}" if task.completed_date else "",
        f"Đang chờ: {md_escape(task.waiting_for)}" if task.waiting_for else "",
    ]
    st.caption(" · ".join(part for part in parts if part))


@st.dialog("Ngày mới nằm sau deadline", icon=":material/event_busy:")
def _reason_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    request: MoveTasksRequest = window.data["request"]
    st.markdown(plain_lines(window.data["message"]))
    reason = st.text_area("Lý do", max_chars=REASON_MAX, key=window.key("reason"))
    with st.container(horizontal=True, gap="small"):
        save = st.button("Dời ngày", type="primary", key=window.key("save"))
        close = st.button("Đóng", key=window.key("close"))
    if save:
        result = guarded(lambda: feature.move_tasks(request.model_copy(update={"reason": reason})))
        if result is not None:
            finish(window.page, result.message)
    if close:
        st.rerun()


@st.dialog("Hủy việc", icon=":material/cancel:")
def _cancel_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    titles: Sequence[str] = window.data["titles"]
    st.markdown(f"Hủy {len(titles)} việc dưới đây?")
    st.text("\n".join(titles[:NAMES_SHOWN]))
    if len(titles) > NAMES_SHOWN:
        st.caption(f"và {len(titles) - NAMES_SHOWN} việc khác")
    with st.container(horizontal=True, gap="small"):
        yes = st.button("Hủy việc", type="primary", key=window.key("yes"))
        no = st.button("Không", key=window.key("no"))
    if yes:
        request = ChangeStatusRequest(task_ids=window.data["task_ids"], status=TaskStatus.CANCELLED)
        result = guarded(lambda: feature.change_status(request))
        if result is not None:
            finish(window.page, result.message)
    if no:
        st.rerun()


@st.dialog("Còn bước chưa xong", icon=":material/checklist:")
def _steps_left_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    """BR-42."""
    request: ChangeStatusRequest = window.data["request"]
    st.markdown(plain_lines(window.data["message"]))
    st.caption("Các bước này vẫn được giữ là chưa xong.")
    with st.container(horizontal=True, gap="small"):
        yes = st.button("Vẫn kết thúc việc", type="primary", key=window.key("yes"))
        no = st.button("Không", key=window.key("no"))
    if yes:
        result = guarded(lambda: feature.change_status(request.model_copy(update={"leave_steps": True})))
        if result is not None:
            finish(window.page, result.message)
    if no:
        st.rerun()


WINDOWS: dict[str, WindowBody] = {
    "add": _add_window,
    "detail": _detail_window,
    "reason": _reason_window,
    "cancel": _cancel_window,
    "steps_left": _steps_left_window,
}
