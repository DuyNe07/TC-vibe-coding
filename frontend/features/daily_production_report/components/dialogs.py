"""Confirmation pop-ups (Không sản xuất, Trả lại, Duyệt, Mở lại, Lưu lịch sử).

Each one: inputs -> "Xác nhận" / "Huỷ". On "Xác nhận" the use case runs; a business error stays inside the pop-up,
a success calls ``done(message)`` (the page remembers the message and refreshes its tables) and closes it.
"""

from collections.abc import Callable
from datetime import date

import streamlit as st

from backend.core.exceptions import AppError
from backend.features.daily_production_report import DailyProductionReportController
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.entry_dto import NoProductionRequest
from backend.features.daily_production_report.dto.history_dto import HistoryFileRequest
from backend.features.daily_production_report.dto.report_dto import ReopenReportRequest
from backend.features.daily_production_report.dto.status_dto import ReturnEntryRequest
from frontend.core.components import show_error
from frontend.features.daily_production_report.components.labels import day_text

Done = Callable[[str], None]


def _buttons(key: str) -> tuple[bool, bool]:
    with st.container(horizontal=True, gap="small"):
        confirm = st.button("Xác nhận", type="primary", key=f"{key}.ok")
        cancel = st.button("Huỷ", key=f"{key}.cancel")
    return confirm, cancel


def _run(action: Callable[[], str], done: Done) -> None:
    try:
        message = action()
    except AppError as exc:
        show_error(exc)
        return
    done(message)
    st.rerun()


@st.dialog("Không sản xuất hôm nay", icon=":material/block:")
def no_production_dialog(
    feature: DailyProductionReportController, unit_code: str, unit_name: str, report_date: date, key: str, done: Done
) -> None:
    st.markdown(f"Đơn vị **{unit_name}** - ngày **{day_text(report_date)}**")
    reason = st.text_area("Lý do (tiếng Anh)", max_chars=500, key=f"{key}.reason")
    confirm, cancel = _buttons(key)
    if cancel:
        st.rerun()
    if confirm:
        _run(
            lambda: (
                feature.report_no_production(
                    NoProductionRequest(unit_code=unit_code, report_date=report_date, reason=reason or "")
                ).message
            ),
            done,
        )


@st.dialog("Trả lại số", icon=":material/undo:")
def return_dialog(
    feature: DailyProductionReportController, unit_code: str, unit_name: str, report_date: date, key: str, done: Done
) -> None:
    st.markdown(f"Trả lại số của **{unit_name}** ngày **{day_text(report_date)}** để đơn vị sửa.")
    reason = st.text_area("Lý do trả lại", max_chars=500, key=f"{key}.reason")
    confirm, cancel = _buttons(key)
    if cancel:
        st.rerun()
    if confirm:
        _run(
            lambda: (
                feature.return_entry(
                    ReturnEntryRequest(report_date=report_date, unit_code=unit_code, reason=reason or "")
                ).message
            ),
            done,
        )


@st.dialog("Duyệt báo cáo", icon=":material/verified:")
def approve_dialog(feature: DailyProductionReportController, report_date: date, key: str, done: Done) -> None:
    st.markdown(f"Duyệt báo cáo ngày **{day_text(report_date)}**? Sau khi duyệt các đơn vị không sửa được số.")
    confirm, cancel = _buttons(key)
    if cancel:
        st.rerun()
    if confirm:
        _run(lambda: feature.approve_report(ReportDateRequest(report_date=report_date)).message, done)


@st.dialog("Mở lại báo cáo", icon=":material/lock_open:")
def reopen_dialog(feature: DailyProductionReportController, report_date: date, key: str, done: Done) -> None:
    st.markdown("Mở lại để các đơn vị sửa số. Báo cáo tạm ẩn khỏi màn hình Báo cáo ngày.")
    reason = st.text_area("Lý do mở lại", max_chars=500, key=f"{key}.reason")
    confirm, cancel = _buttons(key)
    if cancel:
        st.rerun()
    if confirm:
        _run(
            lambda: feature.reopen_report(ReopenReportRequest(report_date=report_date, reason=reason or "")).message,
            done,
        )


@st.dialog("Lưu lịch sử", icon=":material/save:")
def history_dialog(
    feature: DailyProductionReportController,
    request: HistoryFileRequest,
    counts: tuple[int, int, int],
    key: str,
    done: Done,
) -> None:
    new, overwrite, errors = counts
    st.markdown(
        f"Lưu **{new + overwrite}** dòng hợp lệ (thêm mới {new}, ghi đè {overwrite}); {errors} dòng lỗi bị bỏ qua."
    )
    confirm, cancel = _buttons(key)
    if cancel:
        st.rerun()
    if confirm:

        def save() -> str:
            with st.spinner("Đang lưu..."):
                return feature.commit_history(request).message

        _run(save, done)
