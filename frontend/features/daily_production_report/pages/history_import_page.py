"""Screen 6 - Đưa lịch sử cũ vào (URL: /thynguyen-daily-production-report-lich-su)."""

from datetime import date

import streamlit as st

from backend.core.gateway import gateway
from backend.features.daily_production_report import DailyProductionReportController
from backend.features.daily_production_report.dto.history_dto import (
    EmptyRequest,
    HistoryFileKind,
    HistoryFileRequest,
    HistoryResult,
)
from frontend.core.base_page import BasePage
from frontend.core.components import data_table, download_button, file_upload, panel, stat_row
from frontend.features.daily_production_report.components.dialogs import history_dialog
from frontend.features.daily_production_report.components.flash import set_flash, show_flash
from frontend.features.daily_production_report.components.labels import day_text

PAGE = "HistoryImportPage"
FIRST_YEAR = 2026
VALID = (HistoryResult.NEW.value, HistoryResult.OVERWRITE.value)


class HistoryImportPage(BasePage):
    title = "Đưa lịch sử cũ vào"
    icon = "🗂️"
    slug = "lich-su"
    menu_group = "Người duyệt"
    description = "Đưa số các ngày từ 01/01/2026 vào app từ file mẫu hoặc file cũ của ngành."

    def render(self) -> None:
        show_flash(self.state, PAGE)
        feature = gateway.open(DailyProductionReportController)
        with panel(
            "Bước 1 · Tải file mẫu lịch sử", icon="📄", description="11 sheet, mỗi đơn vị một sheet, mỗi dòng một ngày."
        ):
            download_button(
                lambda: feature.download_history_template(EmptyRequest()),
                label="Tải file mẫu lịch sử",
                key=self.key("tpl"),
                file_name="mau-lich-su-bao-cao-san-xuat.xlsx",
            )

        this_year = max(date.today().year, FIRST_YEAR)
        with panel("Bước 2 · Chọn file", icon="📤"):
            kind = st.selectbox("Loại file", options=list(HistoryFileKind), format_func=str, key=self.key("kind"))
            year = this_year
            if kind == HistoryFileKind.KNITTING:
                year = int(
                    st.number_input(
                        "Năm", min_value=FIRST_YEAR, max_value=this_year, value=this_year, step=1, key=self.key("year")
                    )
                )
            file = file_upload("Chọn file Excel", types=(".xlsx", ".xls"), key=self.key(f"file.{kind}"))
        if file is None:
            return

        request = HistoryFileRequest(file_kind=kind, year=year, file=file)
        with st.spinner("Đang kiểm tra..."):
            result = feature.preview_history(request)  # file errors are shown by the page frame
        with panel("Bước 3 · Kết quả kiểm tra", icon="🔎"):
            period = f"{day_text(result.date_from)} - {day_text(result.date_to)}" if result.date_from else "-"
            stat_row(
                [
                    ("Tổng dòng", result.total),
                    ("Thêm mới", result.new),
                    ("Ghi đè", result.overwrite),
                    ("Lỗi", result.errors),
                    ("Từ ngày - đến ngày", period),
                ]
            )
            only_errors = st.toggle("Chỉ hiện dòng lỗi", key=self.key("only_errors"), disabled=result.errors == 0)
            rows = [r for r in result.rows if r.result not in VALID] if only_errors else result.rows
            data_table(
                [{"Đơn vị": r.unit_name, "Ngày": r.report_date, "Kết quả": r.result, "Lý do": r.reason} for r in rows],
                column_config={
                    "Ngày": st.column_config.DateColumn("Ngày", format="DD/MM/YYYY"),
                    "Lý do": st.column_config.TextColumn("Lý do", width="large"),
                },
                empty_message="File không có dòng nào.",
                key=self.key("result"),
            )
            count = result.new + result.overwrite
            if st.button(f"Lưu {count} dòng hợp lệ", type="primary", disabled=count == 0, key=self.key("commit")):
                history_dialog(
                    feature,
                    request,
                    (result.new, result.overwrite, result.errors),
                    self.key("dlg.history"),
                    lambda message: set_flash(self.state, PAGE, message),
                )
