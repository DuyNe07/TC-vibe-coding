"""Tab "Email" of the window "Chi tiết việc": the mail one step sends, shared by several tasks (BR-60 .. BR-62)."""

from collections.abc import Callable
from typing import Any

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.email_dto import (
    EmailAction,
    EmailActionDTO,
    EmailStatus,
    MailPartDTO,
    MailPartKind,
    TaskEmailDTO,
)
from backend.features.so_tasks.dto.task_dto import TaskDetailResponse, UpdateTaskRequest
from frontend.core.components import editable_table
from frontend.features.so_tasks.components.dialog_state import Window, rerun_window
from frontend.features.so_tasks.components.display import date_text, datetime_text, md_escape
from frontend.features.so_tasks.components.feedback import attempt, plain_lines, show_problem
from frontend.features.so_tasks.components.mail_parts import SUBJECT_MAX, mail_preview, parts_editor
from frontend.features.so_tasks.components.task_fields import TaskFields

EMAIL_CONFIRM = "EMAIL_CONFIRM"  # code of the backend error that asks "send now?" (BR-62)
ASK = "email.ask"
BLANK_ROWS = 3
YES = {EmailAction.SEND: "Gửi ngay", EmailAction.OUTLOOK: "Đã gửi rồi"}


def email_tab(
    window: Window, feature: SoTasksController, detail: TaskDetailResponse, done: Callable[[str], None]
) -> None:
    """``done(message)`` = reload the window with this message."""
    email = detail.email
    _head(email)
    if email.can_send:
        typed = _typed(window, email)
        _buttons(window, feature, detail, typed, done)
    elif email.status == EmailStatus.TODO:
        st.caption("Bạn chỉ xem được email này.")
    if email.preview is not None:
        note = " :small[:gray[(cập nhật sau khi Lưu nháp)]]" if email.can_send else ""
        st.markdown(f"**{'Xem trước' if email.status == EmailStatus.TODO else 'Nội dung đã gửi'}**{note}")
        mail_preview(email.preview, key=window.key("email_preview"))


def _head(email: TaskEmailDTO) -> None:
    st.markdown(f"**{md_escape(email.template_name)}** · ngày gửi {date_text(email.step_date)}")
    if email.status != EmailStatus.TODO:
        st.success(
            f"{email.status.value}: {md_escape(email.sent_by)}, {datetime_text(email.sent_at)}",
            icon=":material/mark_email_read:",
        )
    if len(email.titles) > 1:
        names = ", ".join(md_escape(title) for title in email.titles)
        st.caption(
            f"Một email dùng chung cho {len(email.titles)} việc: {names}. Gửi một lần là xong bước này của cả nhóm."
        )
    if email.previous_at:
        st.caption(f"Kỳ trước: {md_escape(email.previous_by)} gửi lúc {datetime_text(email.previous_at)}")


# ---- typing ----
def _typed(window: Window, email: TaskEmailDTO) -> dict[str, Any]:
    count = window.note("email.count", 0)  # typed values start afresh after every saved change

    def key(name: str) -> str:
        return window.key(f"email_{name}.{count}")

    tables = [p for p in email.parts if p.kind == MailPartKind.TABLE]
    links = [p for p in email.parts if p.kind == MailPartKind.LINK]
    values, rows, addresses = {}, {}, {}
    if email.fields or tables or links:
        st.markdown("**Điền cho kỳ này**")
    for number, field in enumerate(email.fields):
        label = md_escape(field.name[:1].upper() + field.name[1:])
        values[field.name] = st.text_input(label, field.value, key=key(f"value.{number}"))
    for part in tables:
        rows[part.id] = _table(part, email.tables.get(part.id, []), key(f"table.{part.id}"))
    for part in links:
        addresses[part.id] = st.text_input(
            f"Địa chỉ của đường dẫn: {md_escape(part.text)}",
            email.links.get(part.id) or part.address,
            placeholder="https://...",
            key=key(f"link.{part.id}"),
        )
    with st.expander("Sửa người nhận, tiêu đề, nội dung của kỳ này"):
        st.caption("Chỉ đổi email kỳ này, mẫu gốc giữ nguyên.")
        to = st.text_area("Người nhận", "; ".join(email.to), height=68, key=key("to"))
        cc = st.text_area("Cc", "; ".join(email.cc), height=68, key=key("cc"))
        subject = st.text_input("Tiêu đề email", email.subject, max_chars=SUBJECT_MAX, key=key("subject"))
        parts = parts_editor(window, f"email.parts.{count}", email.parts, addresses=False)
    return {
        "to": to,
        "cc": cc,
        "subject": subject,
        "parts": parts,
        "values": values,
        "tables": rows,
        "links": addresses,
    }


def _table(part: MailPartDTO, stored: list[list[str]], key: str) -> list[list[str]]:
    st.markdown(f":small[Bảng {md_escape(', '.join(part.columns))} (chép từ Excel rồi dán vào ô đầu tiên)]")
    width = len(part.columns)
    lines = [[*line[:width], *[""] * (width - len(line))] for line in stored]
    shown = editable_table(
        [dict(zip(part.columns, line, strict=True)) for line in lines or [[""] * width] * BLANK_ROWS],
        key=key,
        columns=part.columns,
        column_config={name: st.column_config.TextColumn(default="") for name in part.columns},
        allow_add_delete=True,
    )
    return [["" if row.get(name) is None else str(row[name]) for name in part.columns] for row in shown]


# ---- buttons ----
def _buttons(
    window: Window,
    feature: SoTasksController,
    detail: TaskDetailResponse,
    typed: dict[str, Any],
    done: Callable[[str], None],
) -> None:
    form = window.key(f"email_to.{window.note('email.count', 0)}")
    stamp = window.page.state.opened_with(form, detail.email.data_stamp)

    def press(action: EmailAction, *, confirmed: bool = False) -> None:
        window.set_note(ASK, None)
        email = EmailActionDTO(action=action, confirmed=confirmed, data_stamp=stamp, **typed)
        task = {name: getattr(detail.task, name) for name in TaskFields.__dataclass_fields__}
        request = UpdateTaskRequest(task_id=detail.task.id, **task, email=email)
        result, problem = attempt(lambda: feature.update_task(request))
        if result is not None:
            done(result.message)
        elif problem.code == EMAIL_CONFIRM:
            window.set_note(ASK, (action, typed, problem.message))
            rerun_window()
        else:
            show_problem(problem)

    asked = window.note(ASK)
    if asked is not None and asked[1] == typed:  # something else was typed meanwhile: ask again
        action, _, message = asked
        st.warning(plain_lines(message), icon=":material/outgoing_mail:")
        with st.container(horizontal=True, gap="small"):
            yes = st.button(YES[action], type="primary", key=window.key("email_yes"))
            no = st.button("Không", key=window.key("email_no"))
        if yes:
            press(action, confirmed=True)
        if no:
            window.set_note(ASK, None)
            rerun_window()
        return
    with st.container(horizontal=True, gap="small"):
        for action, icon in (
            (EmailAction.SEND, ":material/send:"),
            (EmailAction.DRAFT, ":material/save:"),
            (EmailAction.TEST, ":material/forward_to_inbox:"),
            (EmailAction.OUTLOOK, ":material/mark_email_read:"),
            (EmailAction.RESET, ":material/restart_alt:"),
        ):
            if action == EmailAction.RESET and not detail.email.is_edited:
                continue
            kind = "primary" if action == EmailAction.SEND else "secondary"
            if st.button(action.value, type=kind, icon=icon, key=window.key(f"email.{action.name}")):
                press(action)
