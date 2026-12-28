# Implementation plan - woven_costing (Tính giá vải dệt), đợt 1

## 1. Summary
Ứng dụng "Tính giá vải dệt" thay 2 file Excel tính giá HCM / TCDN.
- SO tải dữ liệu vải Peace / WFX, quản lý tỷ giá, bộ định mức, tham số chung có ngày hiệu lực, hệ số theo mã hàng,
  ngày lễ, khách hàng.
- Sales lập costsheet (sợi, ngành Dệt, nhuộm HCM / TCDN, giá bán, lợi nhuận), gửi duyệt, tạo phiên bản, chốt đơn với
  OC, in nhãn.
- Trưởng team / trưởng đơn vị duyệt.
- Mọi người xem danh sách tổng hợp, xuất Excel.

UI concept, một dòng mỗi màn hình (nhóm menu Sales: 1-3, Phòng SO: 4-7):
1. Danh sách costsheet: bộ lọc + ô tổng hợp + bảng chọn dòng + Tạo / Mở / Xuất Excel.
2. Costsheet: tiêu đề + ô tóm tắt + form thông tin đơn + thẻ (Thông số vải, Sợi, Ngành Dệt, Nhuộm, Giá bán, Tham số,
   Cảnh báo, Lịch sử) + thanh nút theo trạng thái; bảng dòng sửa trong ô.
3. Việc chờ tôi: các bảng theo nhóm, chọn dòng + Mở.
4. Dữ liệu mã vải: thẻ Tải Peace/WFX, thẻ Tra cứu & nhập tay.
5. Định mức và tham số: thẻ Bộ định mức, Tham số chung, Hệ số theo mã hàng, Ngày lễ.
6. Tỷ giá: form + bảng.
7. Khách hàng: tìm + bảng + tải danh sách + sửa.

Hỏi lại (dialog) trước Gửi duyệt, Duyệt, Trả lại, Chốt đơn, Hủy, Lưu dữ liệu vải, Lưu bộ định mức.

## 2. Scaffold (done)
`.venv/Scripts/python.exe -X utf8 scripts/new_feature.py woven_costing --title "Tính giá vải dệt" --developer Xuan2894
--prefix xuan2894 --description "..." --icon "🧵" --group "Kinh doanh Woven" --owner "Sales Woven (team FS)"`

Bảng dữ liệu: `xuan2894__woven_costing__<name>`; URL `/soteam-woven-costing` (đổi 2026-11-25 từ `/xuan2894-woven-costing`
theo yêu cầu người dùng, giống app tính giá sợi `/soteam-yarn-costing`; bảng dữ liệu không đổi).

## 3. Reference material (absolute paths, read-only)
- Excel HCM: `D:/Vibe Coding/Woven-fabric/Format/Tinh Gia Det - HCM (Official) 2026 07 01.xlsm` (sheet CostSheet, DM *,
  Định mức Dệt, TỔNG HỢP, DATAHCM, Dữ liệu, PRINT).
- Excel TCDN: `D:/Vibe Coding/Woven-fabric/Format/Tinh Gia Det - TCDN (Official) 2026 07 01 .xlsm` (CostSheet, Tiêu chuẩn,
  HC CPB Tenter, Tên Công Đoạn, DATA1).
- Raw master files: `D:/Vibe Coding/Woven-fabric/Format/Master vai/Raw data - Peace/*.xlsx`,
  `.../Raw data - WFX/*.xlsx`.
- Real costsheets for AC-09: `D:/Vibe Coding/Woven-fabric/Format/File kết quả/*.xlsm`.
- Cell-by-cell formula dumps (text, "cell<TAB>formula<TAB>=> value"):
  `C:/Users/ADMIN/AppData/Local/Temp/claude/2402ece84ee0c194/a2465582-cadd-408e-bf46-a8231a32b5c1/scratchpad/dump/HCM__CostSheet.txt`,
  `.../dump/TCDN__CostSheet.txt`, `.../formulas_full.txt` (DM Se, DM 2025, DM Mac Kiem, dyeing rows, TỔNG HỢP, Tiêu
  chuẩn, HC CPB Tenter), `.../res/R1HCM__CostSheet.txt` … `R4TCDN__CostSheet.txt` (the 4 real files).

## 4. Controller contract (`WovenCostingController`, `backend/features/woven_costing/__init__.py`)
Roles (manifest `roles`, admin ticks on `/admin`):
- `SALES` (Sales), `TRUONG_TEAM` (Trưởng team), `TRUONG_DON_VI` (Trưởng đơn vị), `SO` (Phòng SO), `PD` (PD);
- `FS1` (Team FS1), `FS2` (Team FS2).

`current_user is None` (tests) = mọi quyền. Admin không có vai trò tự động; admin (all_apps) coi như SO + TRUONG_DON_VI.
Role codes / labels live in `dto/common_dto.py` (`ROLE_LABELS`, `RoleCode`) so the manifest imports them.

Ký hiệu cột Cache: C = `@cached_query`.

| UC | Method | Request / Response (file) | Cache |
|---|---|---|---|
| UC-01 | `preview_fabric_import` | `PreviewFabricImportRequest(files: list[UploadedFileDTO])` / `FabricImportPreviewResponse(counts…, rows)` (`fabric_dto.py`) | |
| UC-02 | `save_fabric_import` | same request / `FabricImportSaveResponse(new_count, changed_count, missing_yarn_count, message)` | |
| UC-03 | `save_fabric` | `SaveFabricRequest(is_new, fabric fields, yarns: list[FabricYarnDTO])` / `SaveFabricResponse(tcfno, message)` | |
| UC-04 | `search_fabrics` | `SearchFabricsRequest(keyword, source, missing_yarn_only, selected_tcfno)` / `SearchFabricsResponse(rows, detail)` | C |
| UC-05 | `save_exchange_rate` | `SaveExchangeRateRequest(month, year, rate)` / `MessageResponse` (`master_dto.py`) | |
| UC-06 | `download_norm_template` | `EmptyRequest` / `FileDownloadDTO` | C |
| UC-07 | `save_norm_set` | `SaveNormSetRequest(file, effective_from, note)` / `SaveNormSetResponse` | |
| UC-08 | `view_norm_set` | `ViewNormSetRequest(norm_set_code optional)` / `NormSetResponse(sets list, selected tables)` | C |
| UC-09 | `save_parameter_set` | `SaveParameterSetRequest(effective_from, values…)` / `MessageResponse` | |
| UC-10 | `save_fabric_factor` | `SaveFabricFactorRequest(id optional, fields)` / `MessageResponse` | |
| UC-11 | `save_holiday` | `SaveHolidayRequest(action add/delete, date, name)` / `MessageResponse` | |
| UC-12 | `save_customer_import` | `CustomerImportRequest(file)` / `CustomerImportResponse(added, skipped, rows)` | |
| UC-13 | `update_customer` | `UpdateCustomerRequest(id, name, customer_code, team, active)` / `MessageResponse` | |
| UC-14 | `update_fabric_override` | `UpdateFabricOverrideRequest(costsheet_id, specs, yarns)` / `CostsheetResponse` (`costsheet_dto.py`) | |
| UC-15 | `create_costsheet` | `CreateCostsheetRequest(header fields)` / `CostsheetResponse` | |
| UC-16 | `calculate_costsheet` | `CostsheetInputRequest(costsheet_id optional, full input)` / `CostsheetResponse` (not saved) | |
| UC-17 | `save_draft` | `CostsheetInputRequest(… , confirm_yarn_prices: bool)` / `CostsheetResponse` | |
| UC-18 | `add_customer` | `AddCustomerRequest(name, customer_code, confirm_new)` / `AddCustomerResponse(created, similar)` | |
| UC-19 | `copy_costsheet` | `CostsheetActionRequest(costsheet_id)` / `CostsheetResponse` | |
| UC-20 | `submit_costsheet` | `CostsheetActionRequest(costsheet_id)` / `CostsheetResponse(+ warnings, auto_approved)` | |
| UC-21 | `approve_costsheet` | `CostsheetActionRequest` / `CostsheetResponse` | |
| UC-22 | `return_costsheet` | `CostsheetActionRequest(costsheet_id, reason)` / `CostsheetResponse` | |
| UC-23 | `new_version` | `CostsheetActionRequest` / `CostsheetResponse` | |
| UC-24 | `save_oc` | `SaveOcRequest(costsheet_id, oc_no, close_order: bool)` / `CostsheetResponse` | |
| UC-25 | `cancel_costsheet` | `CostsheetActionRequest(costsheet_id, reason)` / `CostsheetResponse` | |
| UC-26 | `print_label` | `PrintLabelRequest(labels: list[LabelInputDTO(tcfno, remark)])` / `FileDownloadDTO` | |
| UC-27 | `list_costsheets` | `ListCostsheetsRequest(filters…)` / `CostsheetListResponse(rows, kpis)` (`list_dto.py`) | |
| UC-28 | `export_costsheets` | same request / `FileDownloadDTO` | |
| UC-29 | `get_costsheet` | `GetCostsheetRequest(costsheet_id or costsheet_no + version)` / `CostsheetResponse` (+ versions, history, allowed_actions) | |
| UC-30 | `list_my_tasks` | `EmptyRequest` / `MyTasksResponse(groups)` | |
| UC-31 | `list_exchange_rates` | `EmptyRequest` / `ExchangeRateListResponse` | C |
| UC-32 | `list_parameter_sets` | `EmptyRequest` / `ParameterSetListResponse(sets, latest)` | C |
| UC-33 | `list_fabric_factors` | `EmptyRequest` / `FabricFactorListResponse` | C |
| UC-34 | `list_holidays` | `EmptyRequest` / `HolidayListResponse` | C |
| UC-35 | `list_customers` | `ListCustomersRequest(keyword)` / `CustomerListResponse` | C |
| UC-36 | `preview_customer_import` | `CustomerImportRequest(file)` / `CustomerImportResponse` (nothing saved) | |
| UC-37 | `preview_norm_set` | `SaveNormSetRequest` / `NormSetPreviewResponse(sheet counts, changes, errors)` | |
| UC-38 | `get_costsheet_options` | `EmptyRequest` / `CostsheetOptionsResponse(customers, lists of values, current user roles/team)` | |
| UC-39 | `list_fabric_imports` | `EmptyRequest` / `FabricImportLogResponse(last 5)` | C |

`list_costsheets`, `get_costsheet`, `list_my_tasks`, `get_costsheet_options` depend on the current user, so they are
not cached.

Pages (`frontend/features/woven_costing/pages/`):

| Page class | Slug | Screen | Menu group |
|---|---|---|---|
| `CostsheetListPage` | (landing) | 1 | Sales |
| `CostsheetPage` | `costsheet` | 2 | Sales |
| `MyTasksPage` | `viec-cho-toi` | 3 | Sales |
| `FabricDataPage` | `ma-vai` | 4 | Phòng SO |
| `NormParameterPage` | `dinh-muc` | 5 | Phòng SO |
| `ExchangeRatePage` | `ty-gia` | 6 | Phòng SO |
| `CustomerPage` | `khach-hang` | 7 | Phòng SO |

## 5. Requirement Traceability Matrix
Status is ticked by the lead after verification.

| Spec item | Description (VI) | Code element | Test | Status |
|---|---|---|---|---|
| 4.1-4.3 | Mã vải, sợi, nhật ký tải | models/fabric.py, fabric_import.py | test_master_services.py | ✅ |
| 4.4, 4.7-4.9 | Tỷ giá, hệ số, ngày lễ, khách hàng | models/master.py | test_master_services.py | ✅ |
| 4.5 | Bộ định mức (12 bảng) | models/norm_set.py, seed_norms.py | test_master_services.py, test_calculation.py | ✅ |
| 4.6 | Bộ tham số | models/parameter_set.py | test_master_services.py | ✅ |
| 4.11-4.20 | Costsheet | models/costsheet*.py | test_costsheet_flow.py | ✅ |
| F-01..F-04, F-06 | File Peace / WFX, khách hàng | builders/file_readers.py | test_master_services.py | ✅ |
| F-05 | Bộ định mức | builders/norm_file_builders.py | test_master_services.py | ✅ |
| F-07, F-08 | Nhãn Word, danh sách Excel | builders/document_builders.py | test_costsheet_flow.py | ✅ |
| UC-01..UC-39 | xem mục 4 | controller + services/ | test_costsheet_flow.py, test_master_services.py | ✅ |
| BR-01..BR-80 | xem tài liệu mục 7 | business/*.py | test_rules.py, test_calculation.py | ✅ |
| AC-01..AC-43 | xem tài liệu mục 9 | | test_ac09_real_costsheets.py + các test trên; giao diện: test_pages_render | ✅ |
| Screens 1-7 | xem UI concept | frontend/features/woven_costing/pages/*.py | tests/architecture/test_pages_render.py | ✅ |

## 6. Steps
- ✅ Step 0 UI concept recorded
- ✅ Scaffold
- ✅ Backend (section 9) - ALL CHECKS PASSED
- ✅ UI design (section 10)
- ✅ UI build (section 11) - ALL CHECKS PASSED
- ✅ Gateway registration check (39 use cases + ping)
- ✅ Navigation check (7 pages, landing = CostsheetListPage, 2 menu groups, roles)
- ✅ Scaffold ping: kept (its scaffold test may not be deleted); no page calls it
- ✅ Document updated (sections 10, 11, Status = Implemented)
- ✅ Verify (Step 5): ALL CHECKS PASSED (417 tests), APP IS HEALTHY
- ✅ Report

## 7. Implementation assumptions
- UC-31..UC-39 thêm cho các bảng / thao tác màn hình cần (chỉ đọc hoặc xem trước), áp dụng BR có sẵn.
- Initial data: bộ định mức, bộ tham số, hệ số ES1702…, danh mục được tạo sẵn từ số của file Excel khi bảng còn trống
  (seed, hiệu lực 2026-01-01).

## Fix log
- `check.py --fix` reformatted 5 files of other parts of the repo.
  - Cause: `ruff format .` runs over the whole repository.
  - Fix: restored the 5 files with the user's approval; later formatting runs only on the feature folders.
  - Verification: git status shows no change outside the feature except the registry line.
- Removing the scaffold ping test was refused (tests may not be deleted).
  - Fix: restored the ping DTO, service and controller method; no page uses them.
  - Verification: ALL CHECKS PASSED.
- doctor reported "Database is not up to date" (core and yarn_costing pending on the local database).
  - Fix: ran scripts/migrate.py.
  - Verification: APP IS HEALTHY.
- run.ps1 created `.env` from `.env.example` with empty Postgres values and stopped at the migration (POSTGRES_PORT
  empty).
  - Cause: environment, not feature code.
  - Fix: removed that unchanged template copy, so the local default database is used again.
  - Verification: doctor app check health ok.
- 2026-12-23 | Phiếu CS-ABLE-2026-00022 (EM04150201): app gợi ý 1 dòng Se "75D + CB" 978,76 kg, đúng ra "75D + CB" 8,91 kg và "75D" 969,85 kg | sợi "WHITE C 20D + DTY 75D" của mã vải có 2 phần; phần DTY 75D bị coi là carbon vì tên sợi có "WHITE C", rồi cả 2 phần bị ghép vào sợi 75D thường | `business/hint_business.py`: `is_carbon_yarn` (phần chính của sợi ghép không phải carbon), `carbon_partners` (carbon của sợi ghép ở lại với phần chính cùng sợi; carbon riêng ưu tiên sợi chính chưa có carbon) | `test_fix_blended_carbon_20261223.py` (5 test) | check.py, doctor.py; tính lại phiếu trên: đúng 2 dòng; 14 phiếu có carbon còn lại không đổi gợi ý

## Notes
- Branch: lệnh `git checkout -b … origin/dev` ban đầu bị từ chối vì file `docs/plans/business-analysis-plan.md`
  (Prompt 1) trùng tên file đã có trên dev.
- Đã đổi tên file đó thành `docs/plans/woven_costing-business-analysis-plan.md` rồi tạo nhánh
  `vibe/xuan2894-woven_costing-2011`.
- Đổi giao diện Màn hình 2 (2026-11-23): khung "Chuỗi nhu cầu" hiện chữ "None" ở ô trống -> cột số của bảng hiện ô
  rỗng thành "None" -> chuyển 4 cột số của khung sang chữ đã định dạng kiểu Việt Nam (ô rỗng để trống) -> kiểm tra
  trên trình duyệt + ALL CHECKS PASSED.
- 2026-11-25 | WR (TCDN, costsheet và phiếu gia công nhuộm) thiếu dòng Kiểm trung gian, tiêu hao nhuộm cộng thêm 1% WR
  | so với file "Tinh Gia Det - TCDN" (dòng 91, 104, ô E41): file tự thêm dòng "Kiểm trước WR" (Kiểm Trung Gian) khi
  chọn WR và cộng tiêu hao dòng đó; không cộng 1% tenter của WR (đã nằm trong 4%) | thêm dòng "Kiểm trước WR", tiêu hao
  nhuộm cộng tiêu hao Kiểm Trung Gian thay cho WR; giữ chia chi phí WR cho (1 − 1%) theo người dùng; màn hình nhắc
  "không cần chọn Kiểm Trung Gian nữa" | test_fix_wr_20261125.py (4 test) | ALL CHECKS PASSED (476), APP IS HEALTHY,
  trình duyệt: chọn WR thì tự tính lại.
- 2026-11-25 | Màn hình 8: gõ g/m (hoặc chọn WR) trước khi gõ mã hàng thì dòng biến mất; ô chữ trống hiện "None" |
  dòng chỉ được giữ khi có mã hàng / số lượng / đơn giá | giữ dòng khi có bất kỳ ô hoặc lựa chọn nhuộm nào; ô chữ trống
  để rỗng | test_fix_job_lines_20261125.py (3 test) | ALL CHECKS PASSED (479), APP IS HEALTHY; trình duyệt (tab riêng,
  không lưu): GC-CONG84 gõ g/m 245 giữ dòng, chọn D.W/R hiện dòng "Kiểm trước WR"; CS-ICHI-2026-00001 chọn W/R (C6):
  có dòng "Kiểm trước WR", tiêu hao nhuộm giữ 4%.
- 2026-12-01 | (1) Costsheet / phiếu gia công: xoá các dòng app đã thêm từ Process reference rồi bấm lại "Lấy công đoạn
  từ Process reference" -> bảng vẫn trống (app có tính ra 3 công đoạn); (2) costsheet: sau khi bấm nút (hoặc khi số cảnh
  báo của thẻ đổi) trang nhảy về thẻ "Giá bán & lợi nhuận" | (1) các dòng mới giống hệt các dòng của kết quả đang có ->
  trang coi như không đổi, không vẽ lại bảng, bảng vẫn giữ thao tác xoá; (2) tên thẻ kèm số cảnh báo ("Nhuộm" ->
  "Nhuộm (1)"), tên đổi thì thẻ đang mở bị mất | (1) nút đã thêm dòng -> luôn tính lại và vẽ lại bảng
  (`components/process_reference.py` FORCE_CALC, `pages/costsheet_page.py`, `pages/dyeing_job_page.py`); (2) app nhớ thẻ
  đang mở theo tên thẻ và mở lại đúng thẻ khi tên đổi (`pages/costsheet_page.py` TAB_CHOICE) | chỉ phần màn hình:
  test_pages_render + trình duyệt | ALL CHECKS PASSED (788), APP IS HEALTHY; trình duyệt (không lưu): CS-ASTY-2026-00012
  thẻ Nhuộm, Số lượng 1000, bấm nút -> thẻ vẫn "Nhuộm (1)", "Đã thêm 3 công đoạn…"; xoá 3 dòng, bấm lại -> 3 dòng trở lại;
  GC-SONE-2026-00001 dòng 1 xoá Coating, Cire, bấm lại -> "Đã thêm 2 công đoạn…: Coating, Cire".
- 2026-12-02 | Cone gợi ý "150D + 30D" cho sợi BR1 30D/6F/1 (carbon) | BR-100 d chỉ ghi "CB" khi chi số có CB (tên CARBON / CACBON…), tên BR1 / WHITE C / BLACK C vẫn ghi chi số | người dùng chốt: mọi sợi carbon se chung ghi "CB" ("150D + CB"); sửa `business/cone_business.py` minor_part, BR-100 d và AC-84 trong tài liệu | AC-84 (test_cone_split_20261125) đổi kết quả mong đợi theo quy tắc mới | ALL CHECKS PASSED (813), APP IS HEALTHY
- 2026-12-02 | Tải costsheet từ Excel, thử với 10 file thật (Format/File kết quả/DT T10): "Sợi + tiêu hao" lệch 15-35%, mã vải có 2 dòng sợi cùng tên bị ghép nhầm giá, công đoạn nhuộm báo thiếu cả bước chuẩn khi file chưa chọn nguyên liệu | Excel U10 = tiền sợi / (mét mộc × (1 − % mộc B,C)) chứ không phải / mét đặt; ghép dòng sợi theo tên lấy dòng đầu tiên; không có nguyên liệu nhuộm thì không có quy trình chuẩn để bỏ ra | `business/costsheet_import_business.py`: app_parts (đ/m mộc đạt), pair_yarns (ghép lần lượt), không so công đoạn khi chưa có nguyên liệu | test test_same_yarn_name_twice_and_yarn_cost_basis | sau sửa: sợi, nhuộm, giá bán khớp Excel ở cả 5 file chạy được
- 2026-12-03 | Bảng "So sánh Excel – App" hiện "-0,00" (cột Chênh lệch / Chênh lệch %) khi app và file gần như bằng nhau | số âm rất nhỏ (-0,001) làm tròn còn 0 nhưng vẫn giữ dấu trừ | `components/excel_import.py` _number: số làm tròn bằng 0 thì bỏ dấu trừ ("0,00"), áp cho cả cột Excel, App, Chênh lệch, Chênh lệch % | chỉ phần màn hình: test_pages_render + thử _number (-0,001 -> "0,00", -0,5 -> "-0,50") + trình duyệt
- 2026-12-04 | Duyệt giá ngành: "Duyệt tất cả các dòng còn lại" (file OC) và "Lưu kết quả kiểm" hiện khung đỏ "too many values to unpack" (việc duyệt vẫn lưu); cùng lỗi ở Việc chờ tôi "Trả lại" và Yêu cầu báo giá "Từ chối". Ô trống hiện chữ "None" (Lý do ở Việc chờ tôi, Số kg ở Báo cáo doanh thu); ô "Chênh lệch (kg)" Se hiện "-0,00" | lúc thêm email (2026-12-03) 4 hộp xác nhận trả về nguyên kết quả thay vì (thông báo, cảnh báo); ô không có giá trị đưa thẳng vào bảng; ô Se chưa dùng quy tắc bỏ dấu trừ của số làm tròn bằng 0 | 4 hộp xác nhận dùng `with_mail(...)`; `r.reason or ""`, Số kg định dạng số hoặc để trống; quy tắc -0,00 chuyển sang `components/numbers.py` number_text, dùng cho bảng So sánh và ô Se | test_fix_dialog_20261204 (mọi hộp xác nhận phải trả về thông báo + cảnh báo) | ALL CHECKS PASSED (900), APP IS HEALTHY; trình duyệt cổng 8599: Dệt HCM "Lưu kết quả kiểm" CS-TOYO-2026-00013 -> "Đã duyệt 1 phiếu, từ chối 0 phiếu.", Việc chờ tôi cột Lý do để trống
- 2026-12-07 | Lịch sử email (và các bảng có cột ngày giờ khác: Ngày duyệt, Ngày gửi duyệt, Lúc tải, Lúc cập nhật, Lịch sử thao tác...) hiện giờ sớm 7 tiếng (gửi 16:24, màn hình ghi 09:24) | giờ lưu theo giờ quốc tế (UTC); cột ngày giờ của bảng hiển thị nguyên giờ đó, không đổi sang giờ máy | `components/numbers.py` local_dt (đổi sang giờ máy, bỏ múi giờ), bọc mọi giá trị ngày giờ đưa vào bảng ở 15 màn/thành phần của tính năng, cả dòng chọn file ở Duyệt giá ngành | chỉ phần màn hình: test_pages_render + thử local_dt (04/12 09:24 UTC -> 16:24, None -> None) | ALL CHECKS PASSED (911), APP IS HEALTHY; email Việc chờ tôi 04/12 thật trong dữ liệu: 09:24:02 UTC -> 04/12/2026 16:24; nhật ký app không lỗi
- 2026-12-07 | Tải file costsheet TCDN có Chi phí phát sinh (EF15690111, E41 Tiêu Hao Nhuộm = 4%): phiếu nháp ghi tiêu hao nhuộm 0%, mét mộc thiếu | lấy tiêu hao của quy trình phát sinh ở ô F90 (ô tiêu hao của dòng quy trình chuẩn, để trống) thay vì ô Tiêu Hao Nhuộm E41 (BR-17, BR-128(e)) | `business/costsheet_import_business.py` tcdn(): extra_cost_loss_rate = E41 khi có chi phí phát sinh | test_fix_import_loss_20261207 (có phát sinh -> 4% và dye_loss_rate 4%; không có phát sinh -> để trống, dùng tiêu hao chuẩn) | ALL CHECKS PASSED (911), APP IS HEALTHY
- 2026-12-07 | Costsheet: ô Số OC nằm trong mục "Thông tin thêm" luôn thu gọn nên không thấy, bấm "Lưu OC" khi ô trống vẫn lưu "OC (trống)" | mục chỉ tự mở khi độ co thấp chưa có lý do | `components/costsheet_order.py`: mục "Thông tin thêm" mở sẵn, người dùng bấm tiêu đề để thu gọn (người dùng chọn cách này thay vì chuyển ô Số OC) | chỉ phần màn hình: test_pages_render | ALL CHECKS PASSED, APP IS HEALTHY; trình duyệt cổng 8599: CS-TOYO-2026-00014 mở ra thấy ngay Số OC
- 2026-12-07 | Dòng "Kiểm của ngành: Nhuộm TCDN – Đã duyệt (…, 07/12/2026 03:23)" trên costsheet / phiếu gia công, file Excel của Duyệt giá ngành (Ngày gửi duyệt, Ngày tạo, Ngày hoàn thiện) và cột Ngày duyệt của file Excel Danh sách costsheet ghi sớm 7 tiếng (duyệt lúc 10:23) | phần chữ và file Excel bỏ múi giờ mà không đổi sang giờ máy (giờ lưu theo giờ quốc tế) | `business/department_review_business.py` doc_summary, `builders/department_builders.py` _naive, `builders/document_builders.py` Ngày duyệt: đổi sang giờ máy trước khi ghi | test_fix_local_time_20261207 (dòng kiểm của ngành, giờ ghi vào Excel) | ALL CHECKS PASSED, APP IS HEALTHY; trình duyệt cổng 8599
- 2026-12-07 | Phiếu gia công nhuộm: trưởng đơn vị không "Trả lại" kèm lý do được; trên trang có nhiều mục "Trả lại / Hủy phiếu" mờ (4-7 mục, chen giữa bảng mã hàng) bấm không có tác dụng | các mục thu gọn có gắn tên riêng (key) để lại bản mờ sau mỗi lần trang tải lại khi phần phía trên đổi (Nháp -> Chờ duyệt); chỉ mục dưới hàng nút là thật | bỏ tên riêng của các mục thu gọn: `pages/dyeing_job_page.py` (Danh sách phiếu, Tạo phiếu, Báo giá riêng từng mặt hàng, Bảng giá, Trả lại / Hủy phiếu), `components/costsheet_dyeing.py` (Chi phí phát sinh, 2 chỗ), `pages/department_review_page.py` (Bộ lọc); mục "Tải danh sách khách hàng" giữ vì cần biết đang mở hay đóng | test_fix_ghost_expander_20261207 (các màn đổi theo trạng thái không có mục thu gọn gắn tên riêng) | ALL CHECKS PASSED, APP IS HEALTHY; trình duyệt cổng 8599 (bản cũ: mục mờ mang dấu tên riêng, tăng sau mỗi lần bấm)
- 2026-12-08 | Danh sách costsheet: "Tải costsheet từ Excel" báo lỗi trang ('list' object has no attribute 'customers') khi file không ghi khách hàng (hoặc khách chưa có trong danh mục), nên không chọn được khách để tạo phiếu | trong `_excel_import` tên "options" (các danh mục của app, ô Khách hàng cần) bị ghi đè bằng danh sách trang tính giá của file | `pages/costsheet_list_page.py`: đặt tên riêng `sheet_choices`; ô "Khách hàng" ở phần kết quả hiện khách vừa chọn (cũng áp dụng cho `components/job_import.py`) | test_fix_customer_box_20261208 (không màn nào ghi đè danh mục của app; test thấy được lỗi cũ) | ALL CHECKS PASSED, APP IS HEALTHY; trình duyệt cổng 8599: file longgiang.xlsm (không ghi khách) -> hiện ô Khách hàng, chọn S.ONE TEXTILE LTD -> nút "Tạo phiếu nháp" bấm được (không tạo phiếu thử)
- 2026-12-09 | Báo cáo doanh thu, thẻ "OC chưa có đơn giá": gửi yêu cầu Sales thành công thì câu báo "Đã gửi yêu cầu …" hiện tít trên đầu trang (đang nhìn ở dưới nên tưởng chưa gửi), dòng vừa gửi vẫn còn dấu tick và nút vẫn "Gửi yêu cầu Sales (1)" | câu báo dùng chỗ báo chung đầu trang; bảng giữ nguyên tên nên giữ dấu tick sau khi trang tải lại | `components/flash.py`: thêm tên chỗ báo riêng (mặc định vẫn là đầu trang); `pages/revenue_report_page.py`: câu báo hiện ngay dưới nút gửi, bảng đổi tên sau mỗi lần gửi thành công để bỏ dấu tick | lỗi chỉ ở màn hình: test_pages_render + nhật ký là phần tái hiện | ALL CHECKS PASSED (952 passed), APP IS HEALTHY; trình duyệt cổng 8601 (không gửi mail): Nhuộm HCM 11/2026, OC 7777.2 -> "Đã gửi yêu cầu YC-HCM-2026-00001 cho Quản trị hệ thống." ngay dưới nút, bỏ tick, nút về (0); nhật ký không có lỗi
- 2026-12-18 | Tải costsheet Excel (TCDN): file đã chọn tính năng WR ở ô E91 (vd "NON-PFC (C0)") vẫn bị ghi điểm bất thường "Thiếu công đoạn WR (theo quy trình ngành)" | so với quy trình ngành (BR-131 g) chỉ lấy các dòng "Ngoài QT tiêu chuẩn" (D92..D103), bỏ qua ô tính năng WR, dù app vẫn tính chi phí WR từ ô này | `business/costsheet_import_business.py`: `file_stages()` thêm công đoạn WR khi file có tính năng WR (chỉ 1 lần nếu file cũng ghi dòng WR) | `test_fix_wr_stage_20261218.py` (3 test) | check.py ALL CHECKS PASSED, doctor APP IS HEALTHY, chạy lại file "EF32690124TLNRX400-BLUEJAY-8956.2.3.4 (1)": chỉ còn "Thiếu công đoạn Cire" (đúng).
- 2026-12-18 | Duyệt giá ngành (TCDN): phiếu đã chọn tính năng WR vẫn hiện "Thiếu: WR" khi so với quy trình của OC | so công đoạn (BR-112, BR-114) chỉ đếm các dòng công đoạn Sales nhập, bỏ qua tính năng WR | `business/department_review_business.py` `_stage_gaps`: tính năng WR = công đoạn WR (1 lần); tên chung `WR_STAGE` trong `business/process_ref_business.py` | `test_fix_wr_review_20261218.py` | check.py ALL CHECKS PASSED, doctor APP IS HEALTHY; phiếu không chọn WR vẫn hiện "Thiếu: WR"
- 2026-12-24 | Giao diện tiếng Anh: ô số hiện "17.000" thay vì "17,000" (mọi số từ 1.000); cửa sổ duyệt GP dưới ngưỡng còn "GP dưới ngưỡng", ô số phiếu ghi "Document no.", dòng "Lý do:" và tiêu đề các khối trên phiếu ("Thông tin đơn", "Chỉ xem") chưa dịch; bảng Hóa chất pha lưu số phần từ 1.000 bị nhỏ đi 1.000 lần khi dùng tiếng Anh | số đã viết kiểu tiếng Anh lại bị đổi thêm lần nữa khi dịch; câu ghép "<số phiếu>: ..." và "Lý do: ..." không có trong từ điển; "Số phiếu" có 2 nghĩa; bảng Hóa chất pha luôn đọc số kiểu tiếng Việt | `components/i18n_text.py` (`DONE`, `done_number`), `components/i18n.py` (`_drawn`, `_tile_label`, `editable_table`), `components/marks.py`, `pages/my_tasks_page.py`, `pages/chemical_price_page.py` (`_parts`), `business/translation_texts.py` | `test_fix_english_approval_20261224.py` (chữ); phần số chỉ ở màn hình: test_pages_render | check.py ALL CHECKS PASSED, doctor APP IS HEALTHY; chụp lại màn hình tiếng Anh với phiếu mẫu
- 2026-12-25 | Tải file phiếu gia công nhuộm: Santa / Bonding / Coating / Soaping nhập giá hóa chất 0 thì mất công đoạn, thiếu giá sản xuất; giá hóa chất 0 không có cảnh báo | app chỉ nhận ô > 0 (file NGC: ô 0 vẫn là có làm, chỉ ô trống mới bỏ); cảnh báo chỉ xét ô trống | `business/dyeing_job_import_business.py` (`stages`), `business/dyeing_tcdn_business.py`, `business/dyeing_job_business.py` | `test_fix_zero_chemical_20261225.py` (10 test) | check.py ALL CHECKS PASSED, doctor APP IS HEALTHY; màn hình: bản sao file S-ONE với Santa = 0
- 2026-12-28 | Email báo cáo doanh thu ngành (E-12) đổi USD theo tỷ giá tháng (25.860) thay vì tỷ giá báo cáo năm (24.200); dòng "Tổng doanh thu" thiếu Chênh lệch GC | nội dung email còn dùng số cũ trước BR-200 và BR-122 (sửa 2026-12-21), màn hình và file F-14 đã đúng | `business/email_business.py` `revenue_report`: `report_rate`, `grand_total` | `test_fix_revenue_mail_rate_20261228.py` (5 test: 3 ngành, năm chưa có tỷ giá, lưu / tính lại khớp màn hình và file đính kèm) | check.py ALL CHECKS PASSED (1.388 test), doctor APP IS HEALTHY; chưa gửi email thật
