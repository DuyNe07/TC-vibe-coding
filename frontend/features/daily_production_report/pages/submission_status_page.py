"""Screen 2 - Theo dõi gửi số (URL: /thynguyen-daily-production-report-theo-doi)."""

from datetime import date

import streamlit as st

from backend.core.gateway import gateway
from backend.features.daily_production_report import DailyProductionReportController
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from frontend.core.base_page import BasePage
from frontend.core.components import data_table, empty_state, stat_row
from frontend.core.formatting import format_datetime
from frontend.features.daily_production_report.components.badges import report_status_badge
from frontend.features.daily_production_report.components.dialogs import return_dialog
from frontend.features.daily_production_report.components.flash import set_flash, show_flash
from frontend.features.daily_production_report.components.labels import (
    RETURNABLE,
    STATUS_APPROVED,
    STATUS_HISTORY,
    UNIT_COUNT,
)
from frontend.features.daily_production_report.pages.approval_page import ApprovalPage
from frontend.features.daily_production_report.pages.entry_page import EntryPage

PAGE = "SubmissionStatusPage"
VISIBLE = ["Đơn vị", "Tình trạng", "Giờ gửi đầu", "Giờ sửa cuối", "Người gửi", "Vượt ngưỡng", "Lý do trả lại"]


class SubmissionStatusPage(BasePage):
    title = "Theo dõi gửi số"
    icon = "📡"
    slug = "theo-doi"
    menu_group = "Người duyệt"
    description = "Xem đơn vị nào đã gửi, gửi trễ, chưa gửi số để nhắc; trả lại số khi cần."

    def render(self) -> None:
        show_flash(self.state, PAGE)
        feature = gateway.open(DailyProductionReportController)
        date_key = self.key("date")
        data = feature.get_submission_status(ReportDateRequest(report_date=st.session_state.get(date_key)))
        if st.session_state.get(date_key) is None:
            st.session_state[date_key] = data.report_date

        with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            day = st.date_input(
                "Ngày báo cáo",
                max_value=max(date.today(), data.report_date),
                format="DD/MM/YYYY",
                key=date_key,
                width=180,
            )
            report_status_badge(data.report_status)
            if data.deadline:
                st.caption(f"Hạn gửi: {format_datetime(data.deadline)}")
        if data.message and not data.is_rest_day:
            st.info(data.message, icon=":material/info:")

        rows = [
            {
                "unit_code": row.unit_code,
                "Đơn vị": row.unit_name,
                "Tình trạng": row.status_label,
                "Giờ gửi đầu": row.first_submitted_at,
                "Giờ sửa cuối": row.last_edited_at,
                "Người gửi": row.last_edited_by,
                "Vượt ngưỡng": "Có" if row.has_breach else "Không",
                "Lý do trả lại": row.return_reason,
            }
            for row in data.rows
        ]
        config = {
            "Giờ gửi đầu": st.column_config.DatetimeColumn("Giờ gửi đầu", format="HH:mm DD/MM/YYYY"),
            "Giờ sửa cuối": st.column_config.DatetimeColumn("Giờ sửa cuối", format="HH:mm DD/MM/YYYY"),
            "Lý do trả lại": st.column_config.TextColumn("Lý do trả lại", width="large"),
        }

        if data.is_rest_day:
            st.info("Ngày nghỉ - không có báo cáo", icon=":material/beach_access:")
            sent = [row for row in rows if row["Tình trạng"] in RETURNABLE]
            if not sent:
                empty_state("Chưa có đơn vị nào gửi số ngày này.")
                return
            data_table(sent, column_order=VISIBLE, column_config=config, key=self.key(f"rest.{day}"))
            return

        counts = data.counts
        stat_row(
            [
                ("Đã gửi", f"{counts.get('Đã gửi', 0)}/{UNIT_COUNT}"),
                ("Gửi trễ", f"{counts.get('Gửi trễ', 0)}/{UNIT_COUNT}"),
                ("Không sản xuất", f"{counts.get('Không sản xuất', 0)}/{UNIT_COUNT}"),
                ("Trả lại", f"{counts.get('Trả lại', 0)}/{UNIT_COUNT}"),
                ("Chưa gửi / Quá hạn", f"{counts.get('Chưa gửi', 0) + counts.get('Quá hạn', 0)}/{UNIT_COUNT}"),
            ]
        )
        picked_rows = data_table(
            rows,
            selection="single",
            key=self.key(f"pick.{day}"),
            column_order=VISIBLE,
            column_config=config,
            empty_message="Chưa có đơn vị nào.",
        )
        picked = picked_rows[0] if picked_rows else None
        st.caption("Chọn một dòng để trả lại số hoặc nhập thay.")

        locked = data.report_status in (STATUS_APPROVED, STATUS_HISTORY)
        can_return = picked is not None and picked["Tình trạng"] in RETURNABLE and not locked
        with st.container(horizontal=True, gap="small"):
            back = st.button("Trả lại", icon=":material/undo:", disabled=not can_return, key=self.key("return"))
            replace = st.button("Nhập thay", icon=":material/edit:", disabled=picked is None, key=self.key("replace"))
            view = st.button("Xem báo cáo", icon=":material/description:", key=self.key("view"))
        if back and picked is not None:
            return_dialog(
                feature,
                picked["unit_code"],
                picked["Đơn vị"],
                data.report_date,
                self.key("dlg.return"),
                lambda message: set_flash(self.state, PAGE, message),
            )
        if replace and picked is not None:
            self.state.set("preset.entry", (picked["unit_code"], data.report_date))
            self.go_to(EntryPage)
        if view:
            self.state.set("preset.approval", data.report_date)
            self.go_to(ApprovalPage)
