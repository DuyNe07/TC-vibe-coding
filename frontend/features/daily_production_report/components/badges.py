"""Coloured status badges (unit status of a day, report status)."""

import streamlit as st

_UNIT_STATUS = {
    "Đã gửi": ("green", ":material/check:"),
    "Gửi trễ": ("orange", ":material/schedule:"),
    "Không sản xuất": ("gray", ":material/block:"),
    "Trả lại": ("red", ":material/undo:"),
    "Chưa gửi": ("blue", ":material/hourglass_empty:"),
    "Quá hạn": ("red", ":material/error:"),
}
_REPORT_STATUS = {
    "Đang nhận số": ("blue", ":material/inbox:"),
    "Đã duyệt": ("green", ":material/verified:"),
    "Lịch sử": ("violet", ":material/history:"),
}


def unit_status_badge(label: str) -> None:
    if not label:
        return
    color, icon = _UNIT_STATUS.get(label, ("gray", None))
    st.badge(label, color=color, icon=icon)


def report_status_badge(label: str | None, prefix: str = "Báo cáo: ") -> None:
    if not label:
        return
    color, icon = _REPORT_STATUS.get(label, ("gray", None))
    st.badge(f"{prefix}{label}", color=color, icon=icon)
