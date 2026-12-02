# UI design - daily_production_report (Báo cáo sản xuất hằng ngày)

Source of truth: `docs/business/daily_production_report.md` section 8 ("Giao diện đã chốt") + the controller contract of
`docs/plans/daily_production_report-implementation-plan.md`. Streamlit **1.64.0** (installed, every call below was
checked with the "Streamlit API check" command - see the last section). No HTML/CSS, no new library.

Conventions for every page
- `feature = gateway.open(DailyProductionReportController)`; imports only `backend.core.*`,
  `backend.features.daily_production_report`, `backend.features.daily_production_report.dto.*`.
- Widget keys `key=self.key("...")`. A key that depends on unit / date / version is written `self.key(f"grid.{unit}.{d}.{v}")`.
- Dates shown `DD/MM/YYYY` (`DateColumn(format="DD/MM/YYYY")`, `st.date_input(format="DD/MM/YYYY")`); date-times
  `DatetimeColumn(format="HH:mm DD/MM/YYYY")` or `format_datetime(...)`; numbers on screen `format_number` /
  `NumberColumn(format="localized")`. The report tables (Screen 3/4) are strings already formatted by the backend (BR-58,
  English format, like the mail) - show them as they come.
- **Flash message** (feature component `components/flash.py`): after a successful write the page does
  `set_flash(self.state, "<PageClass>", message)` then `st.rerun()` (so every table/badge is reloaded); at the top of
  `render()` `show_flash(self.state, "<PageClass>")` pops it and calls `show_success(message)` + `st.toast(message,
  icon=":material/check:")`. Errors of a write are caught locally (`except AppError as exc: show_error(exc)`) right under the
  button (or inside the dialog), so the edits stay on screen.
- **Version counters**: every editable table / note box whose content must be reset after a save has a counter in
  `self.state` (`ver.<name>`), part of its widget key; it is bumped (`+1`) after a successful save before `st.rerun()`.
- **Dialogs** (`components/dialogs.py`, module-level functions decorated `@st.dialog(title, icon=...)`, arguments = the
  controller proxy + the data + the page's `state` and flash name). Pattern inside: inputs -> `st.container(horizontal=True)`
  with "Xác nhận" (primary) and "Huỷ" -> on "Xác nhận": call the use case in `try`; `AppError` -> `show_error(exc)` (dialog
  stays open); success -> `set_flash(...)`, bump versions, `st.rerun()` (closes the dialog). "Huỷ" -> `st.rerun()`.
  Widget keys inside dialogs are prefixed `dlg.`.
- **Presets between pages** (Screen 2 -> Screen 1 / Screen 3): the caller does `self.state.set("preset.entry", (unit_code,
  report_date))` or `self.state.set("preset.approval", report_date)` then `self.go_to(Page)`; the target page, at the
  very top of `render()` before any widget is created, pops the preset and writes it into `st.session_state[self.key("unit")]`
  / `st.session_state[self.key("date")]`.
- **First load with an empty database**: every page only calls read use cases that work with no data
  (`open_entry_form`, `preview_entry`, `get_submission_status`, `get_daily_report`, `list_action_log`, `get_settings`,
  `list_report_days`) with `report_date=None` (= default BR-05 computed by the backend). Uploads, writes and file reads
  happen only after a user action. In the headless test there is no logged-in user (`current_user is None` = approver
  for the backend), so all 11 units are allowed.
- Status badges (`st.badge`, feature helper `components/badges.py`):
  unit status - "Đã gửi" green `:material/check:`, "Gửi trễ" orange `:material/schedule:`, "Không sản xuất" gray
  `:material/block:`, "Trả lại" red `:material/undo:`, "Chưa gửi" blue `:material/hourglass_empty:`, "Quá hạn" red
  `:material/error:`; report status - "Đang nhận số" blue, "Đã duyệt" green `:material/verified:`, "Lịch sử" violet
  `:material/history:`; unknown label -> gray.

## Manifest - `frontend/features/daily_production_report/manifest.py`
```python
FEATURE = FeatureManifest(
    key="daily_production_report",
    title="Báo cáo sản xuất hằng ngày",
    description="Các đơn vị sản xuất tự gửi số ngày, app tính %, ghép báo cáo và soạn sẵn mail tiếng Anh để duyệt và gửi.",
    icon="🏭",
    group="Production",
    owner="PI Team - ESI",
    roles=(
        ("APPROVER", "Người duyệt"),
        ("KNIT_HCM", "Dệt kim HCM"),
        ("KNIT_DN", "Dệt kim ĐN"),
        ("WEAVING", "Dệt thoi"),
        ("DYE_HCM", "Nhuộm HCM"),
        ("SEW_XM2", "May XM2"),
        ("SEW_XM3", "May XM3"),
        ("SEW_XM5", "May XM5"),
        ("SEW_XM1VL", "May XM1 Vĩnh Long"),
        ("SPIN_1", "Sợi 1"),
        ("SPIN_4", "Sợi 4"),
        ("DYE_DN", "Nhuộm ĐN"),
    ),
    pages=(EntryPage, SubmissionStatusPage, ApprovalPage, SettingsPage, HistoryImportPage, DailyReportPage),
)
```
(`roles` = tuple of `(CODE, "Nhãn")`, codes `^[A-Z][A-Z0-9_]{0,29}$`, unique - checked in `frontend/core/feature_manifest.py`.)
Menu groups are consecutive: EntryPage "Ngành"; SubmissionStatusPage, ApprovalPage, SettingsPage, HistoryImportPage
"Người duyệt"; DailyReportPage "Báo cáo". The scaffold page `pages/main_page.py` is replaced (no page calls `ping`).

| Order | Page class | File | Slug | Title | Icon | menu_group | Description (VI) |
|---|---|---|---|---|---|---|---|
| 1 | `EntryPage` | `pages/entry_page.py` | (landing) | Nhập số theo ngành | 📝 | Ngành | Đơn vị điền số sản xuất trong ngày, ghi chú khi số vượt ngưỡng rồi gửi cho người duyệt. |
| 2 | `SubmissionStatusPage` | `pages/submission_status_page.py` | `theo-doi` | Theo dõi gửi số | 📡 | Người duyệt | Xem đơn vị nào đã gửi, gửi trễ, chưa gửi số để nhắc; trả lại số khi cần. |
| 3 | `ApprovalPage` | `pages/approval_page.py` | `duyet` | Duyệt và soạn mail | ✅ | Người duyệt | Xem báo cáo 6 phần, sửa ghi chú, duyệt và chép nội dung mail để gửi. |
| 4 | `SettingsPage` | `pages/settings_page.py` | `cai-dat` | Cài đặt | ⚙️ | Người duyệt | Mục tiêu cố định, ngưỡng ghi chú, câu ghi chú mẫu, ngày lễ và nội dung mail. |
| 5 | `HistoryImportPage` | `pages/history_import_page.py` | `lich-su` | Đưa lịch sử cũ vào | 🗂️ | Người duyệt | Đưa số các ngày từ 01/01/2026 vào app từ file mẫu hoặc file cũ của ngành. |
| 6 | `DailyReportPage` | `pages/daily_report_page.py` | `bao-cao` | Báo cáo ngày | 📊 | Báo cáo | Xem và tải Excel báo cáo sản xuất đã duyệt của ngày bất kỳ. |

Feature components (`frontend/features/daily_production_report/components/`, plain functions):
`flash.py` (`set_flash`, `show_flash`), `badges.py` (`unit_status_badge`, `report_status_badge`), `dialogs.py` (5
dialogs below), `entry_grid.py` (Screen 1 table helpers), `report_view.py` (`render_report_sections` shared by Screen 3/4),
`labels.py` (Vietnamese labels: history file kinds, result filter).

---

## Screen 1 - `EntryPage` (landing, `/thynguyen-daily-production-report`)

Sketch
```
[Đơn vị ▼ Sợi 4]  [Ngày báo cáo 28/11/2026]   (Đã gửi) (Báo cáo: Đang nhận số)  Hạn gửi 10:00 30/11/2026 · Gửi 09:12 · Sửa 09:40 (thu.le)
ℹ Ngày nghỉ - số được lưu ... / ⚠ Số bị trả lại: <lý do> / ℹ Báo cáo ngày này đã duyệt, không sửa được.
▸ Mục tiêu tháng (chỉ Nhuộm HCM)          ▸ Tải file (chỉ May): [Tải file mẫu] [ô tải file]
┌ Số sản xuất ───────────────────────────────────────────────┐
│ Chỉ tiêu | Đơn vị tính | Thực tế (điền) | Mục tiêu | % | Vượt ngưỡng │
└─────────────────────────────────────────────────────────────┘
Số do app tính (chỉ xem) ...      :red[• % sản lượng tổng là 67,7%, vượt ngưỡng (dưới 70%)...]
┌ Ghi chú ─ [Câu ghi chú mẫu (chọn nhiều)]  [Ghi chú thêm (tiếng Anh)] ┐
[Gửi số]  [Không sản xuất hôm nay]
```

Blocks, top to bottom
1. `show_flash(self.state, "EntryPage")`.
2. Preset: `preset = self.state.pop("preset.entry")`; if set -> `st.session_state[self.key("unit")] = unit_code`,
   `st.session_state[self.key("date")] = report_date`.
3. Load: `unit = st.session_state.get(self.key("unit"))`, `d = st.session_state.get(self.key("date"))`;
   `form = feature.open_entry_form(OpenEntryFormRequest(unit_code=unit, report_date=d))` inside `try`; `AppError` (no unit
   assigned, BR-62, UC-01 message "Bạn chưa được phân đơn vị nào. Liên hệ người phụ trách báo cáo.") -> `show_error(exc)` and
   `return`. If the stored unit is not in `form.allowed_units` the backend returns its default unit; the page then sets
   nothing else (the selectbox below uses `index`).
4. Header row `with st.container(horizontal=True, gap="small", vertical_alignment="bottom")`:
   - `st.selectbox("Đơn vị", options=[u.code for u in form.allowed_units], index=<position of form.unit_code>,
     format_func=<code -> name from allowed_units>, key=self.key("unit"), width=260)`; only one allowed unit -> same
     widget with `disabled=True` (pre-selected, AC-01).
   - `st.date_input("Ngày báo cáo", value=form.report_date, max_value=<today>, format="DD/MM/YYYY", key=self.key("date"),
     width=180)` (BR-04: no future date; default BR-05 comes from the backend).
   - `unit_status_badge(form.status_label)`, `report_status_badge(form.report_status)` (prefix "Báo cáo: "; nothing when None).
   - `st.caption(...)`: "Hạn gửi: HH:MM dd/mm/yyyy" (`form.deadline`, omitted on rest days), "Gửi lần đầu: ..."
     (`first_submitted_at`), "Sửa cuối: ... (last_edited_by)" - only the parts that exist.
5. Notices (each only when true): `form.is_rest_day` -> `st.info("Ngày nghỉ - số được lưu nhưng không đưa vào báo cáo.",
   icon=":material/beach_access:")`; `form.return_reason` -> `st.warning(f"Số bị trả lại: {form.return_reason}",
   icon=":material/undo:")`; `form.locked` -> `st.info("Báo cáo ngày này đã duyệt, không sửa được.", icon=":material/lock:")`;
   status "Không sản xuất" -> `st.caption(f"Lý do không sản xuất: {form.no_production_reason}")`. If `form.message` is set and
   not one of these, `st.info(form.message)`.
6. **Mục tiêu tháng** (only `form.is_dyeing_hcm`): `st.expander("Mục tiêu tháng", icon=":material/flag:",
   expanded=form.dyeing_plan is None, key=self.key("plan_exp"))` containing `st.form(self.key(f"plan.{month}"))`:
   - `st.selectbox("Tháng", options=<13 months 'YYYY-MM': month of the selected date, the 11 before and the next one>,
     index=<month of the selected date>, format_func=lambda m: f"{m[5:]}/{m[:4]}", key=self.key("plan_month"))` - outside
     the form (so the defaults below follow the month); `month` = its value.
   - `st.columns(5)`: `st.number_input` "Tổng nhuộm tháng (kg)", "Tổng định hình tháng (kg)", "Tổng căng sấy tháng (kg)",
     "Tổng nhập kho tháng (kg)" (`min_value=0, step=1, value=<dyeing_plan value when dyeing_plan.month == month else None>,
     placeholder="0"`), "Số ngày làm việc" (`min_value=0.0, max_value=31.0, step=0.5, format="%.1f"`). Keys
     `self.key(f"plan.{month}.dyeing")` etc.
   - When `form.dyeing_plan` exists for the month: `stat_row` "Mục tiêu ngày - Nhuộm / Định hình / Căng sấy / Nhập kho"
     (kg/ngày, `format_number`).
   - `st.form_submit_button("Lưu mục tiêu tháng", type="primary", disabled=False)` -> `feature.save_dyeing_plan(
     SaveDyeingPlanRequest(month=month, dyeing_total_kg=..., presetting_total_kg=..., finishing_total_kg=...,
     inbound_total_kg=..., working_days=Decimal(str(days))))` -> flash = response message (UC-06 "Đã lưu mục tiêu tháng
     MM/YYYY: ...") -> `st.rerun()`. `AppError` (BR-22) -> `show_error` under the form. Empty input (None) is sent as 0
     so the backend rule BR-22 answers.
7. **Tải file** (only `form.is_sewing`): `panel("Tải file số May", icon="📤", description="Tải file mẫu, điền số rồi chọn
   file: số được điền vào bảng, kiểm tra lại rồi bấm \"Gửi số\".")`:
   - `download_button(lambda: feature.download_sewing_template(SewingTemplateRequest(unit_code=unit)),
     label="Tải file mẫu", key=self.key(f"sew_tpl.{unit}"), file_name=f"mau-so-may-{unit}.xlsx")` (cached, cannot fail).
   - `file = file_upload("Chọn file số May", types=(".xlsx", ".xls"), key=self.key(f"sew_file.{unit}.{d}"))`.
   - When `file` is not None and `(file.filename, len(file.content))` differs from `self.state.get(f"sew_done.{unit}.{d}")`:
     `try: res = feature.read_sewing_file(ReadSewingFileRequest(unit_code=unit, file=file))`; success ->
     `self.state.set(f"file_values.{unit}.{d}", res.values)`, `self.state.set(f"sew_done.{unit}.{d}", <identity>)`, bump
     `ver.grid`, `st.toast(res.message)` (UC-05 "Đã điền số từ file. Kiểm tra lại rồi bấm "Gửi số".") ; `AppError` (BR-70/71/72,
     "Ô ... không phải số") -> `show_error(exc)`, table unchanged. Must run BEFORE the table (step 8) so the same run shows
     the file values.
8. **Bảng số** - `panel("Số sản xuất", icon="🏭")`. Works with Streamlit reruns like this (helpers in `components/entry_grid.py`):
   - `editor_key = self.key(f"grid.{unit}.{d}.{ver.grid}")` (unit + date in the key: edits of one unit never leak into
     another; version reset after a file read / no-production / successful submit).
   - `base = self.state.get(f"file_values.{unit}.{d}") or {row.field: row.actual for row in form.rows if row.editable}`.
   - `pending = st.session_state.get(editor_key, {}).get("edited_rows", {})` = the cell edits of the previous run
     (`{row_index: {"Thực tế": value}}`, keys normalised with `int(...)`); `values = apply_edits(base, editable_fields,
     pending)` (float -> `Decimal(str(v))`, empty -> None).
   - `preview = feature.preview_entry(PreviewEntryRequest(unit_code=unit, report_date=d, values=values))` (UC-25, read-only,
     `@cached_query`: same values -> served from RAM). Its `rows` carry the recalculated Mục tiêu / % / breach.
   - Build the DataFrame from `preview.rows` where `editable` is True, with **fixed dtypes** so the editor identity never
     changes between reruns (Streamlit 1.64 keeps the edits of a keyed fixed-row `data_editor` while only values change):
     `field` (str, hidden), `Chỉ tiêu` (str), `Đơn vị tính` (str), `Thực tế` (float64, NaN when empty), `Mục tiêu` (str,
     `format_number(target, decimals)` or "-"), `%` (str, `format_number(percent, 1) + "%"` or "-"), `Vượt ngưỡng`
     (str, "⚠" when `breach` else "").
   - Not locked: `rows = editable_table(frame, key=editor_key, column_order=["Chỉ tiêu", "Đơn vị tính", "Thực tế",
     "Mục tiêu", "%", "Vượt ngưỡng"], disabled=["field", "Chỉ tiêu", "Đơn vị tính", "Mục tiêu", "%", "Vượt ngưỡng"],
     column_config={"Chỉ tiêu": TextColumn("Chỉ tiêu", width="large", pinned=True), "Thực tế": NumberColumn("Thực tế",
     min_value=0, format="localized", help="Điền số thực tế của ngày"), "Mục tiêu": TextColumn("Mục tiêu", alignment="right"),
     "%": TextColumn("%", alignment="right"), "Vượt ngưỡng": TextColumn("Vượt ngưỡng", width="small")})` -> the returned
     rows give `values = {r["field"]: Decimal(str(r["Thực tế"])) if r["Thực tế"] is not None else None}` (identical to the
     preview values).
   - Locked (`form.locked`): the same frame through `data_table(...)` (read-only, same column_config) and `values` = base.
   - **XM1 VL** (`unit == "SEW_XM1VL"`): pivot by group. Columns: `Chỉ tiêu` | `Chuyền cũ` (float, editable) | `Mục tiêu
     cũ` | `% cũ` | `Chuyền mới` (float, editable) | `Mục tiêu mới` | `% mới` | `Vượt ngưỡng`. Pairing: field `old_<x>` ->
     column Chuyền cũ, `new_<x>` -> Chuyền mới of the row `<x>`; common fields (no prefix: `target_mo_8h_usd`,
     `cutting_target_pcs`, `cutting_actual_pcs`) go in column `Chuyền cũ`; `st.caption("Ô chung của XM1 VL (mục tiêu MO 8h,
     mục tiêu cắt, số cắt) điền ở cột Chuyền cũ.")`; a value typed in `Chuyền mới` of a common row is ignored. Hidden
     columns `field_old`, `field_new`. Column headers include the line counts when the backend gives them in the labels.
   - Computed rows (`editable` False: MO 8h, % MO, hiệu suất, % cắt, máy chạy Sợi, tổng Dệt kim ...) are shown under it in
     `data_table` titled by `st.caption("Số do app tính")` with columns `Chỉ tiêu | Giá trị | Mục tiêu | %` (all text,
     formatted), key `self.key(f"calc.{unit}.{d}")`; nothing when there is none.
   - Breaches: for each `preview.breaches` -> `st.markdown(f":red[:material/warning: {text}]")` (BR-30 sentences, red text).
9. **Ghi chú** - `panel("Ghi chú", icon="✍️")`:
   - `st.multiselect("Câu ghi chú mẫu", options=form.note_templates, default=form.selected_templates (only those in
     options), key=self.key(f"tpl.{unit}.{d}.{ver.grid}"), placeholder="Chọn một hoặc nhiều câu", disabled=form.locked)`.
   - `st.text_area("Ghi chú thêm (tiếng Anh)", value=form.extra_note, max_chars=1000, height=100,
     key=self.key(f"extra.{unit}.{d}.{ver.grid}"), placeholder="Viết bằng tiếng Anh, không dấu", disabled=form.locked)`.
   - When `preview.breaches` and both are empty: `st.markdown(":red[**Bắt buộc ghi chú** vì có chỉ số vượt ngưỡng.]")`.
10. **Buttons** `st.container(horizontal=True, gap="small")`:
    - `st.button("Lưu thay đổi" if form.first_submitted_at else "Gửi số", type="primary", icon=":material/send:",
      disabled=form.locked, key=self.key("submit"))` -> no confirmation -> `feature.submit_entry(SubmitEntryRequest(
      unit_code=unit, report_date=d, values=values, selected_templates=<multiselect>, extra_note=<text>,
      from_file=<file_values present and no pending edits>))` -> success: clear `file_values.{unit}.{d}`, flash = response
      message (UC-02 "Đã gửi số của <đơn vị> ngày dd/mm/yyyy." [+ " (gửi trễ)"] [+ rest-day sentence]), bump `ver.grid`,
      `st.rerun()`; `AppError` (BR-04, BR-12..BR-17, BR-22, BR-30, BR-52, BR-62) -> `show_error(exc)` under the buttons,
      edits kept.
    - `st.button("Không sản xuất hôm nay", icon=":material/block:", disabled=form.locked, key=self.key("no_prod"))` ->
      dialog **no_production_dialog** (below).
Empty states: none needed - the table always has the unit's rows (empty Thực tế cells on first load).

## Screen 2 - `SubmissionStatusPage` (`theo-doi`)

Sketch
```
[Ngày báo cáo 28/11/2026]  (Báo cáo: Đang nhận số)  Hạn gửi 10:00 30/11/2026
[Đã gửi 8/11] [Gửi trễ 1/11] [Không sản xuất 1/11] [Trả lại 0/11] [Chưa gửi / Quá hạn 1/11]
┌ Đơn vị | Tình trạng | Giờ gửi đầu | Giờ sửa cuối | Người gửi | Vượt ngưỡng | Lý do trả lại ┐ (chọn 1 dòng)
[Trả lại] [Nhập thay] [Xem báo cáo]
```
1. `show_flash(...)`; preset none.
2. `d = st.session_state.get(self.key("date"))`; `data = feature.get_submission_status(ReportDateRequest(report_date=d))`.
3. Row `st.container(horizontal=True, vertical_alignment="bottom")`: `st.date_input("Ngày báo cáo", value=data.report_date,
   max_value=<today>, format="DD/MM/YYYY", key=self.key("date"), width=180)`, `report_status_badge(data.report_status)`,
   `st.caption(f"Hạn gửi: {deadline}")` (when not None).
4. Rest day (`data.is_rest_day`): `st.info("Ngày nghỉ - không có báo cáo", icon=":material/beach_access:")`, then the table
   below with only the rows whose status is "Đã gửi" / "Gửi trễ" / "Không sản xuất" (empty -> `empty_state("Chưa có đơn vị
   nào gửi số ngày này.")`), no KPI row and no buttons.
5. KPI `stat_row([("Đã gửi", f"{c['Đã gửi']}/11"), ("Gửi trễ", ...), ("Không sản xuất", ...), ("Trả lại", ...),
   ("Chưa gửi / Quá hạn", f"{c.get('Chưa gửi',0)+c.get('Quá hạn',0)}/11")])` from `data.counts` (keys = BR-19 labels;
   missing key = 0).
6. Table `picked = data_table(rows, selection="single", key=self.key(f"pick.{d}"), column_order=[...visible...],
   column_config={...})`, rows = `{"unit_code", "Đơn vị", "Tình trạng", "Giờ gửi đầu", "Giờ sửa cuối", "Người gửi",
   "Vượt ngưỡng": "Có"/"Không", "Lý do trả lại"}` in section-3 order (the backend order). `column_config`: datetimes
   `DatetimeColumn(format="HH:mm DD/MM/YYYY")`, `Lý do trả lại` `TextColumn(width="large")`. `unit_code` hidden by
   `column_order` (still returned in the picked record).
   `st.caption("Chọn một dòng để trả lại số hoặc nhập thay.")`.
7. Buttons `st.container(horizontal=True, gap="small")`:
   - "Trả lại" (`icon=":material/undo:"`, disabled unless one row is picked, its Tình trạng is "Đã gửi" / "Gửi trễ" /
     "Không sản xuất" and `data.report_status` is not "Đã duyệt" / "Lịch sử") -> **return_dialog**.
   - "Nhập thay" (`icon=":material/edit:"`, disabled without a picked row) -> `self.state.set("preset.entry",
     (picked["unit_code"], data.report_date))`, `self.go_to(EntryPage)`.
   - "Xem báo cáo" (`icon=":material/description:"`) -> `self.state.set("preset.approval", data.report_date)`,
     `self.go_to(ApprovalPage)`.

## Screen 3 - `ApprovalPage` (`duyet`)

Sketch
```
[Ngày báo cáo 28/11/2026]  (Đang nhận số)   Duyệt bởi ... lúc ... · Mở lại: <lý do>
⚠ Còn thiếu: Nhuộm ĐN, Dệt thoi
[Duyệt báo cáo] [Mở lại] [Tải Excel]
( Báo cáo 6 phần | Nội dung mail | Nhật ký )
```
1. `show_flash`; preset `self.state.pop("preset.approval")` -> `st.session_state[self.key("date")]`.
2. `d = st.session_state.get(self.key("date"))`; `report = feature.get_daily_report(ReportDateRequest(report_date=d))`
   (`try`/`AppError` -> `show_error`, still render the date input so another date can be chosen).
3. Row: `st.date_input("Ngày báo cáo", value=report.report_date, max_value=<today>, format="DD/MM/YYYY",
   key=self.key("date"), width=180)`, `report_status_badge(report.status)`, captions "Duyệt bởi {approved_by} lúc
   {approved_at}" (when set), "Mở lại bởi {reopened_by} lúc {reopened_at}: {reopen_reason}" (when set).
4. Rest day -> `st.info(report.message)` ("Ngày dd/mm/yyyy là ngày nghỉ, không có báo cáo.") and `return`.
5. `report.missing_units` -> `st.warning("Còn đơn vị chưa gửi số hoặc đang bị trả lại: " + ", ".join(...),
   icon=":material/pending:")`.
6. Toolbar `st.container(horizontal=True, gap="small")`:
   - status "Đang nhận số" (or None): `st.button("Duyệt báo cáo", type="primary", icon=":material/verified:",
     key=self.key("approve"))` -> **approve_dialog** (missing units are not pre-checked: the backend answers BR-51 inside
     the dialog).
   - status "Đã duyệt": `st.button("Mở lại", icon=":material/lock_open:", key=self.key("reopen"))` -> **reopen_dialog**.
   - always: `download_button(lambda: feature.export_report_excel(ReportDateRequest(report_date=report.report_date)),
     label="Tải Excel", key=self.key("excel"), file_name=f"bao-cao-san-xuat-{report.report_date:%Y-%m-%d}.xlsx")`.
7. Lazy tabs `tab_report, tab_mail, tab_log = st.tabs(["Báo cáo 6 phần", "Nội dung mail", "Nhật ký"],
   key=self.key("tabs"), on_change="rerun")`:
   - `with tab_report: if tab_report.open:` `st.markdown(f"**{report.subject}**")` then `render_report_sections(report,
     key_prefix=self.key(f"rep.{d}"), editable=report.status == "Đang nhận số", on_save=..., on_reset=...)` (see
     report view below). Editable notes per section:
     `st.text_area(f"Ghi chú phần {section.name}", value=section.note, max_chars=3000, height=120,
     key=self.key(f"note.{d}.{section.number}.{ver.notes}"))` + `st.container(horizontal=True)` with
     `st.button("Lưu ghi chú", icon=":material/save:", key=self.key(f"save_note.{section.number}"))` ->
     `feature.save_section_note(SaveSectionNoteRequest(report_date=report.report_date, section_number=n, text=<text>))`
     and `st.button("Lấy lại ghi chú của ngành", icon=":material/restart_alt:", disabled=not section.note_edited,
     key=self.key(f"reset_note.{n}"))` -> same with `text=None`; both: no confirmation, success -> flash (UC-10 message),
     bump `ver.notes`, `st.rerun()`; `AppError` (BR-12, BR-52) -> `show_error` under the buttons. Not editable ->
     `st.markdown("*Note:")` + `st.text(section.note)`.
   - `with tab_mail: if tab_mail.open:` `mail = feature.get_mail_content(ReportDateRequest(report_date=report.report_date))`.
     `mail.can_copy` False -> `st.info(mail.message or "Duyệt báo cáo trước khi chép nội dung mail.", icon=":material/lock:")`
     + preview `st.text_area("Xem trước nội dung mail", value=mail.body, height=400, disabled=True,
     key=self.key(f"mail_preview.{d}"))` (no copy button = copy locked, BR-54).
     `mail.can_copy` True -> `section_title("Chép tiêu đề", icon="📋")` + `st.code(mail.subject, language=None,
     wrap_lines=True)`; `section_title("Chép nội dung mail", icon="📋")` + `st.code(mail.body, language=None, wrap_lines=True,
     height=480)`; `st.caption("Bấm biểu tượng chép ở góc trên bên phải của ô, rồi dán vào Outlook. Nếu bảng bị mất khung
     khi dán, gửi kèm file Excel.")`. (st.code has a built-in copy button = the "Chép tiêu đề" / "Chép nội dung mail" buttons.)
   - `with tab_log: if tab_log.open:` `log = feature.list_action_log(ReportDateRequest(report_date=report.report_date))` ->
     `data_table([{"Thời gian", "Người", "Việc", "Đơn vị", "Chi tiết"}...], column_config={"Thời gian":
     DatetimeColumn(format="HH:mm DD/MM/YYYY"), "Chi tiết": TextColumn(width="large")}, empty_message="Chưa có thao tác nào
     trong ngày này.", key=self.key(f"log.{d}"))` (newest first, from the backend).

### Report view (`components/report_view.py::render_report_sections`) - Screen 3 and Screen 4
For each `section` in `report.sections`: `panel(section.heading, icon="📑")` (heading e.g. "1/ Knitting (Saturday – 28th
November)"); for each `table` in `section.tables`: `st.markdown(f"**{table.title}**")` when the title is not empty
(e.g. "*Knitting HCM"), then `data_table(<rows built from table.columns / table.rows>, key=f"{key_prefix}.{n}.{i}")`.
Rows: `[{col: cell for col, cell in zip(columns, row)} for row in table.rows]`; duplicate or empty column names are made
unique by appending spaces (" ", "  ") so pandas keeps every column. Cells are strings (already formatted; "Not submitted",
"No data", "No production" as given). Then the note block (editable on Screen 3 as above; read-only `*Note:` + `st.text`
otherwise). No chart.

## Screen 4 - `DailyReportPage` (`bao-cao`)

Sketch
```
[Ngày báo cáo 28/11/2026]                        [Tải Excel]
┌ 30 ngày gần nhất: Ngày | Trạng thái | Người duyệt ┐ (chọn 1 dòng)
[28th NOV] DAILY PRODUCTION REPORT  · Duyệt bởi ... lúc ...
1/ Knitting ...  (bảng chỉ xem + *Note:)
```
1. `days = feature.list_report_days(ListReportDaysRequest(limit=30))`.
   No rows -> `empty_state("Chưa có báo cáo nào được duyệt.", "Báo cáo hiện ở đây sau khi người duyệt bấm \"Duyệt\".")` and
   `return` (first load with an empty database).
2. `date_box = st.container()` (placeholder above the table, so the table can be drawn first in code).
3. `with panel("30 ngày gần nhất", icon="🗓️"):` `picked = data_table([{"Ngày": r.report_date, "Trạng thái": r.status,
   "Người duyệt": r.approved_by}], selection="single", key=self.key("days"), column_config={"Ngày":
   DateColumn("Ngày", format="DD/MM/YYYY")})`. When a row is picked and its date differs from `self.state.get("last_pick")`:
   `self.state.set("last_pick", date)` and `st.session_state[self.key("date")] = date` (allowed: the date widget is
   created after this line).
4. `with date_box:` `st.date_input("Ngày báo cáo", value=days.latest_viewable or days.rows[0].report_date,
   max_value=<today>, format="DD/MM/YYYY", key=self.key("date"), width=180)` -> `d`.
5. `report = feature.get_daily_report(ReportDateRequest(report_date=d))` in `try` (`AppError` -> `show_error`, return).
   `not report.viewable` or rest day -> `empty_state(report.message)` ("Báo cáo ngày dd/mm/yyyy chưa được duyệt." / rest-day
   sentence) and return.
6. `st.subheader(report.subject)`; `report_status_badge(report.status)`; `st.caption("Duyệt bởi ... lúc ...")` when set.
   `download_button(lambda: feature.export_report_excel(ReportDateRequest(report_date=d)), label="Tải Excel",
   key=self.key("excel"), primary=True, file_name=f"bao-cao-san-xuat-{d:%Y-%m-%d}.xlsx")`.
7. `render_report_sections(report, key_prefix=self.key(f"rep.{d}"), editable=False)`.

## Screen 5 - `SettingsPage` (`cai-dat`)
1. `show_flash`; `s = feature.get_settings(EmptyRequest())` (cached).
2. Lazy tabs `st.tabs(["Người nhập số", "Mục tiêu cố định", "Ngưỡng ghi chú", "Câu ghi chú mẫu", "Ngày lễ",
   "Nội dung mail"], key=self.key("tabs"), on_change="rerun")`; each tab body under `if tab.open:`. No confirmation on
   any "Lưu" (UI concept); success -> flash = response message, bump that tab's version, `st.rerun()`; `AppError` ->
   `show_error` under the button.
- **Người nhập số** (implementation assumption of the plan: unit assignment = unit roles on the permission page):
  `st.info("Người nhập số của mỗi đơn vị được quản trị viên cấp trên trang phân quyền: tích ô của đơn vị (ví dụ \"Sợi 4\")
  cho người đó. Người được tích \"Người duyệt\" nhập được mọi đơn vị.", icon=":material/group:")`. No table, no call.
- **Mục tiêu cố định**: `editable_table(rows, key=self.key(f"targets.{ver.targets}"), column_order=["Đơn vị", "Chỉ tiêu",
  "Giá trị đang dùng", "Áp dụng từ", "Người sửa", "Giá trị mới", "Áp dụng từ ngày"], disabled=["Đơn vị", "Chỉ tiêu",
  "Giá trị đang dùng", "Áp dụng từ", "Người sửa"], column_config={"Giá trị đang dùng": NumberColumn(format="localized"),
  "Áp dụng từ": DateColumn(format="DD/MM/YYYY"), "Giá trị mới": NumberColumn("Giá trị mới", min_value=0,
  format="localized"), "Áp dụng từ ngày": DateColumn("Áp dụng từ ngày", format="DD/MM/YYYY", min_value=date(2026,1,1))})`,
  rows from `s.targets` (+ hidden `unit_code`, `item_code`; "Giá trị mới" None, "Áp dụng từ ngày" = today).
  `st.caption("Điền \"Giá trị mới\" ở dòng cần đổi; giá trị cũ vẫn dùng cho các ngày trước ngày áp dụng.")`.
  `st.button("Lưu mục tiêu", type="primary", key=self.key("save_targets"))` -> rows with "Giá trị mới" not None ->
  `feature.save_fixed_targets(SaveFixedTargetsRequest(rows=[FixedTargetRowDTO(unit_code, item_code, item_label,
  value=Decimal(str(new)), effective_from=<Áp dụng từ ngày or today>, updated_by=None/"")]))`; none filled ->
  `st.toast("Chưa có giá trị mới nào.")`. Below: `st.expander("Lịch sử thay đổi", key=self.key("hist_exp"),
  on_change="rerun")` + `.open` -> `st.selectbox("Chỉ tiêu", options=<distinct (unit, item) of s.target_history>, key=...)`
  -> `data_table` Đơn vị | Chỉ tiêu | Giá trị | Áp dụng từ | Người sửa (newest first), `empty_message="Chưa có thay đổi."`.
- **Ngưỡng ghi chú**: `editable_table(s.thresholds -> {"Mã", "Đơn vị", "Chỉ số", "So sánh", "Giá trị", "Bật"},
  key=self.key(f"thr.{ver.thr}"), disabled=["Mã", "Đơn vị", "Chỉ số", "So sánh"], column_config={"Giá trị":
  NumberColumn(min_value=0, max_value=1000, format="localized"), "Bật": CheckboxColumn("Bật")})` ->
  `st.button("Lưu ngưỡng", type="primary")` -> `feature.save_thresholds(SaveThresholdsRequest(rows=[ThresholdRowDTO(...)]))`.
- **Câu ghi chú mẫu**: `editable_table(s.templates -> {"id" (hidden), "Câu", "Đơn vị", "Còn dùng"}, key=self.key(f"tpl.
  {ver.tpl}"), columns=["id", "Câu", "Đơn vị", "Còn dùng"], column_order=["Câu", "Đơn vị", "Còn dùng"],
  allow_add_delete=True, column_config={"Câu": TextColumn("Câu (tiếng Anh)", max_chars=300, required=True,
  width="large"), "Đơn vị": SelectboxColumn("Đơn vị", options=["ALL", <11 codes>], format_func=<"Tất cả" / unit name>,
  default="ALL", required=True), "Còn dùng": CheckboxColumn("Còn dùng", default=True)})`;
  `st.caption("Thêm câu ở dòng trống cuối bảng. Câu không dùng nữa: bỏ dấu ở cột \"Còn dùng\".")`;
  `st.button("Lưu câu mẫu", type="primary")` -> `feature.save_note_templates(SaveNoteTemplatesRequest(rows=[...]))`
  (new rows `id=None`; rows with empty text dropped by the page only when the whole row is empty).
- **Ngày lễ**: `st.segmented_control("Năm", options=[<years 2026..current year + 1>], default=<current year>,
  required=True, key=self.key("hol_year"))`; `editable_table(<holidays of that year> -> {"Ngày", "Tên"},
  key=self.key(f"hol.{year}.{ver.hol}"), columns=["Ngày", "Tên"], allow_add_delete=True, column_config={"Ngày":
  DateColumn("Ngày", format="DD/MM/YYYY", required=True), "Tên": TextColumn("Tên", max_chars=100, required=True)})`;
  `st.caption("Thêm ngày ở dòng trống cuối bảng; xoá: chọn dòng rồi bấm thùng rác.")`; `st.button("Lưu ngày lễ",
  type="primary")` -> `feature.save_holidays(SaveHolidaysRequest(rows=<holidays of other years unchanged> + <edited rows of
  this year>))` (the request is the full list; missing = removed, so other years must be kept). Empty year -> the editor
  still shows the headers (columns given).
- **Nội dung mail**: `with st.form(self.key(f"mail.{ver.mail}")):` `st.text_area("Lời chào", value=s.mail.greeting,
  max_chars=500, height=100)`, `st.text_input("Câu mở đầu", value=s.mail.intro_template, max_chars=300,
  help="Giữ {date}: app tự điền ngày báo cáo.")`, `st.text_input("Lời cuối", value=s.mail.closing, max_chars=200)`,
  `st.text_area("Chữ ký", value=s.mail.signature, max_chars=500, height=100)`; `st.form_submit_button("Lưu nội dung mail",
  type="primary")` -> `feature.save_mail_settings(MailSettingsDTO(greeting=..., intro_template=..., closing=...,
  signature=...))` (BR-66 errors shown under the form).

## Screen 6 - `HistoryImportPage` (`lich-su`)
1. `show_flash`.
2. `panel("Bước 1 · Tải file mẫu lịch sử", icon="📄", description="11 sheet, mỗi đơn vị một sheet, mỗi dòng một ngày.")`:
   `download_button(lambda: feature.download_history_template(EmptyRequest()), label="Tải file mẫu lịch sử",
   key=self.key("tpl"), file_name="mau-lich-su-bao-cao-san-xuat.xlsx")`.
3. `panel("Bước 2 · Chọn file", icon="📤")`: `kind = st.selectbox("Loại file", options=list(HistoryFileKind),
   format_func=<labels: "File mẫu lịch sử", "File cũ Dệt kim HCM", "File cũ Nhuộm HCM", "File cũ Sợi">,
   key=self.key("kind"))`; only when kind is the legacy knitting file: `year = st.number_input("Năm", min_value=2026,
   max_value=<current year>, value=<current year>, step=1, key=self.key("year"))` (else `year = <current year>`);
   `file = file_upload("Chọn file Excel", types=(".xlsx", ".xls"), key=self.key(f"file.{kind}"))`. `file is None` -> return.
4. `with st.spinner("Đang kiểm tra..."):` `result = feature.preview_history(HistoryFileRequest(file_kind=kind, year=year,
   file=file))` (BR-70 / BR-73 errors: shown by BasePage - only after the user chose a file).
5. `panel("Bước 3 · Kết quả kiểm tra", icon="🔎")`: `stat_row([("Tổng dòng", result.total), ("Thêm mới", result.new),
   ("Ghi đè", result.overwrite), ("Lỗi", result.errors), ("Từ ngày - đến ngày", "dd/mm/yyyy - dd/mm/yyyy" or "-")])`;
   `only_errors = st.toggle("Chỉ hiện dòng lỗi", key=self.key("only_errors"), disabled=result.errors == 0)`;
   `data_table([{"Đơn vị", "Ngày", "Kết quả", "Lý do"}...], column_config={"Ngày": DateColumn(format="DD/MM/YYYY"),
   "Lý do": TextColumn(width="large")}, empty_message="File không có dòng nào.", key=self.key("result"))` (error rows =
   result not "Thêm mới" / "Ghi đè"). `n = result.new + result.overwrite`;
   `st.button(f"Lưu {n} dòng hợp lệ", type="primary", disabled=n == 0, key=self.key("commit"))` -> **history_dialog**.

## Dialogs (`components/dialogs.py`)
| Dialog | Title / icon | Inputs | Confirm -> use case | Success |
|---|---|---|---|---|
| `no_production_dialog` | "Không sản xuất hôm nay" `:material/block:` | text: "Đơn vị <tên> - ngày dd/mm/yyyy"; `st.text_area("Lý do (tiếng Anh)", max_chars=500, key=dlg.reason)` | `report_no_production(NoProductionRequest(unit_code, report_date, reason))` | flash UC-03 message; clear file values; bump `ver.grid` |
| `return_dialog` | "Trả lại số" `:material/undo:` | text: "Trả lại số của <đơn vị> ngày dd/mm/yyyy để đơn vị sửa."; `st.text_area("Lý do trả lại", max_chars=500)` | `return_entry(ReturnEntryRequest(report_date, unit_code, reason))` | flash UC-09 message |
| `approve_dialog` | "Duyệt báo cáo" `:material/verified:` | text: "Duyệt báo cáo ngày dd/mm/yyyy? Sau khi duyệt các đơn vị không sửa được số." | `approve_report(ReportDateRequest(report_date))` | flash UC-11 message ("... Bấm "Chép nội dung mail" để gửi.") |
| `reopen_dialog` | "Mở lại báo cáo" `:material/lock_open:` | text: "Mở lại để các đơn vị sửa số. Báo cáo tạm ẩn khỏi màn hình Báo cáo ngày."; `st.text_area("Lý do mở lại", max_chars=500)` | `reopen_report(ReopenReportRequest(report_date, reason))` | flash UC-12 message |
| `history_dialog` | "Lưu lịch sử" `:material/save:` | text: "Lưu {n} dòng hợp lệ (thêm mới {new}, ghi đè {overwrite}); {errors} dòng lỗi bị bỏ qua." | `commit_history(HistoryFileRequest(file_kind, year, file))` (`st.spinner("Đang lưu...")`) | flash = `response.message` ("Đã lưu a dòng mới, ghi đè b dòng, bỏ qua c dòng lỗi.") |
Each: buttons "Xác nhận" (primary) / "Huỷ" in `st.container(horizontal=True)`; reasons are not checked by the page
(empty reason -> backend BR-18 "Vui lòng nhập lý do." shown inside the dialog; BR-12 for the English reason).

## Coverage of section 8 / UI concept
Menu 3 groups (manifest) ✔ · S1 unit + date + badge + deadline + times ✔, monthly-plan block (Nhuộm HCM, collapsible) ✔,
file block (May) ✔, Excel-like grid Chỉ tiêu | Thực tế | Mục tiêu | % with XM1 VL old/new columns ✔, breaches in red ✔,
note templates multi + extra note ✔, "Gửi số"/"Lưu thay đổi" no confirm ✔, "Không sản xuất hôm nay" dialog ✔, buttons
locked when approved ✔ · S2 KPIs on 11, single-select table, Trả lại dialog, Nhập thay, Xem báo cáo, rest-day line ✔ ·
S3 badge, Duyệt (dialog), Mở lại (dialog), Tải Excel, 3 tabs (6 sections + notes + Lưu/Lấy lại; mail with copy; log) ✔ ·
S4 date + 30-day selectable table, read-only report, Tải Excel, no chart, empty texts ✔ · S5 6 tabs, Excel-like tables +
Lưu without confirmation, mail 4 boxes ✔ · S6 3 steps, file kind, year only for legacy knitting, KPIs, result table,
"Chỉ hiện dòng lỗi", "Lưu N dòng hợp lệ" (dialog, locked when 0) ✔.

## Streamlit functions verified (installed 1.64.0, `inspect.signature`)
- `st.data_editor(data, *, width, height, hide_index, column_order, column_config, num_rows, disabled, key, on_change, ...)`
  (via `editable_table`). Source check: a keyed editor with `num_rows="fixed"` uses a data **signature** (columns, dtypes,
  row count, disabled) as identity -> edits survive value-only changes (Screen 1 live recalculation relies on this; dtypes
  must stay fixed). Editor state in `st.session_state[key]["edited_rows"]`.
- `st.dataframe(..., on_select, selection_mode, selection_default, lazy, key)` (via `data_table`).
- `st.column_config.NumberColumn/TextColumn(max_chars, required, pinned, alignment)/DateColumn(format, min_value)/
  DatetimeColumn(format)/SelectboxColumn(options, format_func, default, required)/CheckboxColumn(default)`.
- `st.dialog(title, *, width, dismissible, icon, on_dismiss)`; `st.rerun()`.
- `st.badge(label, *, icon, color, width, help)`; `st.toast(body, *, icon, duration)`.
- `st.container(*, border, key, horizontal, gap, vertical_alignment, ...)`; `st.columns`; `st.space`.
- `st.tabs(tabs, *, default, key, on_change)` + `TabContainer.open`; `st.expander(label, expanded, *, key, icon,
  on_change)` + `.open`.
- `st.code(body, language=None, *, line_numbers, wrap_lines, height)` - built-in copy button (mail subject/body).
- `st.selectbox(..., index, format_func, key, disabled, width)`, `st.multiselect(..., default, placeholder, disabled)`,
  `st.segmented_control(..., default, required, key)`, `st.date_input(label, value, min_value, max_value, key, *, format,
  width)`, `st.number_input(..., min_value, max_value, value=None ok, step, format, placeholder)`, `st.text_area(...,
  max_chars, height, placeholder, disabled)`, `st.text_input(..., max_chars, help)`, `st.toggle`, `st.button(..., type,
  icon, disabled)`, `st.form(key, ...)`, `st.form_submit_button(label, *, type, disabled)`.
- `st.info/st.warning(body, *, icon)`, `st.caption`, `st.markdown`, `st.text`, `st.subheader`, `st.spinner`.
- Shared components: `data_table`, `editable_table` (accepts a DataFrame), `panel`, `stat_row`, `empty_state`,
  `section_title`, `file_upload`, `download_button` (lambda + `file_name`), `show_success`, `show_error`.

## Assumptions (UI)
- `SubmissionStatusResponse.counts` keys are the BR-19 labels ("Đã gửi", "Gửi trễ", "Không sản xuất", "Trả lại",
  "Chưa gửi", "Quá hạn"); "Đã gửi" counts on-time only. Status / report-status values compared by their Vietnamese labels
  ("Đang nhận số", "Đã duyệt", "Lịch sử"); the UI-build adapts to the real enum values of the DTOs.
- Unit names for codes outside `allowed_units` (Screen 5 tables, template unit column) come from a unit-name field of the
  DTOs (e.g. `unit_name`) or a name map re-exported by `dto`; the note-template "all units" code is `"ALL"` (label "Tất cả").
- `HistoryFileKind` is re-exported by `dto/history_dto.py`; labels are mapped in `components/labels.py`.
- XM1 VL pairing uses the field-name prefixes `old_` / `new_` of section 4.2a; common fields go in the "Chuyền cũ" column.
- Computed rows (`EntryRowDTO.editable == False`) are shown in a separate read-only table "Số do app tính", because a
  `data_editor` cannot lock single cells.
- Screen 1 "Mục tiêu tháng" month list = 13 months around the selected date (default = month of the selected date).
- "Chép tiêu đề" / "Chép nội dung mail" = the built-in copy button of `st.code`; before approval the body is only
  previewed in a disabled text box (no copy button).
- Screen 5 "Người nhập số" tab shows guidance only (assignment = unit roles on `/admin`, plan assumption).
- Fixed targets are changed through the extra columns "Giá trị mới" + "Áp dụng từ ngày" (default today) so the current
  row is never overwritten by accident; only rows with a new value are sent.
