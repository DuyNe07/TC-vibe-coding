"""Bodies of the tabs of the window "Chi tiết việc"."""

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import TaskCategory, TaskRowDTO, TaskStatus
from backend.features.so_tasks.dto.task_dto import (
    AddLinkRequest,
    AddNoteRequest,
    ChangeStatusRequest,
    LinkDTO,
    RemoveLinkRequest,
    TaskDetailResponse,
    UpdateTaskRequest,
)
from frontend.core.components import data_table
from frontend.features.so_tasks.components.dialog_state import Window, rerun_window
from frontend.features.so_tasks.components.display import DATE_FORMAT, clock_cell, datetime_text, md_escape
from frontend.features.so_tasks.components.email_tab import email_tab
from frontend.features.so_tasks.components.feedback import (
    guarded,
    plain_lines,
)
from frontend.features.so_tasks.components.submit import submit
from frontend.features.so_tasks.components.task_actions import WAITING_MAX, change_status
from frontend.features.so_tasks.components.task_fields import TaskFields, task_fields
from frontend.features.so_tasks.components.task_steps import steps_tab

OWN_TASK_FIELDS = ("title", "description", "category", "project_id", "due_date", "priority", "estimated_hours")


# ---- Thông tin ----
def info_tab(window: Window, feature: SoTasksController, detail: TaskDetailResponse) -> None:
    task = detail.task
    if task.can_edit_plan:
        with st.container(border=True):
            _status(window, feature, task)
    stamp = window.page.state.opened_with(window.key("save"), task.data_stamp)
    fields = _fields(window, detail)
    if not task.can_edit_plan and not task.can_edit_all:
        st.caption("Bạn chỉ xem được việc này.")
        return
    if not task.can_edit_all:
        st.caption(
            "Việc được giao: bạn đổi được ngày kế hoạch và trạng thái. "
            "Thông tin khác hãy nhờ người tạo dự án, sếp hoặc trưởng team."
        )
    if st.button("Lưu", type="primary", key=window.key("save")):
        submit(
            window.page, feature, UpdateTaskRequest(task_id=task.id, data_stamp=stamp, **vars(fields)), in_window=True
        )


def _fields(window: Window, detail: TaskDetailResponse) -> TaskFields:
    task = detail.task
    recurring = task.category == TaskCategory.RECURRING
    editable = set(OWN_TASK_FIELDS) if task.can_edit_all else set()
    if recurring:
        editable -= {"category", "project_id"}
    if task.can_edit_all and detail.options.is_manager:
        editable.add("assignee_id")
    if task.can_edit_plan:
        editable |= {"planned_date", "start_time"}
        if task.estimated_hours is None:  # BR-50 nobody said how long it takes
            editable.add("estimated_hours")
    if task.step_id:
        editable -= {"planned_date", "start_time"}
        st.caption("Việc này đã xếp ngày cho từng bước. Đổi ngày và giờ ở phần Các bước.")
    if task.has_step_hours:
        editable.discard("estimated_hours")
    return task_fields(
        detail.options,
        TaskFields(**{name: getattr(task, name) for name in TaskFields.__dataclass_fields__}),
        key=window.key,
        categories=(TaskCategory.RECURRING,) if recurring else (TaskCategory.AD_HOC, TaskCategory.PROJECT),
        editable=editable,
        names=(task.assignee_name, task.project_name),
        assign=task.can_edit_all and any(p.id == task.project_id and p.can_assign for p in detail.options.projects),
    )


def _status(window: Window, feature: SoTasksController, task: TaskRowDTO) -> None:
    statuses = [s for s in TaskStatus if s != TaskStatus.CANCELLED or task.can_cancel or s == task.status]
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        status = st.selectbox(
            "Trạng thái",
            statuses,
            index=statuses.index(task.status),
            format_func=lambda s: s.value,
            width=200,
            key=window.key("status"),
        )
        waiting_for = ""
        if status == TaskStatus.WAITING:
            waiting_for = st.text_input(
                "Đang chờ ai, chờ gì", task.waiting_for, max_chars=WAITING_MAX, width=300, key=window.key("waiting")
            )
        clicked = st.button("Đổi trạng thái", key=window.key("change_status"))
    if status == TaskStatus.CANCELLED and task.status != TaskStatus.CANCELLED:
        if clicked:
            window.set_note("confirm_cancel", True)
        clicked = bool(window.note("confirm_cancel")) and _cancel_confirmed(window)
    else:
        window.pop_note("confirm_cancel")
    if clicked:
        request = ChangeStatusRequest(task_ids=[task.id], status=status, waiting_for=waiting_for)
        change_status(window.page, feature, request, in_window=True)


def _cancel_confirmed(window: Window) -> bool:
    st.warning("Hủy việc này? Việc sẽ không còn trong danh sách cần làm.")
    with st.container(horizontal=True, gap="small"):
        yes = st.button("Hủy việc", type="primary", key=window.key("cancel_yes"))
        no = st.button("Không", key=window.key("cancel_no"))
    if no:
        window.pop_note("confirm_cancel")
        rerun_window()
    return yes


# ---- small forms that keep the window open ----
def _done(window: Window, tab: str, message: str) -> None:
    """Empty the inputs of this tab, reload the window, show the message inside it."""
    window.page.state.forms_saved()  # the other tabs now show the saved data
    window.set_note(f"{tab}.count", window.note(f"{tab}.count", 0) + 1)
    window.set_note(f"{tab}.done", message)
    rerun_window()


def _show_done(window: Window, tab: str) -> None:
    if message := window.pop_note(f"{tab}.done"):
        st.success(plain_lines(message), icon=":material/check:")


# ---- Các bước ----
def step_list_tab(window: Window, feature: SoTasksController, detail: TaskDetailResponse) -> None:
    _show_done(window, "steps")
    steps_tab(window, feature, detail, lambda message: _done(window, "steps", message))


# ---- Email (BR-61) ----
def mail_tab(window: Window, feature: SoTasksController, detail: TaskDetailResponse) -> None:
    _show_done(window, "email")
    email_tab(window, feature, detail, lambda message: _done(window, "email", message))


# ---- Đường dẫn ----
def links_tab(window: Window, feature: SoTasksController, detail: TaskDetailResponse) -> None:
    _show_done(window, "links")
    if not detail.links:
        st.caption("Chưa có đường dẫn nào.")
    for link in detail.links:
        _link(window, feature, link)
    if not detail.can_add_link:
        return
    number = window.note("links.count", 0)
    left, right = st.columns([1, 2])
    name = left.text_input("Tên gợi nhớ", max_chars=100, key=window.key(f"link_name.{number}"))
    address = right.text_input(
        "Địa chỉ", max_chars=2000, placeholder="https://... hoặc D:\\...", key=window.key(f"link_address.{number}")
    )
    if st.button("Thêm đường dẫn", icon=":material/add_link:", key=window.key("add_link")):
        request = AddLinkRequest(task_id=detail.task.id, name=name, address=address)
        result = guarded(lambda: feature.add_link(request))
        if result is not None:
            _done(window, "links", result.message)


def _link(window: Window, feature: SoTasksController, link: LinkDTO) -> None:
    with st.container(border=True, gap="small"):
        if link.is_web:
            st.link_button(
                md_escape(link.name), link.address, icon=":material/open_in_new:", key=window.key(f"open.{link.id}")
            )
        else:
            st.text(link.name)
            st.code(link.address, language=None, wrap_lines=True)
            st.caption("Chép đường dẫn rồi mở trong cửa sổ thư mục trên máy.")
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.caption(f"{md_escape(link.added_by)} · {datetime_text(link.added_at)}")
            removed = st.button(
                "Gỡ",
                disabled=not link.can_remove,
                help="Chỉ người đã thêm, sếp hoặc trưởng team gỡ được",
                key=window.key(f"remove.{link.id}"),
            )
        if removed:
            result = guarded(lambda: feature.remove_link(RemoveLinkRequest(link_id=link.id)))
            if result is not None:
                window.set_note("links.done", result.message)
                rerun_window()


# ---- Tiến trình (BR-43) ----
def notes_tab(window: Window, feature: SoTasksController, detail: TaskDetailResponse) -> None:
    _show_done(window, "notes")
    if detail.can_add_note:
        _new_note(window, feature, detail.task.id)
    if not detail.notes:
        st.caption("Chưa ghi nhận gì.")
    for note in detail.notes:
        with st.container(border=True, gap="xsmall"):
            st.caption(f"{md_escape(note.author)} · {datetime_text(note.written_at)}")
            if note.is_auto:
                st.markdown(f":material/check_circle: {md_escape(note.content)}")
            else:
                st.text(note.content)


def _new_note(window: Window, feature: SoTasksController, task_id: str) -> None:
    number = window.note("notes.count", 0)
    content = st.text_area(
        "Ghi nhận tiến trình",
        placeholder="Ví dụ: đã nhập 30/80 mã, còn chờ số hóa chất",
        max_chars=2000,
        key=window.key(f"note.{number}"),
    )
    if st.button("Gửi ghi chú", icon=":material/send:", key=window.key("add_note")):
        result = guarded(lambda: feature.add_note(AddNoteRequest(task_id=task_id, content=content)))
        if result is not None:
            _done(window, "notes", result.message)


# ---- Lịch sử đổi ngày ----
def history_tab(window: Window, detail: TaskDetailResponse) -> None:
    with_steps = any(change.step_title for change in detail.history)
    with_times = any(change.old_time or change.new_time for change in detail.history)
    data_table(
        [
            {
                "Lúc đổi": datetime_text(change.changed_at),
                "Người đổi": change.changed_by,
                "Loại ngày": change.kind.value,
                **({"Bước": change.step_title} if with_steps else {}),
                "Ngày cũ": change.old_date,
                **({"Giờ cũ": clock_cell(change.old_time)} if with_times else {}),
                "Ngày mới": change.new_date,
                **({"Giờ mới": clock_cell(change.new_time)} if with_times else {}),
                "Lý do": change.reason,
                "Đã hoàn tác": "Có" if change.is_undone else "",
            }
            for change in detail.history
        ],
        column_config={name: st.column_config.DateColumn(format=DATE_FORMAT) for name in ("Ngày cũ", "Ngày mới")},
        empty_message="Chưa đổi ngày lần nào.",
        key=window.key("history"),
    )
