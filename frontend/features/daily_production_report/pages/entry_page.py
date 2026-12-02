"""Screen 1 - Nhập số theo ngành (landing page, URL: /thynguyen-daily-production-report)."""

from datetime import date
from decimal import Decimal

import streamlit as st

from backend.core.exceptions import AppError
from backend.core.gateway import gateway
from backend.features.daily_production_report import DailyProductionReportController
from backend.features.daily_production_report.dto.entry_dto import (
    EntryFormResponse,
    OpenEntryFormRequest,
    PreviewEntryRequest,
    ReadSewingFileRequest,
    SaveDyeingPlanRequest,
    SewingTemplateRequest,
    SubmitEntryRequest,
)
from frontend.core.base_page import BasePage
from frontend.core.components import (
    data_table,
    download_button,
    editable_table,
    file_upload,
    panel,
    show_error,
    stat_row,
)
from frontend.core.formatting import format_datetime, format_number
from frontend.features.daily_production_report.components.badges import report_status_badge, unit_status_badge
from frontend.features.daily_production_report.components.dialogs import no_production_dialog
from frontend.features.daily_production_report.components.entry_grid import (
    XM1VL,
    Values,
    calculated_rows,
    grid_columns,
    grid_frame,
    pending_edits,
    stored_values,
    values_from_records,
    values_with_edits,
)
from frontend.features.daily_production_report.components.flash import bump, set_flash, show_flash, version
from frontend.features.daily_production_report.components.labels import NO_PRODUCTION

PAGE = "EntryPage"


def _months_around(day: date) -> list[str]:
    """'YYYY-MM' of the 11 months before ``day``, its month and the next one."""
    index = day.year * 12 + day.month - 1
    return [f"{i // 12:04d}-{i % 12 + 1:02d}" for i in range(index - 11, index + 2)]


class EntryPage(BasePage):
    title = "Nhập số theo ngành"
    icon = "📝"
    menu_group = "Ngành"
    description = "Đơn vị điền số sản xuất trong ngày, ghi chú khi số vượt ngưỡng rồi gửi cho người duyệt."

    def render(self) -> None:
        show_flash(self.state, PAGE)
        feature = gateway.open(DailyProductionReportController)
        unit_key, date_key = self.key("unit"), self.key("date")
        preset = self.state.pop("preset.entry")
        if preset:
            st.session_state[unit_key], st.session_state[date_key] = preset
        try:
            form = feature.open_entry_form(
                OpenEntryFormRequest(
                    unit_code=st.session_state.get(unit_key), report_date=st.session_state.get(date_key)
                )
            )
        except AppError as exc:
            show_error(exc)
            st.session_state.pop(unit_key, None)
            return
        if form.unit_code is None or form.report_date is None:
            st.info(form.message or "Bạn chưa được phân đơn vị nào. Liên hệ người phụ trách báo cáo.", icon="ℹ️")
            return
        if st.session_state.get(unit_key) != form.unit_code:
            st.session_state[unit_key] = form.unit_code
        if st.session_state.get(date_key) is None:
            st.session_state[date_key] = form.report_date

        unit, day = self._header(form)
        self._notices(form)
        if form.is_dyeing_hcm:
            self._dyeing_plan(feature, form, day)
        if form.is_sewing:
            self._sewing_file(feature, unit, day)
        values, edited, has_breach = self._grid(feature, form, unit, day)
        templates, extra = self._notes(form, unit, day, has_breach)
        self._buttons(feature, form, unit, day, values, templates, extra, edited)

    # ---- blocks ----
    def _header(self, form: EntryFormResponse) -> tuple[str, date]:
        names = {u.code: u.name for u in form.allowed_units}
        latest = max(date.today(), form.report_date or date.today())
        with st.container(horizontal=True, gap="small", vertical_alignment="bottom"):
            unit = st.selectbox(
                "Đơn vị",
                options=list(names),
                format_func=lambda code: names.get(code, code),
                key=self.key("unit"),
                disabled=len(names) == 1,
                width=260,
            )
            day = st.date_input("Ngày báo cáo", max_value=latest, format="DD/MM/YYYY", key=self.key("date"), width=180)
            unit_status_badge(form.status_label)
            report_status_badge(form.report_status)
        parts = []
        if form.deadline:
            parts.append(f"Hạn gửi: {format_datetime(form.deadline)}")
        if form.first_submitted_at:
            parts.append(f"Gửi lần đầu: {format_datetime(form.first_submitted_at)}")
        if form.last_edited_at:
            by = f" ({form.last_edited_by})" if form.last_edited_by else ""
            parts.append(f"Sửa cuối: {format_datetime(form.last_edited_at)}{by}")
        if parts:
            st.caption(" · ".join(parts))
        chosen = day if isinstance(day, date) else form.report_date or date.today()
        return str(unit), chosen

    def _notices(self, form: EntryFormResponse) -> None:
        if form.is_rest_day:
            st.info("Ngày nghỉ - số được lưu nhưng không đưa vào báo cáo.", icon=":material/beach_access:")
        if form.return_reason:
            st.warning(f"Số bị trả lại: {form.return_reason}", icon=":material/undo:")
        if form.locked:
            st.info("Báo cáo ngày này đã duyệt, không sửa được.", icon=":material/lock:")
        if form.status == NO_PRODUCTION and form.no_production_reason:
            st.caption(f"Lý do không sản xuất: {form.no_production_reason}")
        if form.message and not (form.is_rest_day or form.return_reason or form.locked):
            st.info(form.message, icon=":material/info:")

    def _dyeing_plan(self, feature: DailyProductionReportController, form: EntryFormResponse, day: date) -> None:
        plan = form.dyeing_plan
        with st.expander("Mục tiêu tháng", expanded=plan is None, icon=":material/flag:"):
            months = _months_around(day)
            month = st.selectbox(
                "Tháng",
                options=months,
                index=11,
                format_func=lambda m: f"{m[5:]}/{m[:4]}",
                key=self.key(f"plan_month.{day:%Y-%m}"),
                width=200,
            )
            current = plan if plan is not None and plan.month == month else None
            if current is not None:
                stat_row(
                    [
                        ("Mục tiêu ngày - Nhuộm (kg)", format_number(current.daily_dyeing_kg)),
                        ("Mục tiêu ngày - Định hình (kg)", format_number(current.daily_presetting_kg)),
                        ("Mục tiêu ngày - Căng sấy (kg)", format_number(current.daily_finishing_kg)),
                        ("Mục tiêu ngày - Nhập kho (kg)", format_number(current.daily_inbound_kg)),
                    ]
                )
            with st.form(self.key(f"plan.{month}")):
                columns = st.columns(5)
                totals = []
                labels = (
                    ("dyeing", "Tổng nhuộm tháng (kg)", "dyeing_total_kg"),
                    ("presetting", "Tổng định hình tháng (kg)", "presetting_total_kg"),
                    ("finishing", "Tổng căng sấy tháng (kg)", "finishing_total_kg"),
                    ("inbound", "Tổng nhập kho tháng (kg)", "inbound_total_kg"),
                )
                for column, (name, label, attr) in zip(columns, labels, strict=False):
                    stored = getattr(current, attr) if current is not None else None
                    totals.append(
                        column.number_input(
                            label,
                            min_value=0,
                            step=1,
                            value=int(stored) if stored is not None else None,
                            placeholder="0",
                            key=self.key(f"plan.{month}.{name}"),
                        )
                    )
                days = columns[4].number_input(
                    "Số ngày làm việc",
                    min_value=0.0,
                    max_value=31.0,
                    step=0.5,
                    format="%.1f",
                    value=float(current.working_days) if current is not None else None,
                    placeholder="0",
                    key=self.key(f"plan.{month}.days"),
                )
                saved = st.form_submit_button("Lưu mục tiêu tháng", type="primary")
            if saved:
                dyeing, presetting, finishing, inbound = (Decimal(str(v or 0)) for v in totals)
                try:
                    result = feature.save_dyeing_plan(
                        SaveDyeingPlanRequest(
                            month=month,
                            dyeing_total_kg=dyeing,
                            presetting_total_kg=presetting,
                            finishing_total_kg=finishing,
                            inbound_total_kg=inbound,
                            working_days=Decimal(str(days or 0)),
                        )
                    )
                except AppError as exc:
                    show_error(exc)
                else:
                    set_flash(self.state, PAGE, result.message)
                    st.rerun()

    def _sewing_file(self, feature: DailyProductionReportController, unit: str, day: date) -> None:
        with panel(
            "Tải file số May",
            icon="📤",
            description='Tải file mẫu, điền số rồi chọn file: số được điền vào bảng, kiểm tra lại rồi bấm "Gửi số".',
        ):
            download_button(
                lambda: feature.download_sewing_template(SewingTemplateRequest(unit_code=unit)),
                label="Tải file mẫu",
                key=self.key(f"sew_tpl.{unit}"),
                file_name=f"mau-so-may-{unit}.xlsx",
            )
            file = file_upload("Chọn file số May", types=(".xlsx", ".xls"), key=self.key(f"sew_file.{unit}.{day}"))
            if file is None:
                return
            identity = (file.filename, len(file.content))
            if identity == self.state.get(f"sew_done.{unit}.{day}"):
                return
            try:
                result = feature.read_sewing_file(ReadSewingFileRequest(unit_code=unit, file=file))
            except AppError as exc:
                show_error(exc)
                return
            self.state.set(f"file_values.{unit}.{day}", dict(result.values))
            self.state.set(f"sew_done.{unit}.{day}", identity)
            bump(self.state, "grid")
            if result.message:
                st.toast(result.message, icon=":material/check:")

    def _grid(
        self, feature: DailyProductionReportController, form: EntryFormResponse, unit: str, day: date
    ) -> tuple[Values, bool, bool]:
        editor_key = self.key(f"grid.{unit}.{day}.{version(self.state, 'grid')}")
        file_values = self.state.get(f"file_values.{unit}.{day}")
        base = stored_values(form.rows)
        if file_values:
            base.update(file_values)
        edits = pending_edits(editor_key)
        values = values_with_edits(grid_frame(unit, form.rows, base), base, edits, unit)
        preview = feature.preview_entry(PreviewEntryRequest(unit_code=unit, report_date=day, values=values))
        frame = grid_frame(unit, preview.rows, base)
        order, disabled, config = grid_columns(unit)
        with panel("Số sản xuất", icon="🏭"):
            if unit == XM1VL:
                st.caption("Ô chung của XM1 VL (mục tiêu MO 8h, mục tiêu cắt, số cắt) điền ở cột Chuyền cũ.")
            if form.locked:
                data_table(frame, column_order=order, column_config=config, key=self.key(f"view.{unit}.{day}"))
                values = base
            else:
                records = editable_table(
                    frame, key=editor_key, column_order=order, disabled=disabled, column_config=config
                )
                values = values_from_records(records, base, unit)
            calculated = calculated_rows(preview.rows)
            if calculated:
                st.caption("Số do app tính")
                data_table(calculated, key=self.key(f"calc.{unit}.{day}"))
            for text in preview.breaches:
                st.markdown(f":red[:material/warning: {text}]")
        return values, bool(edits), bool(preview.breaches)

    def _notes(self, form: EntryFormResponse, unit: str, day: date, has_breach: bool) -> tuple[list[str], str]:
        ver = version(self.state, "grid")
        with panel("Ghi chú", icon="✍️"):
            templates = st.multiselect(
                "Câu ghi chú mẫu",
                options=form.note_templates,
                default=[t for t in form.selected_templates if t in form.note_templates],
                key=self.key(f"tpl.{unit}.{day}.{ver}"),
                placeholder="Chọn một hoặc nhiều câu",
                disabled=form.locked,
            )
            extra = st.text_area(
                "Ghi chú thêm (tiếng Anh)",
                value=form.extra_note,
                max_chars=1000,
                height=100,
                key=self.key(f"extra.{unit}.{day}.{ver}"),
                placeholder="Viết bằng tiếng Anh, không dấu",
                disabled=form.locked,
            )
            if has_breach and not templates and not (extra or "").strip():
                st.markdown(":red[**Bắt buộc ghi chú** vì có chỉ số vượt ngưỡng.]")
        return list(templates), extra or ""

    def _buttons(
        self,
        feature: DailyProductionReportController,
        form: EntryFormResponse,
        unit: str,
        day: date,
        values: Values,
        templates: list[str],
        extra: str,
        edited: bool,
    ) -> None:
        file_key = f"file_values.{unit}.{day}"

        def done(message: str) -> None:
            self.state.pop(file_key)
            bump(self.state, "grid")
            set_flash(self.state, PAGE, message)

        with st.container(horizontal=True, gap="small"):
            submit = st.button(
                "Lưu thay đổi" if form.already_submitted else "Gửi số",
                type="primary",
                icon=":material/send:",
                disabled=form.locked,
                key=self.key("submit"),
            )
            no_production = st.button(
                "Không sản xuất hôm nay", icon=":material/block:", disabled=form.locked, key=self.key("no_prod")
            )
        if submit:
            try:
                result = feature.submit_entry(
                    SubmitEntryRequest(
                        unit_code=unit,
                        report_date=day,
                        values=values,
                        selected_templates=templates,
                        extra_note=extra,
                        from_file=bool(self.state.get(file_key)) and not edited,
                    )
                )
            except AppError as exc:
                show_error(exc)
            else:
                done(result.message)
                st.rerun()
        if no_production:
            no_production_dialog(feature, unit, form.unit_name, day, self.key("dlg.no_prod"), done)
