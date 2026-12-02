"""Screen 3 - Duyệt và soạn mail (URL: /thynguyen-daily-production-report-duyet)."""

from collections.abc import Callable
from datetime import date

import streamlit as st

from backend.core.exceptions import AppError
from backend.core.gateway import gateway
from backend.features.daily_production_report import DailyProductionReportController
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.report_dto import (
    DailyReportResponse,
    ReportSectionDTO,
    SaveSectionNoteRequest,
)
from frontend.core.base_page import BasePage
from frontend.core.components import data_table, download_button, section_title, show_error
from frontend.core.formatting import format_datetime
from frontend.features.daily_production_report.components.badges import report_status_badge
from frontend.features.daily_production_report.components.dialogs import approve_dialog, reopen_dialog
from frontend.features.daily_production_report.components.flash import bump, set_flash, show_flash, version
from frontend.features.daily_production_report.components.labels import STATUS_APPROVED, STATUS_RECEIVING
from frontend.features.daily_production_report.components.report_view import render_report_sections

PAGE = "ApprovalPage"


class ApprovalPage(BasePage):
    title = "Duyệt và soạn mail"
    icon = "✅"
    slug = "duyet"
    menu_group = "Người duyệt"
    description = "Xem báo cáo 6 phần, sửa ghi chú, duyệt và chép nội dung mail để gửi."

    def render(self) -> None:
        show_flash(self.state, PAGE)
        feature = gateway.open(DailyProductionReportController)
        date_key = self.key("date")
        preset = self.state.pop("preset.approval")
        if preset:
            st.session_state[date_key] = preset
        try:
            report = feature.get_daily_report(ReportDateRequest(report_date=st.session_state.get(date_key)))
        except AppError as exc:
            show_error(exc)
            report = DailyReportResponse(report_date=st.session_state.get(date_key) or date.today())
        if st.session_state.get(date_key) is None and report.report_date is not None:
            st.session_state[date_key] = report.report_date

        with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            st.date_input(
                "Ngày báo cáo",
                max_value=max(date.today(), report.report_date or date.today()),
                format="DD/MM/YYYY",
                key=date_key,
                width=180,
            )
            report_status_badge(report.status, prefix="")
        captions = []
        if report.approved_by:
            captions.append(f"Duyệt bởi {report.approved_by} lúc {format_datetime(report.approved_at)}")
        if report.reopen_reason:
            captions.append(
                f"Mở lại bởi {report.reopened_by} lúc {format_datetime(report.reopened_at)}: {report.reopen_reason}"
            )
        if captions:
            st.caption(" · ".join(captions))

        if report.is_rest_day or not report.viewable or report.report_date is None:
            if report.message:
                st.info(report.message, icon=":material/info:")
            return
        day = report.report_date
        if report.missing_units:
            st.warning(
                "Còn đơn vị chưa gửi số hoặc đang bị trả lại: " + ", ".join(report.missing_units),
                icon=":material/pending:",
            )

        def done(message: str) -> None:
            bump(self.state, "notes")
            set_flash(self.state, PAGE, message)

        with st.container(horizontal=True, gap="small"):
            approve = reopen = False
            if report.status in (STATUS_RECEIVING, ""):
                approve = st.button(
                    "Duyệt báo cáo", type="primary", icon=":material/verified:", key=self.key("approve")
                )
            if report.status == STATUS_APPROVED:
                reopen = st.button("Mở lại", icon=":material/lock_open:", key=self.key("reopen"))
            download_button(
                lambda: feature.export_report_excel(ReportDateRequest(report_date=day)),
                label="Tải Excel",
                key=self.key("excel"),
                file_name=f"bao-cao-san-xuat-{day:%Y-%m-%d}.xlsx",
            )
        if approve:
            approve_dialog(feature, day, self.key("dlg.approve"), done)
        if reopen:
            reopen_dialog(feature, day, self.key("dlg.reopen"), done)

        tab_report, tab_mail, tab_log = st.tabs(
            ["Báo cáo 6 phần", "Nội dung mail", "Nhật ký"], key=self.key("tabs"), on_change="rerun"
        )
        with tab_report:
            if tab_report.open:
                st.markdown(f"**{report.subject}**")
                editable = report.status == STATUS_RECEIVING
                render_report_sections(
                    report,
                    key_prefix=self.key(f"rep.{day}"),
                    note_box=(lambda section: self._note_box(feature, day, section, done)) if editable else None,
                )
        with tab_mail:
            if tab_mail.open:
                self._mail(feature, day)
        with tab_log:
            if tab_log.open:
                log = feature.list_action_log(ReportDateRequest(report_date=day))
                data_table(
                    [
                        {
                            "Thời gian": row.at,
                            "Người": row.username,
                            "Việc": row.action,
                            "Đơn vị": row.unit_name,
                            "Chi tiết": row.detail,
                        }
                        for row in log.rows
                    ],
                    column_config={
                        "Thời gian": st.column_config.DatetimeColumn("Thời gian", format="HH:mm DD/MM/YYYY"),
                        "Chi tiết": st.column_config.TextColumn("Chi tiết", width="large"),
                    },
                    empty_message="Chưa có thao tác nào trong ngày này.",
                    key=self.key(f"log.{day}"),
                )

    def _note_box(
        self,
        feature: DailyProductionReportController,
        day: date,
        section: ReportSectionDTO,
        done: Callable[[str], None],
    ) -> None:
        n = section.number
        text = st.text_area(
            f"Ghi chú phần {section.name}",
            value=section.note,
            max_chars=3000,
            height=120,
            key=self.key(f"note.{day}.{n}.{version(self.state, 'notes')}"),
        )
        with st.container(horizontal=True, gap="small"):
            save = st.button("Lưu ghi chú", icon=":material/save:", key=self.key(f"save_note.{n}"))
            reset = st.button(
                "Lấy lại ghi chú của ngành",
                icon=":material/restart_alt:",
                disabled=not section.note_edited,
                key=self.key(f"reset_note.{n}"),
            )
        if save or reset:
            try:
                result = feature.save_section_note(
                    SaveSectionNoteRequest(report_date=day, section_number=n, text=(text or "") if save else None)
                )
            except AppError as exc:
                show_error(exc)
            else:
                done(result.message)
                st.rerun()

    def _mail(self, feature: DailyProductionReportController, day: date) -> None:
        mail = feature.get_mail_content(ReportDateRequest(report_date=day))
        if not mail.can_copy:
            st.info(mail.message or "Duyệt báo cáo trước khi chép nội dung mail.", icon=":material/lock:")
            if mail.body:
                st.text_area(
                    "Xem trước nội dung mail",
                    value=mail.body,
                    height=400,
                    disabled=True,
                    key=self.key(f"mail_preview.{day}"),
                )
            return
        section_title("Chép tiêu đề", icon="📋")
        st.code(mail.subject, language=None, wrap_lines=True)
        section_title("Chép nội dung mail", icon="📋")
        st.code(mail.body, language=None, wrap_lines=True, height=480)
        st.caption(
            "Bấm biểu tượng chép ở góc trên bên phải của ô, rồi dán vào Outlook. "
            "Nếu bảng bị mất khung khi dán, gửi kèm file Excel."
        )
