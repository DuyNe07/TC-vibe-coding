# Implementation plan - daily_production_report (Báo cáo sản xuất hằng ngày)

## Summary
App cho 11 đơn vị sản xuất tự gửi số ngày (May tải được file mẫu), tự tính %, bắt ghi chú khi vượt ngưỡng; người duyệt
theo dõi, trả lại, sửa ghi chú, duyệt / mở lại, chép tiêu đề + nội dung mail tiếng Anh, xuất Excel; Ban giám đốc xem báo
cáo đã duyệt; cài đặt mục tiêu / ngưỡng / câu mẫu / ngày lễ / nội dung mail; đưa lịch sử từ 01/01/2026 vào từ file mẫu
và file cũ Dệt kim / Nhuộm / Sợi. Run mode Server, branch `vibe/thynguyen-daily-production-report-0112` (base origin/dev).

UI concept (one line per screen, details in the business document section 8):
- Screen 1 EntryPage (landing, menu "Ngành"): đơn vị + ngày, trạng thái, mục tiêu tháng (Nhuộm), file (May), bảng sửa cột Thực tế, ghi chú, Gửi số / Không sản xuất.
- Screen 2 SubmissionStatusPage (menu "Người duyệt"): ô số, bảng chọn dòng, Trả lại / Nhập thay / Xem báo cáo.
- Screen 3 ApprovalPage (menu "Người duyệt"): Duyệt / Mở lại / Tải Excel, 3 thẻ Báo cáo 6 phần / Nội dung mail / Nhật ký.
- Screen 4 DailyReportPage (menu "Báo cáo"): ngày + bảng 30 ngày, báo cáo chỉ xem, Tải Excel.
- Screen 5 SettingsPage (menu "Người duyệt"): 6 thẻ, bảng sửa trong ô + Lưu.
- Screen 6 HistoryImportPage (menu "Người duyệt"): 3 bước, Lưu N dòng hợp lệ.

## Scaffold
```
.venv/Scripts/python.exe -X utf8 scripts/new_feature.py daily_production_report --title "Báo cáo sản xuất hằng ngày" --developer thynguyen-lab --prefix thynguyen --description "Các đơn vị sản xuất tự gửi số ngày, app tính %, ghép báo cáo và soạn sẵn mail tiếng Anh để duyệt và gửi." --icon "🏭" --group "Production" --owner "PI Team - ESI"
```

## Roles (manifest)
`APPROVER` (Người duyệt) + one role per unit: `KNIT_HCM`, `KNIT_DN`, `WEAVING`, `DYE_HCM`, `SEW_XM2`, `SEW_XM3`,
`SEW_XM5`, `SEW_XM1VL`, `SPIN_1`, `SPIN_4`, `DYE_DN` (label = Vietnamese unit name). Administrators (and `current_user is
None` = tests / system) count as APPROVER. A user's units = unit roles held; APPROVER = all units.
This replaces the in-app user list of 4.1 / UC-20 / BR-60 (framework rule: never a user list inside a feature) -
recorded as Giả định (triển khai) in section 10.

## Controller contract - `DailyProductionReportController`
Module `backend/features/daily_production_report/controllers/daily_production_report_controller.py`.
DTO files in `backend/features/daily_production_report/dto/`.

| UC | Method | Request -> Response | DTO file | Cached |
|---|---|---|---|---|
| UC-01 | `open_entry_form` | `OpenEntryFormRequest(unit_code: str \| None, report_date: date \| None)` -> `EntryFormResponse(allowed_units: list[UnitOptionDTO(code,name)], unit_code, unit_name, report_date, is_rest_day, deadline: datetime \| None, status, status_label, is_late, first_submitted_at, last_edited_at, last_edited_by, report_status, locked: bool, return_reason, no_production_reason, rows: list[EntryRowDTO], note, note_templates: list[str], selected_templates: list[str], extra_note, breaches: list[str], is_sewing: bool, is_dyeing_hcm: bool, dyeing_plan: DyeingPlanDTO \| None, message)` | entry_dto.py | no (user dependent) |
| UC-25 | `preview_entry` | `PreviewEntryRequest(unit_code, report_date, values: dict[str, Decimal \| None])` -> `PreviewEntryResponse(rows: list[EntryRowDTO], breaches: list[str])` | entry_dto.py | yes |
| UC-02 | `submit_entry` | `SubmitEntryRequest(unit_code, report_date, values: dict[str, Decimal \| None], selected_templates: list[str], extra_note: str, from_file: bool)` -> `ActionResponse(message)` | entry_dto.py / common_dto.py | no |
| UC-03 | `report_no_production` | `NoProductionRequest(unit_code, report_date, reason)` -> `ActionResponse` | entry_dto.py | no |
| UC-04 | `download_sewing_template` | `SewingTemplateRequest(unit_code)` -> `FileDownloadDTO` | entry_dto.py | yes |
| UC-05 | `read_sewing_file` | `ReadSewingFileRequest(unit_code, file: UploadedFileDTO)` -> `ReadSewingFileResponse(values: dict[str, Decimal \| None], message)` | entry_dto.py | no |
| UC-06 | `save_dyeing_plan` | `SaveDyeingPlanRequest(month: str 'YYYY-MM', dyeing_total_kg, presetting_total_kg, finishing_total_kg, inbound_total_kg, working_days: Decimal)` -> `ActionResponse` | entry_dto.py | no |
| UC-07 | `get_submission_status` | `ReportDateRequest(report_date: date \| None)` -> `SubmissionStatusResponse(report_date, is_rest_day, deadline, report_status, counts: dict[str,int], rows: list[SubmissionRowDTO(unit_code, unit_name, status_label, first_submitted_at, last_edited_at, last_edited_by, has_breach, return_reason)])` | status_dto.py | no |
| UC-08 | `get_daily_report` | `ReportDateRequest` -> `DailyReportResponse(report_date, is_rest_day, status, subject, sections: list[ReportSectionDTO(number, name, heading, tables: list[ReportTableDTO(title, columns: list[str], rows: list[list[str]])], note, note_edited: bool)], missing_units: list[str], approved_by, approved_at, reopen_reason, reopened_by, reopened_at, viewable: bool, message)` | report_dto.py | no (user dependent) |
| UC-09 | `return_entry` | `ReturnEntryRequest(report_date, unit_code, reason)` -> `ActionResponse` | status_dto.py | no |
| UC-10 | `save_section_note` | `SaveSectionNoteRequest(report_date, section_number: int, text: str \| None)` (None = lấy lại ghi chú ngành) -> `ActionResponse` | report_dto.py | no |
| UC-11 | `approve_report` | `ReportDateRequest` -> `ActionResponse` | report_dto.py | no |
| UC-12 | `reopen_report` | `ReopenReportRequest(report_date, reason)` -> `ActionResponse` | report_dto.py | no |
| UC-13 | `get_mail_content` | `ReportDateRequest` -> `MailContentResponse(subject, body, can_copy: bool, message)` | report_dto.py | no |
| UC-14 | `export_report_excel` | `ReportDateRequest` -> `FileDownloadDTO` | report_dto.py | no |
| UC-26 | `get_settings` | `EmptyRequest` -> `SettingsResponse(targets: list[FixedTargetRowDTO], target_history: list[FixedTargetRowDTO], thresholds: list[ThresholdRowDTO], templates: list[NoteTemplateRowDTO], holidays: list[HolidayRowDTO], mail: MailSettingsDTO)` | settings_dto.py | yes |
| UC-15 | `save_fixed_targets` | `SaveFixedTargetsRequest(rows: list[FixedTargetRowDTO(unit_code, item_code, item_label, value, effective_from, updated_by)])` -> `ActionResponse` | settings_dto.py | no |
| UC-16 | `save_thresholds` | `SaveThresholdsRequest(rows: list[ThresholdRowDTO(rule_code, unit_name, indicator, comparison, value, active)])` -> `ActionResponse` | settings_dto.py | no |
| UC-17 | `save_note_templates` | `SaveNoteTemplatesRequest(rows: list[NoteTemplateRowDTO(id \| None, text, unit_code, active)])` -> `ActionResponse` | settings_dto.py | no |
| UC-18 | `save_holidays` | `SaveHolidaysRequest(rows: list[HolidayRowDTO(holiday_date, name)])` (full list; missing = removed) -> `ActionResponse` | settings_dto.py | no |
| UC-19 | `save_mail_settings` | `MailSettingsDTO(greeting, intro_template, closing, signature)` as request -> `ActionResponse` | settings_dto.py | no |
| UC-21 | `download_history_template` | `EmptyRequest` -> `FileDownloadDTO` | history_dto.py | yes |
| UC-22 | `preview_history` | `HistoryFileRequest(file_kind: HistoryFileKind, year: int, file: UploadedFileDTO)` -> `HistoryPreviewResponse(rows: list[HistoryResultRowDTO(unit_name, report_date, result, reason)], total, new, overwrite, errors, date_from, date_to)` | history_dto.py | no |
| UC-23 | `commit_history` | `HistoryFileRequest` -> `HistoryCommitResponse(message, created, overwritten, skipped)` | history_dto.py | no |
| UC-24 | `list_action_log` | `ReportDateRequest` -> `ActionLogResponse(rows: list[ActionLogRowDTO(at, username, action, unit_name, detail)])` | report_dto.py | no |
| UC-27 | `list_report_days` | `ListReportDaysRequest(limit: int = 30)` -> `ReportDaysResponse(rows: list[ReportDayRowDTO(report_date, status, approved_by)], latest_viewable: date \| None)` | report_dto.py | no (user dependent) |

Values keys = field names of section 4.2a (e.g. `inside_sale_kg`, `old_mo_full_day_usd`).
`EntryRowDTO(field, label, group, actual: Decimal \| None, target: Decimal \| None, percent: Decimal \| None, unit, editable, breach: bool)`.

## Pages
| Page class | Slug | Screen | menu_group |
|---|---|---|---|
| EntryPage | (landing) | Screen 1 Nhập số theo ngành | Ngành |
| SubmissionStatusPage | theo-doi | Screen 2 Theo dõi gửi số | Người duyệt |
| ApprovalPage | duyet | Screen 3 Duyệt và soạn mail | Người duyệt |
| SettingsPage | cai-dat | Screen 5 Cài đặt | Người duyệt |
| HistoryImportPage | lich-su | Screen 6 Đưa lịch sử cũ vào | Người duyệt |
| DailyReportPage | bao-cao | Screen 4 Báo cáo ngày | Báo cáo |

## Requirement Traceability Matrix
| Spec item | Description (VI) | Code element | Test | Status |
|---|---|---|---|---|
| 3 Đơn vị (11) | danh sách đơn vị, phần báo cáo | `models/enums.py::UnitCode`, `constants.py::UNITS` | test_business | ☐ |
| 4.1 / UC-20 / BR-60 | phân người nhập -> vai trò trên /admin | manifest roles, `business/access_business.py` | test_business | ☐ |
| 4.2 + 4.2a | số ngày đơn vị, ô số theo đơn vị | `models/unit_daily_entry.py`, `constants.py::UNIT_FIELDS` | test_services | ☐ |
| 4.2b | số tính | `business/calculation_business.py` | test_business | ☐ |
| 4.3 | báo cáo ngày + trạng thái | `models/daily_report.py` | test_services | ☐ |
| 4.4 | mục tiêu cố định + giá trị ban đầu | `models/fixed_target.py`, `constants.py::DEFAULT_TARGETS` | test_business | ☐ |
| 4.5 | mục tiêu tháng Nhuộm | `models/dyeing_monthly_plan.py` | test_services | ☐ |
| 4.6 | ngưỡng | `models/note_threshold.py`, `constants.py::DEFAULT_THRESHOLDS` | test_business | ☐ |
| 4.7 | cài đặt mail | `models/mail_settings.py` | test_services | ☐ |
| 4.8 | câu mẫu | `models/note_template.py` | test_services | ☐ |
| 4.9 | ngày lễ | `models/holiday.py` | test_services | ☐ |
| 4.10 | nhật ký | `models/action_log.py` | test_services | ☐ |
| 5.1 | file mẫu / file May | `builders/sewing_file_builder.py` | test_services | ☐ |
| 5.2 | file mẫu lịch sử | `builders/history_template_builder.py`, `builders/history_rows_builder.py` | test_services | ☐ |
| 5.3 | file cũ Dệt kim | `builders/legacy_knitting_builder.py` | test_services | ☐ |
| 5.4 | file cũ Nhuộm | `builders/legacy_dyeing_builder.py` | test_services | ☐ |
| 5.5 | file cũ Sợi | `builders/legacy_spinning_builder.py` | test_services | ☐ |
| 5.6 | Excel báo cáo | `builders/report_excel_builder.py` | test_services | ☐ |
| 5.7 | nội dung mail | `builders/mail_content_builder.py` | test_services | ☐ |
| UC-01..UC-27 | xem contract | `controllers/...` + `services/<uc>_service.py` | test_services | ☐ |
| BR-01..BR-05 | ngày làm việc, nghỉ, hạn gửi, ngày mặc định | `business/calendar_business.py` | test_business | ☐ |
| BR-10..BR-19 | kiểm tra số, trạng thái đơn vị | `business/entry_rules.py`, `business/entry_business.py` | test_business | ☐ |
| BR-20..BR-28 | cách tính | `business/calculation_business.py` | test_business | ☐ |
| BR-30..BR-46 | ngưỡng ghi chú | `business/threshold_business.py` | test_business | ☐ |
| BR-50..BR-58 | báo cáo, duyệt, mail, định dạng | `business/report_business.py`, `business/mail_business.py` | test_business | ☐ |
| BR-61..BR-66 | cài đặt | `business/settings_rules.py` | test_business | ☐ |
| BR-70..BR-75 | file | `business/file_rules.py`, `business/history_business.py` | test_business | ☐ |
| Screen 1..6 + UI concept | trang | `frontend/features/daily_production_report/pages/*.py` | tests/architecture/test_pages_render.py | ☐ |
| AC-01..AC-40, AC-04b | nghiệm thu | tests named `test_ac_xx_*` where testable | test_services / test_business | ☐ |

## Steps
- [x] Step 0 UI concept recorded
- [x] Scaffold
- [x] Backend (section 9) - ALL CHECKS PASSED (607 passed)
- [x] UI design (section 10)
- [x] UI build (section 11) - ALL CHECKS PASSED (612 passed)
- [x] Gateway registration check (26 use cases + ping)
- [x] Navigation check (6 pages, roles APPROVER + 11 units)
- [ ] Scaffold ping removed - NOT possible: deleting files is refused by the safety guard; `ping` kept (no page calls it), `pages/main_page.py` emptied to a docstring
- [x] Document updated (section 10 assumptions, section 11, Status Implemented)
- [x] Verify (Step 5): check.py ALL CHECKS PASSED; doctor.py: features load OK, app answers health, but the shared database server 172.22.0.79:5433 refused the connection (migrations step) -> APP IS NOT HEALTHY for an environment reason
- [ ] Report

## Implementation assumptions
- Phân đơn vị = vai trò đơn vị trên /admin (thay UC-20, BR-60, mục 4.1).
- Thêm UC-25 (xem trước số tính), UC-26 (xem cài đặt), UC-27 (danh sách ngày báo cáo) cho giao diện đã chốt.
- Screen 5 lưu cả bảng một lần (UC-15..UC-18 nhận danh sách dòng).

## Fix log
- Baseline check: 8 failures for `sewing_productivity` -> cause: only `__pycache__` folders left from the previous
  branch (that feature is not on `dev`) -> moved both cache-only folders to the session scratchpad (not deleted) ->
  re-verified in Step 5.
- `check.py --fix` reformatted 6 files of other features / framework -> cause: ruff format runs repo-wide -> saved the
  diff to the scratchpad and reverse-applied it; UI build used ruff on its own folder only -> `git status` shows no
  change outside the feature.
- doctor.py "Database is not up to date" / ConnectionRefused 172.22.0.79:5433 -> cause: this machine cannot reach the
  company database server (environment, not code) -> reported to the user; not editable here.
