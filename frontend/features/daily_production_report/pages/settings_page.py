"""Screen 5 - Cài đặt (URL: /thynguyen-daily-production-report-cai-dat)."""

import math
from datetime import date, datetime
from typing import Any

import pandas as pd
import streamlit as st

from backend.core.exceptions import AppError
from backend.core.gateway import gateway
from backend.features.daily_production_report import DailyProductionReportController
from backend.features.daily_production_report.dto.settings_dto import (
    EmptyRequest,
    FixedTargetRowDTO,
    HolidayRowDTO,
    MailSettingsDTO,
    NoteTemplateRowDTO,
    SaveFixedTargetsRequest,
    SaveHolidaysRequest,
    SaveNoteTemplatesRequest,
    SaveThresholdsRequest,
    SettingsResponse,
    ThresholdRowDTO,
)
from frontend.core.base_page import BasePage
from frontend.core.components import data_table, editable_table, show_error
from frontend.features.daily_production_report.components.entry_grid import to_decimal
from frontend.features.daily_production_report.components.flash import bump, set_flash, show_flash, version
from frontend.features.daily_production_report.components.labels import ALL_UNITS, UNIT_NAMES, unit_name

PAGE = "SettingsPage"
FIRST_YEAR = 2026


def _as_date(value: Any) -> date | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _number(value: Any) -> float:
    return float(value) if value is not None else math.nan


class SettingsPage(BasePage):
    title = "Cài đặt"
    icon = "⚙️"
    slug = "cai-dat"
    menu_group = "Người duyệt"
    description = "Mục tiêu cố định, ngưỡng ghi chú, câu ghi chú mẫu, ngày lễ và nội dung mail."

    def render(self) -> None:
        show_flash(self.state, PAGE)
        feature = gateway.open(DailyProductionReportController)
        settings = feature.get_settings(EmptyRequest())
        tabs = st.tabs(
            ["Người nhập số", "Mục tiêu cố định", "Ngưỡng ghi chú", "Câu ghi chú mẫu", "Ngày lễ", "Nội dung mail"],
            key=self.key("tabs"),
            on_change="rerun",
        )
        users, targets, thresholds, templates, holidays, mail = tabs
        with users:
            if users.open:
                st.info(
                    "Người nhập số của mỗi đơn vị được quản trị viên cấp trên trang phân quyền: tích ô của đơn vị "
                    '(ví dụ "Sợi 4") cho người đó. Người được tích "Người duyệt" nhập được mọi đơn vị.',
                    icon=":material/group:",
                )
        with targets:
            if targets.open:
                self._targets(feature, settings)
        with thresholds:
            if thresholds.open:
                self._thresholds(feature, settings)
        with templates:
            if templates.open:
                self._templates(feature, settings)
        with holidays:
            if holidays.open:
                self._holidays(feature, settings)
        with mail:
            if mail.open:
                self._mail(feature, settings)

    # ---- helpers ----
    def _run_save(self, action: Any, tab: str) -> None:
        """Run a save use case: success -> message + fresh tables; error -> message under the button."""
        try:
            result = action()
        except AppError as exc:
            show_error(exc)
            return
        bump(self.state, tab)
        set_flash(self.state, PAGE, result.message)
        st.rerun()

    # ---- tabs ----
    def _targets(self, feature: DailyProductionReportController, settings: SettingsResponse) -> None:
        today = date.today()
        rows = settings.targets
        frame = pd.DataFrame(
            {
                "unit_code": pd.Series([r.unit_code for r in rows], dtype="object"),
                "item_code": pd.Series([r.item_code for r in rows], dtype="object"),
                "item_label": pd.Series([r.item_label for r in rows], dtype="object"),
                "Đơn vị": pd.Series([r.unit_name or unit_name(r.unit_code) for r in rows], dtype="object"),
                "Chỉ tiêu": pd.Series([r.item_label for r in rows], dtype="object"),
                "Giá trị đang dùng": pd.Series([_number(r.value) for r in rows], dtype="float64"),
                "Áp dụng từ": pd.Series([r.effective_from for r in rows], dtype="object"),
                "Người sửa": pd.Series([r.updated_by for r in rows], dtype="object"),
                "Giá trị mới": pd.Series([math.nan for _ in rows], dtype="float64"),
                "Áp dụng từ ngày": pd.Series([today for _ in rows], dtype="object"),
            }
        )
        records = editable_table(
            frame,
            key=self.key(f"targets.{version(self.state, 'targets')}"),
            column_order=[
                "Đơn vị",
                "Chỉ tiêu",
                "Giá trị đang dùng",
                "Áp dụng từ",
                "Người sửa",
                "Giá trị mới",
                "Áp dụng từ ngày",
            ],
            disabled=[
                "unit_code",
                "item_code",
                "item_label",
                "Đơn vị",
                "Chỉ tiêu",
                "Giá trị đang dùng",
                "Áp dụng từ",
                "Người sửa",
            ],
            column_config={
                "Giá trị đang dùng": st.column_config.NumberColumn("Giá trị đang dùng", format="localized"),
                "Áp dụng từ": st.column_config.DateColumn("Áp dụng từ", format="DD/MM/YYYY"),
                "Giá trị mới": st.column_config.NumberColumn("Giá trị mới", min_value=0, format="localized"),
                "Áp dụng từ ngày": st.column_config.DateColumn(
                    "Áp dụng từ ngày", format="DD/MM/YYYY", min_value=date(FIRST_YEAR, 1, 1)
                ),
            },
        )
        st.caption('Điền "Giá trị mới" ở dòng cần đổi; giá trị cũ vẫn dùng cho các ngày trước ngày áp dụng.')
        if st.button("Lưu mục tiêu", type="primary", key=self.key("save_targets")):
            changed = [
                FixedTargetRowDTO(
                    unit_code=r["unit_code"],
                    item_code=r["item_code"],
                    item_label=r["item_label"] or "",
                    value=to_decimal(r["Giá trị mới"]),
                    effective_from=_as_date(r["Áp dụng từ ngày"]) or today,
                )
                for r in records
                if r.get("Giá trị mới") is not None
            ]
            if not changed:
                st.toast("Chưa có giá trị mới nào.", icon=":material/info:")
            else:
                self._run_save(lambda: feature.save_fixed_targets(SaveFixedTargetsRequest(rows=changed)), "targets")

        with st.expander("Lịch sử thay đổi", key=self.key("hist_exp"), on_change="rerun") as history:
            if history.open:
                names = sorted(
                    {f"{r.unit_name or unit_name(r.unit_code)} - {r.item_label}" for r in settings.target_history}
                )
                if not names:
                    st.caption("Chưa có thay đổi.")
                    return
                chosen = st.selectbox("Chỉ tiêu", options=names, key=self.key("hist_item"))
                data_table(
                    [
                        {
                            "Đơn vị": r.unit_name or unit_name(r.unit_code),
                            "Chỉ tiêu": r.item_label,
                            "Giá trị": _number(r.value),
                            "Áp dụng từ": r.effective_from,
                            "Người sửa": r.updated_by,
                        }
                        for r in settings.target_history
                        if f"{r.unit_name or unit_name(r.unit_code)} - {r.item_label}" == chosen
                    ],
                    column_config={
                        "Giá trị": st.column_config.NumberColumn("Giá trị", format="localized"),
                        "Áp dụng từ": st.column_config.DateColumn("Áp dụng từ", format="DD/MM/YYYY"),
                    },
                    empty_message="Chưa có thay đổi.",
                    key=self.key("hist_table"),
                )

    def _thresholds(self, feature: DailyProductionReportController, settings: SettingsResponse) -> None:
        rows = settings.thresholds
        frame = pd.DataFrame(
            {
                "key": pd.Series([r.key or r.rule_code for r in rows], dtype="object"),
                "rule_code": pd.Series([r.rule_code for r in rows], dtype="object"),
                "Mã": pd.Series([r.rule_code for r in rows], dtype="object"),
                "Đơn vị": pd.Series([r.unit_name for r in rows], dtype="object"),
                "Chỉ số": pd.Series([r.indicator for r in rows], dtype="object"),
                "So sánh": pd.Series([r.comparison for r in rows], dtype="object"),
                "Giá trị": pd.Series([_number(r.value) for r in rows], dtype="float64"),
                "Tính theo": pd.Series([r.value_unit for r in rows], dtype="object"),
                "Bật": pd.Series([bool(r.active) for r in rows], dtype="bool"),
            }
        )
        records = editable_table(
            frame,
            key=self.key(f"thr.{version(self.state, 'thr')}"),
            column_order=["Mã", "Đơn vị", "Chỉ số", "So sánh", "Giá trị", "Tính theo", "Bật"],
            disabled=["key", "rule_code", "Mã", "Đơn vị", "Chỉ số", "So sánh", "Tính theo"],
            column_config={
                "Giá trị": st.column_config.NumberColumn("Giá trị", min_value=0, max_value=1000, format="localized"),
                "Bật": st.column_config.CheckboxColumn("Bật"),
            },
        )
        if st.button("Lưu ngưỡng", type="primary", key=self.key("save_thr")):
            by_key = {r.key or r.rule_code: r for r in rows}
            changed = [
                ThresholdRowDTO(
                    rule_code=r["rule_code"],
                    unit_name=by_key[r["key"]].unit_name if r["key"] in by_key else "",
                    indicator=by_key[r["key"]].indicator if r["key"] in by_key else "",
                    comparison=by_key[r["key"]].comparison if r["key"] in by_key else "",
                    value=to_decimal(r["Giá trị"]),
                    active=bool(r["Bật"]),
                    key=r["key"],
                    value_unit=by_key[r["key"]].value_unit if r["key"] in by_key else "",
                )
                for r in records
            ]
            self._run_save(lambda: feature.save_thresholds(SaveThresholdsRequest(rows=changed)), "thr")

    def _templates(self, feature: DailyProductionReportController, settings: SettingsResponse) -> None:
        options = [ALL_UNITS, *UNIT_NAMES]
        records = editable_table(
            [
                {
                    "id": r.id,
                    "Câu": r.text,
                    "Đơn vị": r.unit_code or ALL_UNITS,
                    "Còn dùng": bool(r.active),
                }
                for r in settings.templates
            ],
            key=self.key(f"tpl.{version(self.state, 'tpl')}"),
            columns=["id", "Câu", "Đơn vị", "Còn dùng"],
            column_order=["Câu", "Đơn vị", "Còn dùng"],
            allow_add_delete=True,
            column_config={
                "Câu": st.column_config.TextColumn("Câu (tiếng Anh)", max_chars=300, required=True, width="large"),
                "Đơn vị": st.column_config.SelectboxColumn(
                    "Đơn vị", options=options, format_func=unit_name, default=ALL_UNITS, required=True
                ),
                "Còn dùng": st.column_config.CheckboxColumn("Còn dùng", default=True),
            },
        )
        st.caption('Thêm câu ở dòng trống cuối bảng. Câu không dùng nữa: bỏ dấu ở cột "Còn dùng".')
        if st.button("Lưu câu mẫu", type="primary", key=self.key("save_tpl")):
            rows = []
            for r in records:
                text = (r.get("Câu") or "").strip()
                unit = r.get("Đơn vị")
                if not text and not r.get("id") and unit in (None, ALL_UNITS):
                    continue  # a fully empty new line
                rows.append(
                    NoteTemplateRowDTO(
                        id=r.get("id") or None,
                        text=text,
                        unit_code=None if unit in (None, ALL_UNITS) else unit,
                        active=r.get("Còn dùng") is not False,
                    )
                )
            self._run_save(lambda: feature.save_note_templates(SaveNoteTemplatesRequest(rows=rows)), "tpl")

    def _holidays(self, feature: DailyProductionReportController, settings: SettingsResponse) -> None:
        this_year = date.today().year
        years = list(range(FIRST_YEAR, max(this_year, FIRST_YEAR) + 2))
        year = st.segmented_control(
            "Năm", options=years, default=max(this_year, FIRST_YEAR), required=True, key=self.key("hol_year")
        )
        year = year or max(this_year, FIRST_YEAR)
        records = editable_table(
            [{"Ngày": h.holiday_date, "Tên": h.name} for h in settings.holidays if h.holiday_date.year == year],
            key=self.key(f"hol.{year}.{version(self.state, 'hol')}"),
            columns=["Ngày", "Tên"],
            allow_add_delete=True,
            column_config={
                "Ngày": st.column_config.DateColumn("Ngày", format="DD/MM/YYYY", required=True),
                "Tên": st.column_config.TextColumn("Tên", max_chars=100, required=True),
            },
        )
        st.caption("Thêm ngày ở dòng trống cuối bảng; xoá: chọn dòng rồi bấm thùng rác.")
        if st.button("Lưu ngày lễ", type="primary", key=self.key("save_hol")):
            rows = [
                HolidayRowDTO(holiday_date=h.holiday_date, name=h.name)
                for h in settings.holidays
                if h.holiday_date.year != year
            ]
            for r in records:
                day = _as_date(r.get("Ngày"))
                if day is not None:
                    rows.append(HolidayRowDTO(holiday_date=day, name=r.get("Tên") or ""))
            self._run_save(lambda: feature.save_holidays(SaveHolidaysRequest(rows=rows)), "hol")

    def _mail(self, feature: DailyProductionReportController, settings: SettingsResponse) -> None:
        mail = settings.mail
        ver = version(self.state, "mail")
        with st.form(self.key(f"mail.{ver}")):
            greeting = st.text_area(
                "Lời chào", value=mail.greeting, max_chars=500, height=100, key=self.key(f"m.greet.{ver}")
            )
            intro = st.text_input(
                "Câu mở đầu",
                value=mail.intro_template,
                max_chars=300,
                help="Giữ {date}: app tự điền ngày báo cáo.",
                key=self.key(f"m.intro.{ver}"),
            )
            closing = st.text_input("Lời cuối", value=mail.closing, max_chars=200, key=self.key(f"m.close.{ver}"))
            signature = st.text_area(
                "Chữ ký", value=mail.signature, max_chars=500, height=100, key=self.key(f"m.sign.{ver}")
            )
            saved = st.form_submit_button("Lưu nội dung mail", type="primary")
        if saved:
            request = MailSettingsDTO(
                greeting=greeting or "", intro_template=intro or "", closing=closing or "", signature=signature or ""
            )
            self._run_save(lambda: feature.save_mail_settings(request), "mail")
