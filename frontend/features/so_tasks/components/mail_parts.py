"""The content of a prepared mail: typed part by part (BR-59), and shown as it will go out (BR-60)."""

from collections.abc import Sequence
from uuid import uuid4

import streamlit as st

from backend.features.so_tasks.dto.email_dto import (
    FilledMailDTO,
    MailBlockDTO,
    MailPartDTO,
    MailPartKind,
    RunKind,
    TextRunDTO,
)
from frontend.core.components import data_table
from frontend.features.so_tasks.components.dialog_state import Window, rerun_window
from frontend.features.so_tasks.components.display import md_escape, md_text

TEXT_MAX = 4000
SUBJECT_MAX = 200
RUN_COLORS = {RunKind.AUTO: "blue", RunKind.TYPED: "green", RunKind.MISSING: "red"}
ICONS = {
    MailPartKind.TEXT: ":material/notes:",
    MailPartKind.HEADING: ":material/title:",
    MailPartKind.TABLE: ":material/table:",
    MailPartKind.LINK: ":material/link:",
}


def new_part(kind: MailPartKind) -> MailPartDTO:
    return MailPartDTO(id=uuid4().hex[:8], kind=kind)


# ---- typing ----
def parts_editor(window: Window, name: str, parts: Sequence[MailPartDTO], *, addresses: bool) -> list[MailPartDTO]:
    """``name`` = one mail of this window: its list of parts is kept until the window closes. ``addresses``: also the
    addresses of the links (typed somewhere else for the mail of one period)."""
    listed: list[MailPartDTO] | None = window.note(name)
    if listed is None:
        listed = list(parts) or [new_part(MailPartKind.TEXT)]
        window.set_note(name, listed)
    typed = [_part(window, name, listed, number, addresses) for number in range(len(listed))]
    st.markdown(":small[Thêm phần nội dung]")
    with st.container(horizontal=True, gap="small"):
        for kind in ICONS:
            if st.button(kind.value, icon=ICONS[kind], key=window.key(f"{name}.add.{kind.name}")):
                _keep(window, name, [*listed, new_part(kind)])
    return typed


def _keep(window: Window, name: str, parts: list[MailPartDTO]) -> None:
    window.set_note(name, parts)
    rerun_window()


def _part(window: Window, name: str, listed: list[MailPartDTO], number: int, addresses: bool) -> MailPartDTO:
    part = listed[number]

    def key(what: str) -> str:
        return window.key(f"{name}.{what}.{part.id}")

    with st.container(border=True, gap="small"):
        with st.container(horizontal=True, vertical_alignment="center", gap="xsmall"):
            st.markdown(f":small[**Phần {number + 1}** · {part.kind.value}]")
            for icon, what, other in ((":material/arrow_upward:", "up", -1), (":material/arrow_downward:", "down", 1)):
                place = number + other
                if st.button("", icon=icon, disabled=not 0 <= place < len(listed), key=key(what)):
                    moved = list(listed)
                    moved[number], moved[place] = moved[place], moved[number]
                    _keep(window, name, moved)
            if st.button("Xóa", icon=":material/delete:", disabled=len(listed) == 1, key=key("remove")):
                _keep(window, name, [p for p in listed if p.id != part.id])
        if part.kind == MailPartKind.TABLE:
            columns = st.text_input(
                "Tên các cột, cách nhau bằng dấu chấm phẩy",
                "; ".join(part.columns),
                placeholder="Ngành; Doanh thu; Ghi chú",
                key=key("columns"),
            )
            return part.model_copy(update={"columns": [c.strip() for c in columns.split(";") if c.strip()]})
        if part.kind == MailPartKind.TEXT:
            text = st.text_area("Nội dung", part.text, height=140, max_chars=TEXT_MAX, key=key("text"))
            return part.model_copy(update={"text": text})
        label = "Tên hiện trong email" if part.kind == MailPartKind.LINK else "Tiêu đề mục"
        text = st.text_input(label, part.text, max_chars=SUBJECT_MAX, key=key("text"))
        address = part.address
        if part.kind == MailPartKind.LINK and addresses:
            address = st.text_input(
                "Địa chỉ (để trống nếu mỗi kỳ một địa chỉ)", address, placeholder="https://...", key=key("address")
            )
        return part.model_copy(update={"text": text, "address": address})


# ---- as it goes out ----
def mail_preview(mail: FilledMailDTO, *, key: str) -> None:
    with st.container(border=True, gap="small"):
        st.markdown(f"**Đến:** {md_escape('; '.join(mail.to))}")
        if mail.cc:
            st.markdown(f"**Cc:** {md_escape('; '.join(mail.cc))}")
        st.markdown(f"**Tiêu đề:** {_runs(mail.subject)}")
        st.divider()
        for number, block in enumerate(mail.blocks):
            _block(block, f"{key}.{number}")
        st.caption('Cuối email luôn có thêm dòng "Email tự động từ app" kèm đường dẫn mở ứng dụng.')
    st.caption(":blue-background[Ngày ứng dụng tự điền] · :green-background[Bạn đã điền] · :red-background[Còn thiếu]")


def _runs(runs: Sequence[TextRunDTO]) -> str:
    return "".join(
        md_text(run.text) if run.kind == RunKind.PLAIN else f":{RUN_COLORS[run.kind]}-background[{md_text(run.text)}]"
        for run in runs
    )


def _block(block: MailBlockDTO, key: str) -> None:
    text = _runs(block.runs)
    if block.kind == MailPartKind.HEADING:
        st.markdown(f"##### {text}")
    elif block.kind == MailPartKind.TABLE:
        if block.rows:
            data_table([dict(zip(block.columns, row, strict=True)) for row in block.rows], key=key)
        else:
            st.markdown(f":red-background[Bảng {md_escape(', '.join(block.columns))}: chưa có dòng nào]")
    elif block.kind == MailPartKind.LINK:
        st.markdown(f"[{text}](<{block.address}>)" if block.address else f"{text} :red-background[chưa có địa chỉ]")
    else:
        st.markdown(text)
