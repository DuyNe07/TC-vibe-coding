"""Screen 4 - Báo cáo ngày (URL: /thynguyen-daily-production-report-bao-cao)."""

from datetime import date

import streamlit as st

from backend.core.exceptions import AppError
from backend.core.gateway import gateway
from backend.features.daily_production_report import DailyProductionReportController
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.report_dto import ListReportDaysRequest
from frontend.core.base_page import BasePage
from frontend.core.components import data_table, download_button, empty_state, panel, show_error
from frontend.core.formatting import format_datetime
from frontend.features.daily_production_report.components.badges import report_status_badge
from frontend.features.daily_production_report.components.report_view import render_report_sections


class DailyReportPage(BasePage):
    title = "Báo cáo ngày"
    icon = "📊"
    slug = "bao-cao"
    menu_group = "Báo cáo"
    description = "Xem và tải Excel báo cáo sản xuất đã duyệt của ngày bất kỳ."

    def render(self) -> None:
        feature = gateway.open(DailyProductionReportController)
        days = feature.list_report_days(ListReportDaysRequest(limit=30))
        if not days.rows:
            empty_state("Chưa có báo cáo nào được duyệt.", 'Báo cáo hiện ở đây sau khi người duyệt bấm "Duyệt".')
            return
        date_key = self.key("date")
        date_box = st.container()
        with panel("30 ngày gần nhất", icon="🗓️"):
            picked = data_table(
                [{"Ngày": r.report_date, "Trạng thái": r.status, "Người duyệt": r.approved_by} for r in days.rows],
                selection="single",
                key=self.key("days"),
                column_config={"Ngày": st.column_config.DateColumn("Ngày", format="DD/MM/YYYY")},
            )
        if picked:
            chosen = picked[0]["Ngày"]
            chosen = chosen.date() if hasattr(chosen, "date") and callable(chosen.date) else chosen
            if chosen != self.state.get("last_pick"):
                self.state.set("last_pick", chosen)
                st.session_state[date_key] = chosen
        if st.session_state.get(date_key) is None:
            st.session_state[date_key] = days.latest_viewable or days.rows[0].report_date
        with date_box, st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            day = st.date_input(
                "Ngày báo cáo",
                max_value=max(date.today(), st.session_state[date_key]),
                format="DD/MM/YYYY",
                key=date_key,
                width=180,
            )

        try:
            report = feature.get_daily_report(ReportDateRequest(report_date=day))
        except AppError as exc:
            show_error(exc)
            return
        if not report.viewable or report.is_rest_day or report.report_date is None:
            empty_state(report.message or "Báo cáo ngày này chưa được duyệt.")
            return
        report_day = report.report_date
        st.subheader(report.subject)
        with st.container(horizontal=True, gap="small", vertical_alignment="center"):
            report_status_badge(report.status, prefix="")
            if report.approved_by:
                st.caption(f"Duyệt bởi {report.approved_by} lúc {format_datetime(report.approved_at)}")
            download_button(
                lambda: feature.export_report_excel(ReportDateRequest(report_date=report_day)),
                label="Tải Excel",
                key=self.key("excel"),
                primary=True,
                file_name=f"bao-cao-san-xuat-{report_day:%Y-%m-%d}.xlsx",
            )
        render_report_sections(report, key_prefix=self.key(f"rep.{report_day}"))
