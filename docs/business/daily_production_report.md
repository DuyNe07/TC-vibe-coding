# Báo cáo sản xuất hằng ngày

| Feature key | `daily_production_report` (= folder name in `backend/features/` and `frontend/features/`) |
|---|---|
| Home group (Nhóm trên Trang chủ) | Production |
| Icon (Biểu tượng) | 🏭 |
| Owner (Người phụ trách) | PI Team - ESI |
| Run mode (Chạy ở đâu) | Server |
| Status (Trạng thái) | Implemented |
| Last updated | 2026-12-01 |

> Nguồn: `docs/business/_sources/bao-cao-san-xuat-hang-ngay-discovery.md` (đã xác nhận) và các câu trả lời trong buổi
> phân tích ngày 2026-12-01 (`docs/plans/business-analysis-plan.md`).

## 1. Goal (Mục tiêu)
Mỗi ngày người phụ trách PI Team gom số sản xuất của 8 ngành từ mail, Zalo, ảnh chụp và hệ thống Shopfloor, tự tính %
rồi gõ lại thành mail tiếng Anh gửi Ban giám đốc. Việc này tốn thời gian và báo cáo bị gián đoạn khi người phụ trách
nghỉ. App cho từng đơn vị tự gửi số ngày trên màn hình (ngành May có thể tải file Excel), tự tính %, bắt giải trình khi
số vượt ngưỡng, ghép thành báo cáo 6 phần và soạn sẵn tiêu đề + nội dung mail tiếng Anh đúng mẫu hiện nay. Người duyệt
(người phụ trách hoặc người duyệt thay) xem lại, sửa ghi chú, bấm "Duyệt" rồi chép nội dung dán vào Outlook để gửi;
Ban giám đốc và quản lý mở app xem báo cáo đã duyệt của ngày bất kỳ. Số của mọi ngày được lưu lại, kể cả lịch sử từ
01/01/2026 đưa vào từ file cũ.

## 2. Actors (Người dùng)
| Actor | Description |
|---|---|
| Người nhập số | Người của một đơn vị (mục 3 "Đơn vị"), được người duyệt phân cho một hoặc nhiều đơn vị (UC-20). Mở Screen 1, chỉ thấy đơn vị của mình: điền / tải file số ngày, ghi chú, gửi, sửa trước khi duyệt, báo "Không sản xuất". Người nhập của Nhuộm HCM nhập thêm mục tiêu tháng. |
| Người duyệt (vai trò `APPROVER`) | Người phụ trách báo cáo (PI Team) và người duyệt thay khi vắng. Mở mọi màn hình; nhập thay được mọi đơn vị; theo dõi gửi số; trả lại; sửa ghi chú; duyệt; mở lại; chép nội dung mail; xuất Excel; cài đặt; đưa lịch sử vào. |
| Người xem | Ban giám đốc, quản lý các ngành. Chỉ mở Screen 4, chỉ thấy báo cáo đã duyệt và báo cáo lịch sử. |
| Quản trị viên | Tạo tài khoản, cấp màn hình và vai trò `APPROVER` trên trang phân quyền có sẵn (`/admin`). |

## 3. Glossary (Thuật ngữ)
| Term | Meaning |
|---|---|
| Đơn vị | Một nơi gửi số riêng. Có 11 đơn vị (bảng dưới). Ngành May có 4 đơn vị (mỗi xưởng một đơn vị). |
| Phần báo cáo | Một trong 6 phần của mail: 1 Knitting, 2 Weaving, 3 Dyeing, 4 Sewing, 5 Spinning, 6 TCDN Dyeing. |
| Ngày báo cáo | Ngày sản xuất được báo. Là ngày làm việc: không phải Chủ nhật, không phải ngày lễ đã đánh dấu (BR-01). |
| Ngày nghỉ | Chủ nhật hoặc ngày lễ đã đánh dấu. Đơn vị vẫn gửi số được (ví dụ Sợi), số được lưu nhưng không có báo cáo ngày đó (BR-02). |
| Hạn gửi | 10:00 sáng của ngày làm việc kế tiếp sau ngày báo cáo (BR-03). |
| Gửi trễ | Lần gửi đầu tiên sau hạn gửi. |
| Mục tiêu cố định | Mục tiêu / công suất / tổng số máy không đổi theo ngày, chỉ người duyệt sửa, có "áp dụng từ ngày" (4.4). |
| Mục tiêu tháng Nhuộm HCM | Tổng tháng của 4 chỉ tiêu Nhuộm HCM và số ngày làm việc, do Nhuộm HCM nhập; app chia ra mục tiêu ngày (BR-21). |
| Ngưỡng ghi chú | Mức của một chỉ số mà khi vượt qua thì đơn vị bắt buộc ghi chú giải trình (4.6, BR-30..BR-46). |
| Câu ghi chú mẫu | Câu tiếng Anh có sẵn để chọn nhanh khi ghi chú (4.8). |
| MO | Tiền CM trên một người trong ngày (USD/người), do xưởng May nhập ("MO cả ngày"). |
| MO 8h | MO quy về 8 giờ làm: MO cả ngày × 8 ÷ giờ làm (BR-25). |
| Hiệu suất (May) | Sản lượng ÷ mục tiêu sản lượng theo SMV (BR-26). |
| % đồng bộ mã hàng | % Matching style, xưởng May nhập sẵn. |
| Chuyền cũ / chuyền mới (XM1 VL) | XM1 Vĩnh Long báo 2 cột: 29 chuyền cũ và 3 chuyền mới (số chuyền sửa trong mục tiêu cố định). Mục tiêu MO 8h và số cắt là số chung của XM1 VL. |
| Máy sợi con / máy MVS | Hai loại máy của Sợi 1 và Sợi 4 (Spinning Machine / MVS Machine). |
| Tỷ lệ căng sấy | (Định hình + Căng sấy) ÷ Nhuộm của Nhuộm HCM (BR-24). |
| Báo cáo lịch sử | Báo cáo của một ngày cũ được tạo từ việc đưa lịch sử vào (UC-23), không qua bước duyệt. |
| yds | Yard, đơn vị của Nhuộm ĐN. |

Danh sách đơn vị (cố định, thứ tự hiển thị):

| Mã | Tên (VI) | Tên trong mail | Phần báo cáo |
|---|---|---|---|
| KNIT_HCM | Dệt kim HCM | Knitting HCM | 1 Knitting |
| KNIT_DN | Dệt kim ĐN | Knitting ĐN | 1 Knitting |
| WEAVING | Dệt thoi | Weaving HCM | 2 Weaving |
| DYE_HCM | Nhuộm HCM | Dyeing | 3 Dyeing |
| SEW_XM2 | May XM2 | XM2 | 4 Sewing |
| SEW_XM3 | May XM3 | XM3 | 4 Sewing |
| SEW_XM5 | May XM5 | XM5 | 4 Sewing |
| SEW_XM1VL | May XM1 Vĩnh Long | XM1 (VL) | 4 Sewing |
| SPIN_1 | Sợi 1 | Spinning Mill 1 | 5 Spinning |
| SPIN_4 | Sợi 4 | Spinning Mill 4 | 5 Spinning |
| DYE_DN | Nhuộm ĐN | TCDN Dyeing | 6 TCDN Dyeing |

## 4. Data (Dữ liệu)
Tất cả dữ liệu dưới đây được lưu lại. Xoá chỉ là đánh dấu xoá (khôi phục được).

### 4.1 Phân công người nhập (UnitAssignment)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| username | text ≤ 100 | Yes | Tên đăng nhập của người nhập số | thu.le |
| unit_code | list: 11 mã ở mục 3 | Yes | Đơn vị người đó được nhập | SPIN_4 |
Một cặp (username, unit_code) chỉ có một dòng (BR-60). Một người có thể có nhiều đơn vị; một đơn vị có thể có nhiều người.

### 4.2 Số ngày của đơn vị (UnitDailyEntry)
Mỗi (report_date, unit_code) có tối đa một bản ghi (BR-10).

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| report_date | date | Yes | Ngày sản xuất được báo; không sau hôm nay (BR-04) | 2026-11-28 |
| unit_code | list: 11 mã | Yes | Đơn vị | KNIT_HCM |
| status | list: Chưa gửi / Đã gửi / Không sản xuất / Trả lại | Yes | Trạng thái (BR-11) | Đã gửi |
| values | nhóm số theo đơn vị (bảng 4.2a) | Có khi status = Đã gửi | Các ô số của đơn vị | |
| note | text ≤ 1000 | Bắt buộc khi vượt ngưỡng (BR-30) | Ghi chú tiếng Anh của đơn vị (BR-12) | Dyeing output was low due to laboratory fixing. |
| no_production_reason | text ≤ 500 | Có khi status = Không sản xuất | Lý do không sản xuất, tiếng Anh (BR-12) | Machines stopped for maintenance. |
| return_reason | text ≤ 500 | Có khi status = Trả lại | Lý do trả lại do người duyệt ghi | Actual cutting XM3 seems wrong, please check. |
| first_submitted_at | datetime | No | Lần gửi đầu tiên | 2026-11-30 09:12 |
| last_edited_at | datetime | No | Lần lưu cuối (gửi hoặc sửa) | 2026-11-30 09:40 |
| last_edited_by | text | No | Người lưu cuối | thu.le |
| is_late | yes-no | Yes (mặc định No) | Gửi trễ (BR-03) | No |
| source | list: Màn hình / File May / Lịch sử | Yes | Số được đưa vào từ đâu | Màn hình |
| is_rest_day | yes-no | Yes | Ngày nghỉ (BR-02), tính khi lưu | No |

#### 4.2a Các ô số theo đơn vị
Mọi ô số: số ≥ 0 (BR-13). Ô % do đơn vị nhập: 0-100 (BR-14). Cột "Mục tiêu dùng" cho biết mục tiêu lấy từ đâu.

**KNIT_HCM - Dệt kim HCM** (tất cả bắt buộc)
| Field | Type | Description | Mục tiêu dùng |
|---|---|---|---|
| inside_sale_kg | integer | Inside - Sale order, thực tế (kg) | 4.4 target_inside_sale_kg |
| inside_processing_kg | integer | Inside - Processing order, thực tế (kg) | 4.4 target_inside_processing_kg |
| outside_kg | integer | Outside - Outsourcing, thực tế (kg) | 4.4 target_outside_kg |
| single_running | integer | Máy Single đang chạy; ≤ tổng máy (BR-15) | 4.4 mc_single |
| double_running | integer | Máy Double đang chạy; ≤ tổng máy | 4.4 mc_double |
| yoko_running | integer | Máy Yoko đang chạy; ≤ tổng máy | 4.4 mc_yoko |

**KNIT_DN - Dệt kim ĐN** (tất cả bắt buộc)
| Field | Type | Description | Mục tiêu dùng |
|---|---|---|---|
| output_m | integer | Sản lượng thực tế (mét) | 4.4 target_output_m |
| machines_running | integer | Máy Warp Knit + Circular Knit đang chạy; ≤ tổng máy | 4.4 mc_total |

**WEAVING - Dệt thoi** (tất cả bắt buộc)
| Field | Type | Description | Mục tiêu dùng |
|---|---|---|---|
| output_m | decimal 1 lẻ | Sản lượng thực tế (mét) | 4.4 target_output_m |
| a_grade_m | decimal 1 lẻ | Hàng loại A (mét); ≤ output_m (BR-16) | - |
| loom_running | integer | Máy dệt (Loom) đang chạy; ≤ tổng máy | 4.4 mc_loom |
| twisting_running | integer | Máy se (Twisting) đang chạy; ≤ tổng máy | 4.4 mc_twisting |
| sizing_running | integer | Máy hồ (Sizing) đang chạy; ≤ tổng máy | 4.4 mc_sizing |

**DYE_HCM - Nhuộm HCM** (tất cả bắt buộc)
| Field | Type | Description | Mục tiêu dùng |
|---|---|---|---|
| dyeing_kg | integer | Dyeing production, thực tế (kg) | mục tiêu ngày từ 4.5 (BR-21) |
| presetting_kg | integer | Pre-setting Tenter, thực tế (kg) | mục tiêu ngày từ 4.5 |
| finishing_kg | integer | Finish Tenter, thực tế (kg) | mục tiêu ngày từ 4.5 |
| inbound_sales_kg | integer | Nhập kho vải thành phẩm - Sales order (kg) | mục tiêu ngày nhập kho từ 4.5 |
| inbound_processing_kg | integer | Nhập kho vải thành phẩm - Processing order (kg) | (cộng chung với Sales order, BR-23) |
| redye_pct | decimal 1 lẻ, 0-100 | Re-dye ratio (%) | - |
| workshop_time_pct | decimal 1 lẻ, 0-100 | Dyeing workshop (by time) (%) | - |

**SEW_XM2, SEW_XM3, SEW_XM5 - May HCM** (bắt buộc trừ khi ghi khác)
| Field | Type | Description |
|---|---|---|
| mo_full_day_usd | decimal 2 lẻ | Actual MO - full day ($) |
| working_hours | decimal 2 lẻ, > 0 và ≤ 24 (BR-17) | Working hours (giờ) |
| target_mo_8h_usd | decimal 2 lẻ, > 0 | Target MO - Convert to 8h ($) |
| output_target_pcs | integer > 0 | Output target by SMV (pcs) |
| output_pcs | integer | Output quantity (pcs) |
| cutting_target_pcs | integer | Target cutting (pcs); không bắt buộc |
| cutting_actual_pcs | integer | Actual cutting (pcs) |
| matching_style_pct | decimal 1 lẻ, 0-100 | % Matching style |
| direct_sewers | integer | Direct Sewers (người) |

**SEW_XM1VL - May XM1 Vĩnh Long**: 2 nhóm chuyền (old = chuyền cũ, new = chuyền mới) + phần chung.
| Field | Type | Description |
|---|---|---|
| old_mo_full_day_usd, new_mo_full_day_usd | decimal 2 lẻ | MO cả ngày ($) của mỗi nhóm |
| old_working_hours, new_working_hours | decimal 2 lẻ, > 0 và ≤ 24 | Giờ làm của mỗi nhóm |
| target_mo_8h_usd | decimal 2 lẻ, > 0 | Mục tiêu MO 8h chung của XM1 VL (dùng cho cả 2 nhóm) |
| old_output_target_pcs, new_output_target_pcs | integer > 0 | Mục tiêu sản lượng theo SMV của mỗi nhóm |
| old_output_pcs, new_output_pcs | integer | Sản lượng của mỗi nhóm |
| cutting_target_pcs | integer | Mục tiêu cắt chung; không bắt buộc (mail mẫu ghi "-") |
| cutting_actual_pcs | integer | Số cắt chung của XM1 VL |
| old_matching_style_pct, new_matching_style_pct | decimal 1 lẻ, 0-100 | % đồng bộ mã hàng của mỗi nhóm |
| old_direct_sewers, new_direct_sewers | integer | Số công nhân may trực tiếp của mỗi nhóm |

**SPIN_1, SPIN_4 - Sợi 1, Sợi 4** (tất cả bắt buộc)
| Field | Type | Description | Mục tiêu dùng |
|---|---|---|---|
| spinning_closed | integer | Số máy sợi con đóng; ≤ tổng máy sợi con (BR-15) | 4.4 mc_spinning |
| mvs_closed | integer | Số máy MVS đóng; ≤ tổng máy MVS | 4.4 mc_mvs |
| spinning_output_kg | decimal 1 lẻ | Sản lượng máy sợi con (kg) | - |
| mvs_output_kg | decimal 1 lẻ | Sản lượng máy MVS (kg) | - |
| inbound_kg | decimal 1 lẻ | Nhập kho trong ngày (kg) | 4.4 target_inbound_kg |

**DYE_DN - Nhuộm ĐN** (tất cả bắt buộc)
| Field | Type | Description | Mục tiêu dùng |
|---|---|---|---|
| dyeing_yds | integer | Dyeing output, thực tế (yds) | 4.4 cap_dyeing_yds |
| inspection_yds | integer | Production inspection (yds) | 4.4 cap_inspection_yds |
| inbound_yds | integer | Inbound warehouse (yds) | 4.4 cap_inbound_yds |
| redye_pct | decimal 2 lẻ, 0-100 | Re-dye % | - |
| defect_pct | decimal 2 lẻ, 0-100 | Defect % | 4.4 target_defect_pct (chỉ hiện trong tiêu đề dòng) |

#### 4.2b Số do app tính (không lưu, tính lại mỗi lần xem - BR-20..BR-28)
| Đơn vị | Số tính |
|---|---|
| KNIT_HCM | tổng mục tiêu, tổng thực tế, % từng loại và % tổng; tổng máy Knitting (Single + Double) và máy chạy; % máy từng loại |
| KNIT_DN, WEAVING | % sản lượng; % máy; % loại A (Dệt thoi) |
| DYE_HCM | mục tiêu ngày 4 chỉ tiêu; % nhuộm, % định hình, % căng sấy, % nhập kho; tỷ lệ căng sấy |
| May | MO 8h, % MO, hiệu suất, % cắt (từng cột) |
| SPIN_1, SPIN_4 | máy chạy = tổng - đóng (từng loại); % đạt nhập kho |
| DYE_DN | % nhuộm, % kiểm hàng, % nhập kho |

### 4.3 Báo cáo ngày (DailyReport)
Mỗi ngày báo cáo có tối đa một bản ghi; tạo khi có người mở ngày đó ở Screen 2 / 3 hoặc khi đưa lịch sử vào.

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| report_date | date, duy nhất | Yes | Ngày báo cáo (ngày làm việc) | 2026-11-28 |
| status | list: Đang nhận số / Đã duyệt / Lịch sử | Yes | Trạng thái (BR-50) | Đã duyệt |
| section_notes | 6 đoạn text ≤ 3000, mỗi phần một đoạn | No | Ghi chú cuối cùng của từng phần do người duyệt sửa (UC-10). Trống = dùng ghi chú tự ghép (BR-55) | - The control number of Weaving is normal. |
| approved_by | text | Khi Đã duyệt | Người duyệt | thy.nguyen |
| approved_at | datetime | Khi Đã duyệt | Lúc duyệt | 2026-11-30 10:25 |
| reopen_reason | text ≤ 500 | Khi mở lại | Lý do mở lại gần nhất | Spinning 4 inbound corrected. |
| reopened_by / reopened_at | text / datetime | Khi mở lại | Người và lúc mở lại gần nhất | |

Trạng thái và chuyển trạng thái (BR-50):
- (chưa có) -> **Đang nhận số**: khi ngày được mở lần đầu ở Screen 2 / 3 hoặc khi đơn vị gửi số đầu tiên.
- **Đang nhận số** -> **Đã duyệt**: UC-11, khi đủ điều kiện BR-51.
- **Đã duyệt** -> **Đang nhận số**: UC-12 "Mở lại" (bắt buộc lý do).
- (chưa có) hoặc **Đang nhận số** -> **Lịch sử**: UC-23 đưa lịch sử vào ngày đó (BR-74).
- **Lịch sử** không đổi sang trạng thái khác; đưa lịch sử lại thì ghi đè số (BR-74).

### 4.4 Mục tiêu cố định (FixedTarget)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| unit_code | list: mã đơn vị | Yes | Đơn vị | KNIT_HCM |
| item_code | list (bảng dưới) | Yes | Chỉ tiêu | target_inside_sale_kg |
| value | decimal ≥ 0 | Yes | Giá trị | 26500 |
| effective_from | date | Yes | Áp dụng từ ngày (BR-61) | 2026-01-01 |
| updated_by / updated_at | text / datetime | Yes | Ai sửa, lúc nào | |

Danh sách chỉ tiêu và giá trị ban đầu (áp dụng từ 2026-01-01):

| Đơn vị | item_code | Ý nghĩa | Giá trị ban đầu |
|---|---|---|---|
| KNIT_HCM | target_inside_sale_kg | Mục tiêu Inside - Sale order (kg) | 26.500 |
| KNIT_HCM | target_inside_processing_kg | Mục tiêu Inside - Processing order (kg) | 2.750 |
| KNIT_HCM | target_outside_kg | Mục tiêu Outside - Outsourcing (kg) | 3.250 |
| KNIT_HCM | mc_single / mc_double / mc_yoko | Tổng máy Single / Double / Yoko | 103 / 86 / 85 |
| KNIT_DN | target_output_m | Mục tiêu sản lượng (mét) | 4.612 |
| KNIT_DN | mc_total | Tổng máy Warp Knit + Circular Knit | 23 |
| WEAVING | target_output_m | Mục tiêu sản lượng (mét) | 41.500 |
| WEAVING | mc_loom / mc_twisting / mc_sizing | Tổng máy dệt / se / hồ | 137 / 39 / 1 |
| SEW_XM1VL | old_lines / new_lines | Số chuyền cũ / mới (hiện trong tiêu đề cột) | 29 / 3 |
| SPIN_1 | mc_spinning / mc_mvs | Tổng máy sợi con / MVS | 4 / 1 |
| SPIN_1 | target_inbound_kg | Mục tiêu nhập kho (kg/ngày) | 500 |
| SPIN_4 | mc_spinning / mc_mvs | Tổng máy sợi con / MVS | 103 / 4 |
| SPIN_4 | target_inbound_kg | Mục tiêu nhập kho (kg/ngày) | 21.700 |
| DYE_DN | cap_dyeing_yds / cap_inspection_yds / cap_inbound_yds | Công suất nhuộm / kiểm hàng / nhập kho (yds) | 74.000 / 60.000 / 60.000 |
| DYE_DN | target_defect_pct | Mục tiêu % lỗi (hiện "Defect % (target 1%)") | 1 |

### 4.5 Mục tiêu tháng Nhuộm HCM (DyeingMonthlyPlan)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| month | tháng (YYYY-MM), duy nhất | Yes | Tháng kế hoạch | 2026-11 |
| dyeing_total_kg | integer > 0 | Yes | Tổng mục tiêu nhuộm trong tháng (kg) | 825000 |
| presetting_total_kg | integer > 0 | Yes | Tổng mục tiêu định hình (kg) | 293575 |
| finishing_total_kg | integer > 0 | Yes | Tổng mục tiêu căng sấy (kg) | 1315326 |
| inbound_total_kg | integer > 0 | Yes | Tổng mục tiêu nhập kho (kg) | 742500 |
| working_days | decimal 1 lẻ, > 0 và ≤ 31 | Yes | Số ngày làm việc của tháng (có thể lẻ, ví dụ 21,5) (BR-22) | 22 |
| updated_by / updated_at | text / datetime | Yes | Ai nhập, lúc nào | |

### 4.6 Ngưỡng ghi chú (NoteThreshold)
Danh sách chỉ số cố định (BR-30..BR-46); người duyệt chỉ sửa giá trị và bật / tắt.

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| rule_code | list: BR-30..BR-46 | Yes, duy nhất | Chỉ số | BR-31 |
| value | decimal ≥ 0 | Yes | Giá trị ngưỡng (đơn vị theo bảng BR) | 70 |
| active | yes-no | Yes | Đang áp dụng | Yes |
| updated_by / updated_at | text / datetime | Yes | Ai sửa, lúc nào | |

### 4.7 Cài đặt mail (MailSettings) - một bản ghi
| Field | Type | Required | Description | Mặc định |
|---|---|---|---|---|
| greeting | text nhiều dòng ≤ 500 | Yes | Lời chào đầu mail | "Dear Mr. Song,\n         Mr. Brian,\n(for report)" |
| intro_template | text ≤ 300 | Yes | Câu mở đầu; `{date}` được thay bằng ngày (BR-57) | "I would like to send you the daily report of production on {date}." |
| closing | text ≤ 200 | Yes | Lời cuối | "Thank You & Best Regards!" |
| signature | text nhiều dòng ≤ 500 | Yes | Chữ ký (luôn dùng, ai duyệt cũng vậy) | "NGUYEN HOANG ANH THY (Ms.)\nProductivity Innovation (PI) Team - ESI\nMobile: 0938 452 732" |

### 4.8 Câu ghi chú mẫu (NoteTemplate)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| text | text ≤ 300, tiếng Anh (BR-12) | Yes | Câu mẫu | Output was low due to shortage of raw material. |
| unit_code | list: 11 mã hoặc "Tất cả" | Yes | Hiện cho đơn vị nào | Tất cả |
| active | yes-no | Yes | Còn dùng | Yes |

Câu ban đầu (đơn vị "Tất cả"): "Output was low due to machine breakdown.", "Output was low due to shortage of raw
material.", "Output was low due to order change.", "Output was low due to power cut.", "Output was low due to lack of
workers.". Người duyệt thêm / sửa / ngừng dùng trong Screen 5 (UC-17).

### 4.9 Ngày lễ (Holiday)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| holiday_date | date, duy nhất | Yes | Ngày lễ (không phải Chủ nhật) | 2026-11-24 |
| name | text ≤ 100 | Yes | Tên ngày lễ | Company holiday |

### 4.10 Nhật ký thao tác (ActionLog)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| at | datetime | Yes | Lúc thao tác | 2026-11-30 09:12 |
| username | text | Yes | Người thao tác | thu.le |
| action | list: Gửi số / Sửa số / Không sản xuất / Trả lại / Sửa ghi chú báo cáo / Duyệt / Mở lại / Đưa lịch sử | Yes | Việc đã làm | Gửi số |
| report_date | date | Yes | Ngày báo cáo liên quan | 2026-11-28 |
| unit_code | list: mã đơn vị hoặc trống | No | Đơn vị liên quan | SPIN_4 |
| detail | text ≤ 500 | No | Lý do / số dòng | Trả lại: Actual cutting seems wrong |

## 5. Input / output files (File nhập / xuất)
Giới hạn chung mọi file tải lên: .xlsx hoặc .xls, tối đa 10 MB (BR-70). Tên cột so khớp không phân biệt hoa thường và
có dấu / không dấu.

### 5.1 File mẫu số May (out) và file số May (in)
- Tên file tải về: `mau-so-may-<MÃ ĐƠN VỊ>.xlsx`, sheet `May`. File chỉ có dòng của đơn vị đã chọn.
- Cột theo thứ tự: `Xưởng`, `Nhóm chuyền`, `MO cả ngày ($)`, `Giờ làm`, `Mục tiêu MO 8h ($)`, `Mục tiêu sản lượng (pcs)`,
  `Sản lượng (pcs)`, `Mục tiêu cắt (pcs)`, `Số cắt (pcs)`, `% đồng bộ mã hàng`, `Số công nhân may`.
- Dòng có sẵn: XM2 / XM3 / XM5: một dòng, `Nhóm chuyền` = `Tất cả`. XM1 VL: 2 dòng `Chuyền cũ`, `Chuyền mới`; cột
  `Mục tiêu MO 8h ($)`, `Mục tiêu cắt (pcs)`, `Số cắt (pcs)` lấy ở dòng `Chuyền cũ` (dòng `Chuyền mới` để trống).
- Ví dụ dòng: `XM2 | Tất cả | 46.29 | 8.79 | 46.09 | 11231 | 10670 | 17000 | 11291 | 83 | 317`.
- `% đồng bộ mã hàng` nhập số phần trăm (83 = 83%); nếu ô là dạng phần trăm của Excel (0,83) thì hiểu là 83%.
- Khi đọc (UC-05): file phải có đủ 11 cột (BR-71); `Xưởng` phải đúng đơn vị đang nhập (BR-72); giá trị được điền vào
  phiếu nhập trên màn hình để người nhập xem lại và bấm "Gửi số" (file không tự gửi).

### 5.2 File mẫu lịch sử (out) và file lịch sử (in)
- Tên file: `mau-lich-su-bao-cao-san-xuat.xlsx`. 11 sheet, mỗi đơn vị một sheet, tên sheet: `Det kim HCM`, `Det kim DN`,
  `Det thoi`, `Nhuom HCM`, `May XM2`, `May XM3`, `May XM5`, `May XM1 VL`, `Soi 1`, `Soi 4`, `Nhuom DN`.
- Mỗi dòng là một ngày. Cột đầu `Ngày` (dd/mm/yyyy hoặc ô ngày của Excel), cột cuối `Ghi chú` (tiếng Anh, không bắt
  buộc). Ở giữa là các ô số của đơn vị theo đúng thứ tự mục 4.2a, tiêu đề tiếng Việt như cột "Description" (ví dụ sheet
  `Det kim HCM`: `Ngày`, `Inside - Sale order (kg)`, `Inside - Processing order (kg)`, `Outside - Outsourcing (kg)`,
  `Máy Single chạy`, `Máy Double chạy`, `Máy Yoko chạy`, `Ghi chú`). Sheet `May XM1 VL` có cột `... chuyền cũ` và
  `... chuyền mới` cho các ô của mỗi nhóm.
- Sheet để trống (chỉ có tiêu đề) thì bỏ qua. Tối đa 400 dòng mỗi sheet (BR-70).
- Ví dụ dòng sheet `Soi 4`: `28/11/2026 | 0 | 1 | 20202.6 | 2894.6 | 36752.6 | The control number of Spinning is normal.`

### 5.3 File cũ Dệt kim HCM (in)
- Mẫu `KNITTING - MONTHLY REPORT PRODUCTION- <THÁNG> <NĂM>.xls`: mỗi tháng một sheet tên tiếng Anh (`JANUARY` ..
  `DECEMBER`); dòng đầu có cột `Item` và các cột ngày dạng `Nov.01`, `Nov.02`...
- Người dùng chọn năm trên màn hình (mặc định năm hiện tại) vì file không ghi năm.
- Ghép dòng (theo chữ ở các cột đầu của dòng):
  - `INSIDE` > `Actual` > `Sale` -> inside_sale_kg
  - `INSIDE` > `Actual` > `Processing` -> inside_processing_kg
  - `OUTSIDE` > `Actual` > `Sale` + `OUTSIDE` > `Actual` > `Processing` -> outside_kg
  - `M/C active` > `Single (Set)` / `Double (Set)` / `Yoko (Set)` -> single_running / double_running / yoko_running
  - Dòng Yoko (kg), Inbound, Outbound: không lấy.
- Cột ngày mà cả 3 ô sản lượng đều trống: bỏ qua ngày đó. Không có ghi chú.

### 5.4 File cũ Nhuộm HCM (in)
- Mẫu `DYEING - DAILY PRODUCTION REPORT <NĂM> - T<MM>.xlsx`, sheet `Daily report`: dòng đầu có ngày ở các cột (mỗi
  ngày 2 cột: số và %); các dòng nhận theo chữ cột đầu:
  - `Dyeing production` > `Actual` -> dyeing_kg
  - `Pre-setting tenter` > `Actual` -> presetting_kg
  - `Finishing tenter` > `Actual` -> finishing_kg
  - `Inbound warehouse` > `Actual` > `TC` -> inbound_sales_kg; `GC` -> inbound_processing_kg
  - `Redye` > `Act %` -> redye_pct (số trong file là tỉ lệ 0,0833 -> 8,3%)
  - `Act operating (by time)` -> workshop_time_pct (0,9167 -> 91,7%)
- Ngày mà ô `Dyeing production` > `Actual` trống: bỏ qua. Không lấy mục tiêu từ file (mục tiêu tháng nhập ở Screen 1,
  UC-06). Không có ghi chú.

### 5.5 File cũ Sợi (in)
- Mẫu `SP DAYLY REPORT ... TỔNG HỢP.xls`, sheet `bao cao sl ngay`: mỗi dòng một ngày (cột A là ngày). Khối `SỢI 1` và
  khối `SỢI 4`, mỗi khối có: `MÁY SỢI CON` (`Tổng máy`, `Tổng số máy đóng`, `Tổng số máy được huy động`),
  `SẢN LƯỢNG MÁY SỢI CON`, `MÁY VORTEX` / `MÁY MVS` (3 cột máy), `SẢN LƯỢNG MÁY MVS`, `SẢN LƯỢNG NHẬP KHO`
  (`Mục tiêu (kg)`, `SLNK (kg)`, `% đạt`).
- Ghép: `Tổng số máy đóng` (máy sợi con) -> spinning_closed; `Tổng số máy đóng` (MVS) -> mvs_closed;
  `SẢN LƯỢNG MÁY SỢI CON` -> spinning_output_kg; `SẢN LƯỢNG MÁY MVS` -> mvs_output_kg; `SLNK (kg)` -> inbound_kg.
  Mỗi dòng cho 2 bản ghi (SPIN_1 và SPIN_4).
- Bỏ qua: dòng tổng (`Tổng ...`), dòng mà ô máy có chữ `NGHỈ LỄ`, `ĐÓNG MÁY`, `OF`, dòng mà cả 2 ô sản lượng của khối
  đều trống hoặc bằng 0. Cột `GHI CHÚ LÝ DO ĐÓNG MÁY` (tiếng Việt) không lấy làm ghi chú.

### 5.6 Báo cáo ngày (out)
- Tên file: `bao-cao-san-xuat-YYYY-MM-DD.xlsx`, sheet `Report`.
- Nội dung theo đúng thứ tự mail (BR-56): tiêu đề mail ở dòng 1, rồi 6 phần; mỗi phần có dòng tiêu đề
  (`1/ Knitting (Saturday – 28th November)`), các bảng số giống mục 8 Screen 3 và dòng `*Note:` với ghi chú của phần.
  Số định dạng như BR-58.

### 5.7 Nội dung mail (out, chép bằng nút)
- Tiêu đề: BR-57. Thân mail: lời chào, câu mở đầu, 6 phần (bảng + ghi chú), lời cuối, chữ ký (BR-56).
- Hiện trên Screen 3 và Screen 4 (chỉ người duyệt có nút chép ở Screen 3; Screen 4 xem được nội dung).

## 6. Use cases (Nghiệp vụ)

### UC-01: Mở phiếu nhập số của đơn vị
- **Actor:** Người nhập số, người duyệt.
- **Trigger:** mở Screen 1, chọn đơn vị và ngày.
- **Input:** unit_code (người nhập: chỉ đơn vị được phân, BR-62; người duyệt: mọi đơn vị), report_date (mặc định BR-05).
- **Main flow:**
  1. Lấy bản ghi 4.2 của (ngày, đơn vị); chưa có thì phiếu trống, trạng thái "Chưa gửi".
  2. Lấy mục tiêu dùng cho ngày đó (4.4 theo BR-61; Nhuộm HCM theo BR-21).
  3. Lấy trạng thái báo cáo ngày (4.3), hạn gửi (BR-03), có phải ngày nghỉ (BR-02), lý do trả lại nếu có.
  4. Lấy câu ghi chú mẫu của đơn vị (4.8, đang dùng).
- **Output:** phiếu gồm các ô số đang có, mục tiêu, các số tính (4.2b), trạng thái, hạn gửi, ghi chú, câu mẫu; dòng
  báo "Ngày nghỉ - số được lưu nhưng không đưa vào báo cáo." nếu là ngày nghỉ; dòng báo lý do trả lại nếu bị trả lại;
  dòng báo "Báo cáo ngày này đã duyệt, không sửa được." nếu báo cáo Đã duyệt hoặc Lịch sử (các ô chỉ xem).
- **Errors:** người nhập chưa được phân đơn vị -> "Bạn chưa được phân đơn vị nào. Liên hệ người phụ trách báo cáo."
- **Rules applied:** BR-01, BR-02, BR-03, BR-04, BR-05, BR-21, BR-61, BR-62.

### UC-02: Gửi số (gửi lần đầu hoặc sửa)
- **Actor:** Người nhập số, người duyệt (nhập thay).
- **Trigger:** bấm "Gửi số" ở Screen 1.
- **Input:** đơn vị, ngày, các ô số 4.2a, câu mẫu đã chọn (0..n), ghi chú thêm.
- **Main flow:**
  1. Kiểm tra ngày (BR-04), quyền đơn vị (BR-62), báo cáo chưa duyệt (BR-52).
  2. Kiểm tra từng ô (BR-13..BR-17); Nhuộm HCM: phải có mục tiêu tháng (BR-22).
  3. Ghép ghi chú = các câu mẫu đã chọn (mỗi câu một dòng) + ghi chú thêm; kiểm tra tiếng Anh (BR-12).
  4. Tính các số 4.2b, so với ngưỡng đang bật (BR-30..BR-46); có chỉ số vượt ngưỡng mà ghi chú trống -> dừng (BR-30).
  5. Lưu: status = Đã gửi; lần đầu ghi first_submitted_at và is_late (BR-03); luôn ghi last_edited_at / by; source =
     Màn hình (hoặc File May nếu số được điền từ UC-05 và chưa sửa tay - không ảnh hưởng gì khác ngoài cột nguồn).
  6. Ghi nhật ký "Gửi số" (lần đầu) hoặc "Sửa số".
- **Output:** "Đã gửi số của <tên đơn vị> ngày dd/mm/yyyy." (thêm " (gửi trễ)" nếu is_late); phiếu hiện trạng thái mới.
- **Errors / alternative flows:** mỗi lỗi hiện cạnh ô liên quan với câu của BR tương ứng; không lưu gì khi còn lỗi.
  Ngày nghỉ: vẫn lưu, thông báo thêm "Ngày nghỉ - số được lưu nhưng không đưa vào báo cáo."
- **Rules applied:** BR-02, BR-03, BR-04, BR-10..BR-17, BR-20..BR-28, BR-22, BR-30..BR-46, BR-52, BR-62.

### UC-03: Báo không sản xuất
- **Actor:** Người nhập số, người duyệt.
- **Trigger:** bấm "Không sản xuất hôm nay" ở Screen 1.
- **Input:** đơn vị, ngày, lý do (tiếng Anh, bắt buộc).
- **Main flow:** kiểm tra BR-04, BR-12, BR-52, BR-62, lý do không trống (BR-18) -> lưu status = Không sản xuất, xoá các ô
  số đã nhập của ngày đó, ghi thời gian như UC-02 bước 5 -> nhật ký "Không sản xuất".
- **Output:** "Đã báo <tên đơn vị> không sản xuất ngày dd/mm/yyyy."
- **Rules applied:** BR-03, BR-04, BR-11, BR-12, BR-18, BR-52, BR-62.

### UC-04: Tải file mẫu số May
- **Actor:** Người nhập số của đơn vị May, người duyệt.
- **Trigger:** bấm "Tải file mẫu" ở Screen 1 khi đơn vị đang chọn là May.
- **Output:** file 5.1 của đơn vị đó (có sẵn cột Xưởng / Nhóm chuyền, các ô số trống).

### UC-05: Đọc file số May vào phiếu
- **Actor:** Người nhập số của đơn vị May, người duyệt.
- **Trigger:** chọn file ở ô tải file của Screen 1 (đơn vị May).
- **Main flow:** kiểm tra file (BR-70, BR-71, BR-72) -> đọc giá trị -> điền vào các ô của phiếu (chưa lưu) -> báo
  "Đã điền số từ file. Kiểm tra lại rồi bấm "Gửi số"."
- **Errors:** câu của BR-70 / BR-71 / BR-72; ô không phải số -> "Ô <tên cột> dòng <n> không phải số." (phiếu giữ nguyên).
- **Rules applied:** BR-70, BR-71, BR-72.

### UC-06: Nhập mục tiêu tháng Nhuộm HCM
- **Actor:** Người nhập số của Nhuộm HCM, người duyệt.
- **Trigger:** bấm "Lưu mục tiêu tháng" trong khối mục tiêu tháng ở Screen 1 (chỉ hiện khi đơn vị là Nhuộm HCM).
- **Input:** tháng (mặc định tháng của ngày đang chọn), 4 tổng tháng, số ngày làm việc.
- **Main flow:** kiểm tra BR-22 -> lưu (ghi đè nếu tháng đã có) -> hiện mục tiêu ngày tính theo BR-21.
- **Output:** "Đã lưu mục tiêu tháng MM/YYYY: nhuộm <x> kg/ngày, định hình <y>, căng sấy <z>, nhập kho <w>."
- **Errors:** câu của BR-22.
- **Rules applied:** BR-21, BR-22.

### UC-07: Xem tình trạng gửi số
- **Actor:** Người duyệt.
- **Trigger:** mở Screen 2, chọn ngày (mặc định BR-05).
- **Output:** 11 dòng (một dòng mỗi đơn vị): đơn vị, tình trạng hiển thị (BR-19), giờ gửi đầu, giờ sửa cuối, người gửi,
  có vượt ngưỡng (Có / Không), lý do trả lại; ô tổng: số đơn vị đã gửi / không sản xuất / chưa gửi / trễ; trạng thái
  báo cáo ngày; hạn gửi. Ngày nghỉ: hiện "Ngày nghỉ" và danh sách đơn vị đã gửi số (nếu có).
- **Rules applied:** BR-01, BR-02, BR-03, BR-05, BR-19.

### UC-08: Xem báo cáo ngày
- **Actor:** Người duyệt (Screen 3), người xem (Screen 4).
- **Trigger:** chọn ngày ở Screen 3 hoặc Screen 4.
- **Main flow:** lấy số 11 đơn vị, mục tiêu theo ngày, tính 4.2b, ghép 6 phần + ghi chú (BR-55), tiêu đề (BR-57).
  Người xem: chỉ ngày có báo cáo Đã duyệt hoặc Lịch sử (BR-53).
- **Output:** báo cáo 6 phần theo BR-56 với định dạng BR-58; đơn vị chưa có số hiện "Not submitted" (chỉ ở Screen 3) hoặc
  "No data" (báo cáo Lịch sử); đơn vị Không sản xuất hiện "No production" + lý do trong ghi chú.
- **Errors:** người xem chọn ngày chưa duyệt -> "Báo cáo ngày dd/mm/yyyy chưa được duyệt." Ngày nghỉ -> "Ngày dd/mm/yyyy là
  ngày nghỉ, không có báo cáo."
- **Rules applied:** BR-01, BR-20..BR-28, BR-53, BR-55..BR-58.

### UC-09: Trả lại số cho đơn vị
- **Actor:** Người duyệt.
- **Trigger:** chọn một đơn vị Đã gửi / Không sản xuất ở Screen 2, bấm "Trả lại".
- **Input:** lý do (bắt buộc, ≤ 500 ký tự, tiếng Việt hoặc tiếng Anh).
- **Main flow:** kiểm tra báo cáo đang Đang nhận số (BR-52), lý do không trống (BR-18) -> status = Trả lại, lưu lý do
  (số đã gửi giữ nguyên để đơn vị sửa) -> nhật ký "Trả lại".
- **Output:** "Đã trả lại số của <tên đơn vị>." Đơn vị thấy lý do ở Screen 1; Screen 2 hiện "Trả lại".
- **Rules applied:** BR-11, BR-18, BR-52.

### UC-10: Sửa ghi chú báo cáo
- **Actor:** Người duyệt.
- **Trigger:** sửa ô ghi chú của một phần ở Screen 3, bấm "Lưu ghi chú"; hoặc bấm "Lấy lại ghi chú của ngành".
- **Input:** phần báo cáo (1-6), nội dung (≤ 3000 ký tự, tiếng Anh).
- **Main flow:** kiểm tra BR-12, BR-52 -> lưu section_notes của phần đó -> nhật ký "Sửa ghi chú báo cáo". "Lấy lại ghi
  chú của ngành" xoá ghi chú đã sửa của phần đó để dùng lại ghi chú tự ghép (BR-55).
- **Output:** "Đã lưu ghi chú phần <tên phần>." / "Đã lấy lại ghi chú của ngành cho phần <tên phần>."
- **Rules applied:** BR-12, BR-52, BR-55.

### UC-11: Duyệt báo cáo
- **Actor:** Người duyệt.
- **Trigger:** bấm "Duyệt báo cáo" ở Screen 3.
- **Main flow:** kiểm tra BR-51 -> status = Đã duyệt, ghi approved_by / approved_at -> nhật ký "Duyệt".
- **Output:** "Đã duyệt báo cáo ngày dd/mm/yyyy. Bấm "Chép nội dung mail" để gửi." Các đơn vị không sửa được nữa;
  báo cáo hiện ở Screen 4.
- **Errors:** câu của BR-51 kèm danh sách đơn vị còn thiếu / bị trả lại.
- **Rules applied:** BR-51.

### UC-12: Mở lại báo cáo
- **Actor:** Người duyệt.
- **Trigger:** bấm "Mở lại" ở Screen 3 khi báo cáo Đã duyệt.
- **Input:** lý do (bắt buộc, ≤ 500 ký tự).
- **Main flow:** kiểm tra BR-18 -> status = Đang nhận số, lưu reopen_reason / reopened_by / reopened_at (giữ
  approved_by / approved_at của lần duyệt trước để xem lại) -> nhật ký "Mở lại".
- **Output:** "Đã mở lại báo cáo ngày dd/mm/yyyy. Các đơn vị sửa được số." Báo cáo tạm ẩn khỏi Screen 4 cho đến khi duyệt lại.
- **Rules applied:** BR-18, BR-50, BR-53.

### UC-13: Lấy nội dung mail
- **Actor:** Người duyệt.
- **Trigger:** mở Screen 3 khi báo cáo Đã duyệt; bấm "Chép nội dung mail" hoặc "Chép tiêu đề".
- **Output:** tiêu đề (BR-57) và thân mail (BR-56) được chép để dán vào Outlook. Trước khi duyệt, nút chép bị khoá và
  hiện "Duyệt báo cáo trước khi chép nội dung mail." (BR-54).
- **Rules applied:** BR-54, BR-56, BR-57, BR-58.

### UC-14: Xuất Excel báo cáo ngày
- **Actor:** Người duyệt (Screen 3, mọi trạng thái), người xem (Screen 4, báo cáo Đã duyệt / Lịch sử).
- **Trigger:** bấm "Tải Excel".
- **Output:** file 5.6.
- **Rules applied:** BR-53, BR-56, BR-58.

### UC-15: Sửa mục tiêu cố định
- **Actor:** Người duyệt.
- **Trigger:** Screen 5, mục "Mục tiêu cố định": nhập giá trị mới + "Áp dụng từ ngày", bấm "Lưu mục tiêu".
- **Main flow:** kiểm tra giá trị ≥ 0 (BR-13), ngày áp dụng hợp lệ (BR-61) -> lưu thêm một dòng giá trị mới (dòng cũ
  giữ lại để báo cáo cũ không đổi).
- **Output:** "Đã lưu: <chỉ tiêu> = <giá trị> áp dụng từ dd/mm/yyyy." Bảng hiện giá trị đang dùng hôm nay và lịch sử thay đổi.
- **Rules applied:** BR-13, BR-61.

### UC-16: Sửa ngưỡng ghi chú
- **Actor:** Người duyệt.
- **Trigger:** Screen 5, mục "Ngưỡng ghi chú": sửa giá trị / bật tắt, bấm "Lưu ngưỡng".
- **Main flow:** giá trị ≥ 0; ngưỡng % ≤ 1000 (BR-63) -> lưu. Áp dụng cho các lần gửi số sau; số đã gửi không bị kiểm tra lại.
- **Output:** "Đã lưu ngưỡng ghi chú."
- **Rules applied:** BR-30..BR-46, BR-63.

### UC-17: Quản lý câu ghi chú mẫu
- **Actor:** Người duyệt.
- **Trigger:** Screen 5, mục "Câu ghi chú mẫu": thêm / sửa / bỏ dùng, bấm "Lưu câu mẫu".
- **Main flow:** kiểm tra câu không trống, ≤ 300 ký tự, tiếng Anh (BR-12), không trùng câu đang dùng cùng đơn vị (BR-64) -> lưu.
- **Output:** "Đã lưu câu ghi chú mẫu."
- **Rules applied:** BR-12, BR-64.

### UC-18: Quản lý ngày lễ
- **Actor:** Người duyệt.
- **Trigger:** Screen 5, mục "Ngày lễ": thêm ngày + tên, hoặc xoá một ngày lễ.
- **Main flow:** kiểm tra BR-65 -> lưu / xoá (xoá = đánh dấu xoá).
- **Output:** "Đã thêm ngày lễ dd/mm/yyyy." / "Đã xoá ngày lễ dd/mm/yyyy."
- **Rules applied:** BR-01, BR-65.

### UC-19: Sửa cài đặt mail
- **Actor:** Người duyệt.
- **Trigger:** Screen 5, mục "Nội dung mail": sửa lời chào, câu mở đầu, lời cuối, chữ ký, bấm "Lưu nội dung mail".
- **Main flow:** các ô không trống, đúng độ dài 4.7; câu mở đầu phải có `{date}` (BR-66) -> lưu.
- **Output:** "Đã lưu nội dung mail." Báo cáo đã duyệt trước đó cũng dùng nội dung mới khi chép lại.
- **Rules applied:** BR-66.

### UC-20: Phân người nhập cho đơn vị
- **Actor:** Người duyệt.
- **Trigger:** Screen 5, mục "Người nhập số": thêm (tên đăng nhập + đơn vị) hoặc xoá một dòng.
- **Main flow:** tên đăng nhập không trống; cặp không trùng (BR-60) -> lưu / xoá (đánh dấu xoá).
- **Output:** "Đã phân <tên đăng nhập> nhập số cho <tên đơn vị>." / "Đã bỏ phân công."
- **Rules applied:** BR-60.

### UC-21: Tải file mẫu lịch sử
- **Actor:** Người duyệt.
- **Trigger:** Screen 6, bấm "Tải file mẫu lịch sử".
- **Output:** file 5.2 (11 sheet, chỉ có tiêu đề).

### UC-22: Kiểm tra file lịch sử (chưa lưu)
- **Actor:** Người duyệt.
- **Trigger:** Screen 6: chọn loại file (File mẫu lịch sử / File cũ Dệt kim HCM / File cũ Nhuộm HCM / File cũ Sợi),
  chọn năm (chỉ với File cũ Dệt kim HCM), chọn file.
- **Main flow:** kiểm tra file (BR-70, BR-73) -> đọc theo 5.2 / 5.3 / 5.4 / 5.5 -> kiểm tra từng dòng (BR-13..BR-17,
  BR-12 cho ghi chú, BR-74, BR-75) -> phân loại: Thêm mới / Ghi đè / Bỏ qua (lỗi + lý do).
- **Output:** bảng kết quả: đơn vị, ngày, kết quả, lý do; ô tổng: tổng dòng, thêm mới, ghi đè, lỗi; khoảng ngày trong file.
- **Errors:** câu của BR-70 / BR-73.
- **Rules applied:** BR-12..BR-17, BR-70, BR-73, BR-74, BR-75.

### UC-23: Lưu lịch sử
- **Actor:** Người duyệt.
- **Trigger:** bấm "Lưu N dòng hợp lệ" ở Screen 6 (cùng file vừa kiểm tra).
- **Main flow:** chạy lại UC-22 -> lưu các dòng hợp lệ: status = Đã gửi, source = Lịch sử, is_late = No, thời gian gửi =
  lúc lưu, ghi chú theo file -> với mỗi ngày làm việc có dòng được lưu: báo cáo ngày chuyển sang Lịch sử (BR-74) ->
  nhật ký "Đưa lịch sử" (số dòng).
- **Output:** "Đã lưu <a> dòng mới, ghi đè <b> dòng, bỏ qua <c> dòng lỗi."
- **Rules applied:** BR-74, BR-75 và các quy tắc của UC-22.

### UC-24: Xem nhật ký thao tác
- **Actor:** Người duyệt.
- **Trigger:** mở khối "Nhật ký" ở Screen 3 (ngày đang xem).
- **Output:** bảng 4.10 của ngày báo cáo đó, mới nhất trước: thời gian, người, việc, đơn vị, chi tiết.

### UC-25: Xem trước số tính và ngưỡng (thêm khi chốt giao diện)
- **Actor:** Người nhập số, người duyệt.
- **Trigger:** sửa một ô trong bảng số của Screen 1 (chưa bấm "Gửi số").
- **Input:** đơn vị, ngày, các ô số đang điền.
- **Output:** cột Mục tiêu và % của bảng được tính lại, danh sách chỉ số vượt ngưỡng (câu BR-30). Không lưu gì.
- **Rules applied:** BR-20..BR-28, BR-30..BR-46, BR-61.

### UC-26: Xem cài đặt (thêm khi chốt giao diện)
- **Actor:** Người duyệt.
- **Trigger:** mở Screen 5.
- **Output:** mục tiêu cố định đang dùng + lịch sử, ngưỡng, câu mẫu, ngày lễ, nội dung mail để sửa trong bảng.

### UC-27: Danh sách ngày báo cáo (thêm khi chốt giao diện)
- **Actor:** Người xem, người duyệt.
- **Trigger:** mở Screen 4.
- **Output:** 30 ngày báo cáo gần nhất mà người đó xem được (BR-53): ngày, trạng thái, người duyệt; ngày mặc định (BR-05).
- **Rules applied:** BR-05, BR-53.

## 7. Business rules (Quy tắc nghiệp vụ)
Giờ trong app là giờ Việt Nam (UTC+7).

| ID | Rule | Error message shown to user (VI) |
|---|---|---|
| BR-01 | Ngày làm việc = không phải Chủ nhật và không có trong danh sách ngày lễ (4.9, chưa xoá). | - |
| BR-02 | Ngày nghỉ (không phải ngày làm việc): đơn vị vẫn gửi số được (UC-02, UC-03), bản ghi có is_rest_day = Yes; không có báo cáo ngày, không tính trễ, không hiện trong Screen 3 / 4. | - |
| BR-03 | Hạn gửi của ngày báo cáo D = 10:00 của ngày làm việc đầu tiên sau D (ví dụ D = thứ Bảy 28/11 -> 10:00 thứ Hai 30/11; bỏ qua Chủ nhật và ngày lễ). is_late = Yes khi first_submitted_at sau hạn gửi; tính một lần ở lần gửi đầu (sửa, gửi lại sau khi bị trả lại không đổi is_late). Gửi trễ vẫn được nhận. Ngày nghỉ: is_late luôn No. | - |
| BR-04 | report_date không được sau hôm nay. | Không gửi số cho ngày trong tương lai. |
| BR-05 | Ngày mặc định ở Screen 1, 2, 3 = ngày làm việc gần nhất trước hôm nay (hôm nay thứ Hai -> thứ Bảy trước đó). Screen 4 mặc định = ngày gần nhất có báo cáo Đã duyệt. | - |
| BR-10 | Mỗi (ngày, đơn vị) có tối đa một bản ghi số; gửi lại là ghi đè bản ghi đó. | - |
| BR-11 | Trạng thái số đơn vị: Chưa gửi -> Đã gửi (UC-02) hoặc Không sản xuất (UC-03); Đã gửi <-> Không sản xuất (gửi lại bằng nút kia); Đã gửi / Không sản xuất -> Trả lại (UC-09); Trả lại -> Đã gửi / Không sản xuất. Mọi chuyển chỉ khi báo cáo ngày chưa Đã duyệt / Lịch sử (BR-52). | - |
| BR-12 | Ghi chú, lý do không sản xuất, câu mẫu, ghi chú báo cáo, ghi chú trong file lịch sử phải là tiếng Anh: không chứa chữ có dấu tiếng Việt (ă â đ ê ô ơ ư và các chữ có dấu thanh, hoa hoặc thường). Lý do trả lại / mở lại không bị kiểm tra. | Ghi chú phải viết bằng tiếng Anh, không dùng chữ có dấu tiếng Việt. |
| BR-13 | Mọi ô số không âm; ô số nguyên không có phần lẻ. | Ô "<tên ô>" phải là số lớn hơn hoặc bằng 0. |
| BR-14 | Ô % do đơn vị nhập trong khoảng 0-100. | Ô "<tên ô>" phải trong khoảng 0 đến 100. |
| BR-15 | Số máy chạy (Dệt kim, Dệt thoi) và số máy đóng (Sợi) không lớn hơn tổng máy của chỉ tiêu tương ứng (4.4, theo ngày). | Ô "<tên ô>" (<giá trị>) lớn hơn tổng máy (<tổng>). |
| BR-16 | Dệt thoi: hàng loại A không lớn hơn sản lượng. | Hàng loại A không được lớn hơn sản lượng. |
| BR-17 | May: giờ làm > 0 và ≤ 24; mục tiêu MO 8h > 0; mục tiêu sản lượng > 0. | Ô "<tên ô>" phải lớn hơn 0 (giờ làm tối đa 24). |
| BR-18 | Lý do (không sản xuất, trả lại, mở lại) bắt buộc, 1-500 ký tự. | Vui lòng nhập lý do. |
| BR-19 | Tình trạng hiển thị ở Screen 2: "Đã gửi" (đúng hạn), "Gửi trễ" (Đã gửi + is_late), "Không sản xuất", "Trả lại", "Chưa gửi" (chưa có bản ghi, trước hạn), "Quá hạn" (chưa có bản ghi, sau hạn). | - |
| BR-20 | % = thực tế ÷ mục tiêu × 100. Mục tiêu bằng 0 hoặc không có -> % hiện "-". Áp dụng cho: Dệt kim HCM (từng loại và tổng), Dệt kim ĐN, Dệt thoi (% đạt), Nhuộm HCM (nhuộm, định hình, căng sấy), Nhuộm ĐN (nhuộm, kiểm hàng, nhập kho), % máy = máy chạy ÷ tổng máy (Dệt kim, Dệt thoi). Dệt kim HCM: tổng mục tiêu = 3 mục tiêu cộng lại; tổng thực tế = 3 ô thực tế cộng lại; máy "Total Knitting" = Single + Double (không gồm Yoko). | - |
| BR-21 | Nhuộm HCM: mục tiêu ngày của mỗi chỉ tiêu = tổng tháng ÷ số ngày làm việc của tháng chứa ngày báo cáo, làm tròn đến kg (0,5 làm tròn lên). Ví dụ 825.000 ÷ 22 = 37.500. | - |
| BR-22 | Nhuộm HCM chỉ gửi số khi tháng của ngày báo cáo đã có mục tiêu tháng; mục tiêu tháng: 4 tổng > 0, số ngày làm việc > 0 và ≤ 31, tối đa 1 chữ số lẻ. | Chưa có mục tiêu tháng MM/YYYY của Nhuộm HCM. Vui lòng nhập mục tiêu tháng trước khi gửi số. / Số ngày làm việc phải lớn hơn 0 và không quá 31. |
| BR-23 | Nhuộm HCM: % nhập kho = (Sales order + Processing order) ÷ mục tiêu ngày nhập kho × 100 (ví dụ (21.535 + 6.750) ÷ 34.863 = 81%). | - |
| BR-24 | Nhuộm HCM: tỷ lệ căng sấy = (định hình + căng sấy) ÷ nhuộm × 100 (ví dụ (7.318 + 49.087) ÷ 27.759 = 203%); nhuộm = 0 -> "-". Chỉ dùng để xét ngưỡng (BR-38), không hiện trong mail. | - |
| BR-25 | May: MO 8h = MO cả ngày × 8 ÷ giờ làm, làm tròn 2 chữ số lẻ (ví dụ 46,29 × 8 ÷ 8,79 = 42,13). % MO = MO 8h ÷ mục tiêu MO 8h × 100. XM1 VL: mỗi nhóm chuyền tính với MO và giờ của nhóm, cùng mục tiêu MO 8h chung. | - |
| BR-26 | May: hiệu suất = sản lượng ÷ mục tiêu sản lượng × 100 (từng cột). | - |
| BR-27 | May: % cắt = số cắt ÷ mục tiêu cắt × 100; mục tiêu cắt trống hoặc 0 -> "-". XM1 VL: một số chung, hiện ở cột chuyền cũ, cột chuyền mới để trống. | - |
| BR-28 | Sợi: máy chạy = tổng máy - máy đóng (từng loại); % đạt = nhập kho ÷ mục tiêu nhập kho × 100 (ví dụ 302 ÷ 500 = 60,4%; 36.753 ÷ 21.700 = 169,4%). | - |
| BR-30 | Khi gửi số (UC-02), nếu có ít nhất một ngưỡng đang bật (BR-31..BR-46) bị vượt mà ghi chú trống thì không cho gửi. Ngưỡng "dưới" = số tính nhỏ hơn ngưỡng (bằng thì không vượt); "trên" = lớn hơn ngưỡng; "nhiều hơn" = lớn hơn. Số tính là "-" thì không xét. Thông báo liệt kê mọi chỉ số vượt. Không áp dụng cho UC-03 và lịch sử. Khi không vượt ngưỡng, đơn vị vẫn ghi chú được (ví dụ báo sự cố của nhà máy); ghi chú đó vào báo cáo như mọi ghi chú khác (BR-55). | <Chỉ số> là <giá trị>, vượt ngưỡng (<dưới/trên> <ngưỡng>). Vui lòng ghi chú lý do bằng tiếng Anh trước khi gửi. |
| BR-31 | Dệt kim HCM: % sản lượng tổng dưới 70%. | (theo BR-30) |
| BR-32 | Dệt kim ĐN: % sản lượng dưới 90%. | (theo BR-30) |
| BR-33 | Dệt kim ĐN: máy chạy dưới 5 máy. | (theo BR-30) |
| BR-34 | Dệt thoi: % đạt dưới 80%. | (theo BR-30) |
| BR-35 | Nhuộm HCM: % nhuộm dưới 90%. | (theo BR-30) |
| BR-36 | Nhuộm HCM: % nhập kho (BR-23) dưới 90%. | (theo BR-30) |
| BR-37 | Nhuộm HCM: % nhuộm lại trên 8,5%. | (theo BR-30) |
| BR-38 | Nhuộm HCM: tỷ lệ căng sấy (BR-24) dưới 200%. | (theo BR-30) |
| BR-39 | May (từng cột, kể cả 2 nhóm XM1 VL): hiệu suất dưới 100%. | (theo BR-30) |
| BR-40 | May HCM (XM2, XM3, XM5): MO 8h dưới $40. | (theo BR-30) |
| BR-41 | May XM1 VL chuyền cũ: MO 8h dưới $32. | (theo BR-30) |
| BR-42 | May XM1 VL chuyền mới: MO 8h dưới $20. | (theo BR-30) |
| BR-43 | May (từng cột): giờ làm dưới 8,5 giờ. | (theo BR-30) |
| BR-44 | Sợi 1: máy sợi con đóng nhiều hơn 2 máy. Sợi 4: máy sợi con đóng nhiều hơn 3 máy (2 giá trị ngưỡng riêng). Máy MVS không xét. | (theo BR-30) |
| BR-45 | Sợi 4: % đạt nhập kho dưới 90%. | (theo BR-30) |
| BR-46 | Nhuộm ĐN: % nhuộm (thực tế ÷ công suất) dưới 30%; % nhuộm lại trên 10% (2 giá trị ngưỡng riêng). | (theo BR-30) |
| BR-50 | Trạng thái báo cáo ngày và chuyển trạng thái như mục 4.3. | Báo cáo đang ở trạng thái <x>, không thể <việc>. |
| BR-51 | Chỉ duyệt khi: ngày là ngày làm việc; báo cáo đang Đang nhận số; cả 11 đơn vị có trạng thái Đã gửi hoặc Không sản xuất (không còn Chưa gửi, không còn Trả lại). | Chưa thể duyệt: còn đơn vị chưa gửi số hoặc đang bị trả lại: <danh sách tên đơn vị>. |
| BR-52 | Khi báo cáo ngày là Đã duyệt hoặc Lịch sử: không gửi / sửa / báo không sản xuất / trả lại / sửa ghi chú báo cáo cho ngày đó. Ngày nghỉ không có báo cáo nên luôn sửa được. | Báo cáo ngày dd/mm/yyyy đã duyệt, không sửa được. Liên hệ người phụ trách báo cáo để mở lại. |
| BR-53 | Người xem (không có vai trò `APPROVER`) chỉ xem / tải Excel báo cáo Đã duyệt hoặc Lịch sử. | Báo cáo ngày dd/mm/yyyy chưa được duyệt. |
| BR-54 | Chép tiêu đề / nội dung mail chỉ khi báo cáo Đã duyệt. | Duyệt báo cáo trước khi chép nội dung mail. |
| BR-55 | Ghi chú tự ghép của một phần: lấy ghi chú các đơn vị của phần đó theo thứ tự mục 3; đơn vị Không sản xuất thêm "<Tên trong mail>: No production - <lý do>"; mỗi ghi chú không trống là một dòng bắt đầu bằng "- ". Nếu không đơn vị nào có ghi chú: một dòng "- The control number of <tên phần> is normal." (tên phần: Knitting, Weaving, Dyeing, Sewing, Spinning, TCDN Dyeing). Nếu người duyệt đã sửa (section_notes không trống) thì dùng bản đã sửa. | - |
| BR-56 | Thân mail theo thứ tự: lời chào; dòng trống; câu mở đầu; 6 phần, mỗi phần: tiêu đề `<n>/ <tên phần> (<Thứ> – <ngày> <Tháng>)` (ví dụ `1/ Knitting (Saturday – 28th November)`), các bảng số như mục 8 Screen 3, dòng `*Note:` và ghi chú (BR-55); lời cuối; chữ ký. Phần Knitting có 2 khối `*Knitting HCM` và `*Knitting ĐN`. | - |
| BR-57 | Tiêu đề mail: `[<ngày><đuôi> <THÁNG 3 chữ in hoa>] DAILY PRODUCTION REPORT`; đuôi: 1, 21, 31 -> st; 2, 22 -> nd; 3, 23 -> rd; còn lại th (ví dụ `[28th NOV] DAILY PRODUCTION REPORT`). `{date}` trong câu mở đầu = `<ngày><đuôi> <Tháng đầy đủ tiếng Anh> <năm>` (ví dụ `28th November 2026`). | - |
| BR-58 | Định dạng số (kiểu tiếng Anh: dấu phẩy ngăn nghìn, dấu chấm thập phân): kg, mét, yds, pcs, số máy, số người: số nguyên (Dệt thoi, Sợi: làm tròn đến số nguyên khi hiện); $ : `$` + 2 chữ số lẻ; giờ: 2 chữ số lẻ; %: 1 chữ số lẻ, trừ Nhuộm HCM (nhuộm, định hình, căng sấy, nhập kho, % theo thời gian) và May (% MO, hiệu suất, % cắt) làm tròn đến số nguyên; % nhuộm lại / % lỗi Nhuộm ĐN: 2 chữ số lẻ. Làm tròn: 0,5 lên. | - |
| BR-60 | Phân công người nhập: (tên đăng nhập, đơn vị) không trùng. | <tên đăng nhập> đã được phân cho <tên đơn vị>. |
| BR-61 | Mục tiêu cố định dùng cho ngày D = dòng có effective_from lớn nhất mà ≤ D. Ngày áp dụng không trước 01/01/2026. Thêm dòng cùng (đơn vị, chỉ tiêu, ngày áp dụng) thì ghi đè dòng đó. | Ngày áp dụng phải từ 01/01/2026. |
| BR-62 | Người nhập số chỉ mở / gửi số cho đơn vị được phân (4.1); người duyệt mở / gửi cho mọi đơn vị. | Bạn không được nhập số cho đơn vị này. |
| BR-63 | Ngưỡng: số ≥ 0; ngưỡng % ≤ 1000. | Ngưỡng phải từ 0 đến 1000. |
| BR-64 | Câu mẫu đang dùng không trùng (cùng đơn vị hoặc "Tất cả", so không phân biệt hoa thường). | Câu mẫu này đã có. |
| BR-65 | Ngày lễ: không trùng ngày lễ đã có; không phải Chủ nhật; không xoá / thêm ngày lễ cho ngày đã có báo cáo Đã duyệt. | Ngày dd/mm/yyyy đã là ngày lễ. / Chủ nhật đã là ngày nghỉ. / Ngày dd/mm/yyyy đã có báo cáo duyệt, mở lại báo cáo trước. |
| BR-66 | Cài đặt mail: 4 ô không trống, đúng độ dài 4.7; câu mở đầu chứa `{date}`. | Câu mở đầu phải chứa {date} để app điền ngày báo cáo. |
| BR-70 | File tải lên: .xlsx / .xls, ≤ 10 MB; file lịch sử ≤ 400 dòng mỗi sheet / mỗi tháng. | File phải là Excel (.xlsx, .xls), tối đa 10 MB và 400 dòng mỗi sheet. |
| BR-71 | File số May phải có sheet `May` với đủ 11 cột của 5.1. | File thiếu cột: <danh sách cột>. Hãy tải file mẫu và điền lại. |
| BR-72 | File số May: cột `Xưởng` phải đúng đơn vị đang nhập; XM1 VL phải có cả 2 dòng `Chuyền cũ` và `Chuyền mới`. | File là của xưởng <x>, không phải <đơn vị đang chọn>. / File XM1 VL phải có dòng "Chuyền cũ" và "Chuyền mới". |
| BR-73 | File lịch sử phải đúng mẫu của loại đã chọn: File mẫu lịch sử có ít nhất một sheet tên đúng 5.2 với đủ cột; File cũ Dệt kim HCM có sheet tên tháng và dòng `Item`; File cũ Nhuộm HCM có sheet `Daily report` và dòng `Dyeing production`; File cũ Sợi có sheet `bao cao sl ngay` và 2 khối `SỢI 1`, `SỢI 4`. | File không đúng mẫu <loại file>: không tìm thấy <sheet / cột / dòng>. |
| BR-74 | Dòng lịch sử: ngày từ 01/01/2026 đến hôm qua. Nếu báo cáo ngày đó đã Đã duyệt -> bỏ qua ("Ngày đã duyệt, mở lại báo cáo trước khi ghi đè"). Nếu (ngày, đơn vị) đã có số do đơn vị gửi trên màn hình (source Màn hình / File May) -> bỏ qua ("Đã có số do ngành gửi, không ghi đè"). Nếu đã có số nguồn Lịch sử -> ghi đè. Sau khi lưu, báo cáo của ngày làm việc đó có trạng thái Lịch sử (chỉ khi chưa Đã duyệt). Ngày nghỉ: lưu số, không tạo báo cáo. | (lý do hiện trong cột lý do của bảng kết quả) |
| BR-75 | Dòng lịch sử phải qua BR-13..BR-17 (ô trống trong file mẫu lịch sử: bỏ qua cả dòng với lý do "Thiếu ô <tên ô>"), ghi chú qua BR-12. Ngày trùng trong cùng một sheet / file: bỏ qua mọi dòng của ngày đó ("Ngày bị trùng trong file"). | (lý do hiện trong cột lý do) |

## 8. Screens (Màn hình)
### Giao diện đã chốt (UI concept)
Người dùng trả lời "ok" (dùng toàn bộ đề xuất), 2026-12-01.
- **Menu:** mỗi màn hình là một mục riêng trong menu bên trái của ứng dụng, chia 3 nhóm: "Ngành" (Screen 1 Nhập số theo
  ngành), "Người duyệt" (Screen 2 Theo dõi gửi số, Screen 3 Duyệt và soạn mail, Screen 5 Cài đặt, Screen 6 Đưa lịch sử
  cũ vào), "Báo cáo" (Screen 4 Báo cáo ngày). Đường dẫn `/thynguyen-daily-production-report`.
- **Screen 1:** hàng trên: "Đơn vị" (chọn), "Ngày báo cáo", huy hiệu trạng thái + hạn gửi + giờ gửi / sửa cuối. Khối
  "Mục tiêu tháng" (chỉ Nhuộm HCM, gấp gọn). Khối "Tải file" (chỉ May): "Tải file mẫu" + ô tải file. Bảng số như Excel,
  sửa trong ô: cột Chỉ tiêu (chỉ xem) | Thực tế (điền) | Mục tiêu (chỉ xem) | % (chỉ xem); XM1 VL có cột Chuyền cũ /
  Chuyền mới; dưới bảng liệt kê chỉ số vượt ngưỡng (chữ đỏ). Ghi chú: chọn nhiều câu mẫu + ô "Ghi chú thêm (tiếng
  Anh)". Nút "Gửi số" (không hỏi lại), "Không sản xuất hôm nay" (hộp xác nhận có ô lý do).
- **Screen 2:** "Ngày báo cáo"; ô số: Đã gửi, Gửi trễ, Không sản xuất, Trả lại, Chưa gửi / Quá hạn (trên 11); bảng chỉ xem,
  chọn một dòng: Đơn vị | Tình trạng | Giờ gửi đầu | Giờ sửa cuối | Người gửi | Vượt ngưỡng | Lý do trả lại; nút "Trả lại"
  (hộp xác nhận có ô lý do), "Nhập thay", "Xem báo cáo".
- **Screen 3:** "Ngày báo cáo", huy hiệu trạng thái, nút "Duyệt báo cáo" (hộp xác nhận), "Mở lại" (hộp xác nhận có ô lý
  do), "Tải Excel". 3 thẻ: "Báo cáo 6 phần" (bảng mỗi phần như mail + ô ghi chú, "Lưu ghi chú", "Lấy lại ghi chú của
  ngành"), "Nội dung mail" (tiêu đề + thân mail, nút chép), "Nhật ký" (bảng chỉ xem).
- **Screen 4:** "Ngày báo cáo" + bảng chọn dòng 30 ngày gần nhất (Ngày | Trạng thái | Người duyệt); báo cáo 6 phần chỉ
  xem; "Tải Excel". Không có biểu đồ.
- **Screen 5:** 6 thẻ: Người nhập số, Mục tiêu cố định, Ngưỡng ghi chú, Câu ghi chú mẫu, Ngày lễ, Nội dung mail; mỗi thẻ
  một bảng sửa trong ô như Excel (Nội dung mail: 4 ô chữ) + nút "Lưu"; không hỏi lại.
- **Screen 6:** Bước 1 "Tải file mẫu lịch sử"; Bước 2 "Loại file", "Năm" (chỉ file cũ Dệt kim HCM), ô tải file; Bước 3 ô số
  + bảng kết quả chỉ xem, công tắc "Chỉ hiện dòng lỗi", nút "Lưu N dòng hợp lệ" (hộp xác nhận).
- **Hỏi lại:** có cho Duyệt, Mở lại, Trả lại, Không sản xuất, Lưu lịch sử; không cho Gửi số và các nút Lưu cài đặt.

Quyền mở màn hình do quản trị viên cấp ở `/admin`: Screen 1 cho người nhập số và người duyệt; Screen 2, 3, 5, 6 cho
người duyệt (vai trò `APPROVER`); Screen 4 cho người xem và người duyệt.

### Screen 1: Nhập số theo ngành (landing page)
- **Purpose:** đơn vị gửi số ngày, ghi chú; Nhuộm HCM nhập mục tiêu tháng; May tải file.
- **Inputs:** "Đơn vị" (chọn một; người nhập chỉ thấy đơn vị được phân, chỉ một đơn vị thì chọn sẵn); "Ngày báo cáo"
  (ngày, mặc định BR-05, không sau hôm nay).
- **Thông tin hiện:** trạng thái số (BR-19), hạn gửi, giờ gửi / sửa cuối, trạng thái báo cáo ngày; dòng báo ngày nghỉ,
  lý do trả lại, báo cáo đã duyệt (UC-01).
- **Phiếu số:** các ô của đơn vị (mục 4.2a) kèm mục tiêu và số tính ngay bên cạnh (ví dụ "Thực tế 23.722 / Mục tiêu
  26.500 = 89,5%"); ô nào vượt ngưỡng được đánh dấu và hiện câu BR-30 trước khi gửi. XM1 VL: 2 cột chuyền cũ / mới + ô chung.
- **Ghi chú:** danh sách câu mẫu (chọn nhiều), ô "Ghi chú thêm (tiếng Anh)"; nhắc "Bắt buộc ghi chú" khi vượt ngưỡng.
- **Khối Nhuộm HCM (chỉ đơn vị Nhuộm HCM):** "Mục tiêu tháng": tháng, 4 ô tổng tháng (kg), "Số ngày làm việc", hiện
  mục tiêu ngày; nút "Lưu mục tiêu tháng" -> UC-06.
- **Khối May (chỉ đơn vị May):** nút "Tải file mẫu" -> UC-04; ô tải file -> UC-05.
- **Buttons:** "Gửi số" -> UC-02 (chữ "Lưu thay đổi" khi đã gửi trước đó); "Không sản xuất hôm nay" (mở ô lý do + xác
  nhận) -> UC-03. Các nút bị khoá khi báo cáo đã duyệt.
- **Sau khi bấm:** thông báo của UC; phiếu cập nhật trạng thái.

### Screen 2: Theo dõi gửi số
- **Purpose:** người duyệt biết đơn vị nào đã / chưa gửi để nhắc.
- **Inputs:** "Ngày báo cáo" (mặc định BR-05).
- **Ô tổng:** Đã gửi, Gửi trễ, Không sản xuất, Trả lại, Chưa gửi / Quá hạn (số đơn vị trên 11); trạng thái báo cáo; hạn gửi.
- **Bảng 11 dòng** (thứ tự mục 3): Đơn vị, Tình trạng (BR-19), Giờ gửi đầu, Giờ sửa cuối, Người gửi, Vượt ngưỡng
  (Có / Không), Lý do trả lại. Ngày nghỉ: dòng chữ "Ngày nghỉ - không có báo cáo" và bảng chỉ các đơn vị đã gửi.
- **Buttons:** chọn một dòng -> "Trả lại" (ô lý do) -> UC-09; "Nhập thay" mở Screen 1 với đơn vị và ngày đó; "Xem báo
  cáo" mở Screen 3 ngày đó.

### Screen 3: Duyệt và soạn mail
- **Purpose:** xem báo cáo ghép, sửa ghi chú, duyệt, lấy nội dung mail.
- **Inputs:** "Ngày báo cáo" (mặc định BR-05; ngày nghỉ -> thông báo của UC-08).
- **Thông tin hiện:** trạng thái báo cáo, người / lúc duyệt, lý do mở lại gần nhất; danh sách đơn vị còn thiếu (nếu có).
- **Báo cáo 6 phần** (giống mail, BR-56, BR-58):
  1. Knitting - *Knitting HCM*: bảng "Output quantity category | Target output (kg) | Actual output (kg) | Percentage %"
     với dòng Inside – Sale order, Inside – Processing order, Outside – Outsourcing, Total; bảng "Machine type | Number
     of mc | Actual operation (mc) | Percentage %" với Single mc, Double mc, Total Knitting mc, Yoko mc. *Knitting ĐN*:
     "Target output (met) | Actual output (met) | Percentage %"; "Machine type | Number of mc | Actual operation (mc) |
     Percentage %" với Warp Knit + Circular Knit.
  2. Weaving - "Factory | Target Output | Production output | % Achieve | Quantity (A grade) | % Rate A" (Weaving HCM
     (met)); "Factory | Machines | Number of machines | Actual operation | Percentage" với Loom, Twisting machine, Sizing machine.
  3. Dyeing - "Factory | Target (kg) | Actual (kg) | %" với Dyeing production, Pre-setting Tenter, Finish Tenter,
     Inbound warehouse (finish fabric) - Sales order (mục tiêu, thực tế, % theo BR-23), Processing order (thực tế);
     dòng Re-dye ratio %, Dyeing workshop (by time).
  4. Sewing - cột XM2, XM3, XM5, XM1 (VL) <old_lines> old lines, XM1 (VL) <new_lines> new lines; dòng: Actual MO – full
     day, Working hours (hour), Target MO – Convert to 8h, MO – Convert to 8h, %, Output target by SMV (pcs), Output
     quantity (pcs), Efficiency %, Target cutting (pcs), Actual cutting (pcs), % Cutting achieved, % Matching style,
     Direct Sewers (people).
  5. Spinning - "Factory | Machine | Total Machine | Closed Machine | Operated Machine | Daily Output (kg) | Inbound
     Target | Inbound Actual | % Achieve" với Spinning Mill 1 / 4 × Spinning Machine, MVS Machine.
  6. TCDN Dyeing - "Factory | Max Capacity (yds) | Actual (yds) | %" với Dyeing output, Production inspection, Inbound
     warehouse; dòng Re-dye %, Defect % (target <target_defect_pct>%).
  Mỗi phần: ô ghi chú sửa được (UC-10) + nút "Lưu ghi chú", "Lấy lại ghi chú của ngành".
- **Buttons:** "Duyệt báo cáo" -> UC-11 (hỏi xác nhận); "Mở lại" (ô lý do) -> UC-12; "Chép tiêu đề", "Chép nội dung
  mail" -> UC-13; "Tải Excel" -> UC-14; khối "Nhật ký" -> UC-24.
- **Sau khi bấm:** thông báo của UC; trạng thái và nút cập nhật (trước duyệt: nút chép khoá; sau duyệt: ghi chú chỉ xem,
  hiện nút "Mở lại").

### Screen 4: Báo cáo ngày
- **Purpose:** Ban giám đốc / quản lý xem báo cáo đã duyệt.
- **Inputs:** "Ngày báo cáo" (mặc định BR-05: ngày gần nhất đã duyệt); danh sách 30 ngày báo cáo gần nhất có thể xem
  (ngày, trạng thái Đã duyệt / Lịch sử, người duyệt) để bấm chọn.
- **Thông tin hiện:** tiêu đề mail, báo cáo 6 phần giống Screen 3 (chỉ xem), ghi chú, người và lúc duyệt.
- **Buttons:** "Tải Excel" -> UC-14.
- **Trống:** "Báo cáo ngày dd/mm/yyyy chưa được duyệt." hoặc "Chưa có báo cáo nào được duyệt."

### Screen 5: Cài đặt
- **Purpose:** người duyệt cài các thông tin dùng chung.
- **Mục "Người nhập số":** bảng Tên đăng nhập | Đơn vị; thêm (2 ô) / xoá -> UC-20.
- **Mục "Mục tiêu cố định":** bảng Đơn vị | Chỉ tiêu | Giá trị đang dùng | Áp dụng từ | Người sửa; chọn dòng, nhập giá trị
  mới + "Áp dụng từ ngày" (mặc định hôm nay), "Lưu mục tiêu" -> UC-15; xem lịch sử thay đổi của chỉ tiêu.
- **Mục "Ngưỡng ghi chú":** bảng Mã | Đơn vị | Chỉ số | So sánh (dưới / trên / nhiều hơn) | Giá trị | Bật; "Lưu ngưỡng" -> UC-16.
- **Mục "Câu ghi chú mẫu":** bảng Câu | Đơn vị | Còn dùng; thêm / sửa; "Lưu câu mẫu" -> UC-17.
- **Mục "Ngày lễ":** bảng Ngày | Tên, năm đang chọn; thêm / xoá -> UC-18.
- **Mục "Nội dung mail":** 4 ô (lời chào, câu mở đầu, lời cuối, chữ ký); "Lưu nội dung mail" -> UC-19.

### Screen 6: Đưa lịch sử cũ vào
- **Purpose:** đưa số các ngày từ 01/01/2026 vào app.
- **Bước 1:** nút "Tải file mẫu lịch sử" -> UC-21.
- **Bước 2:** "Loại file" (File mẫu lịch sử / File cũ Dệt kim HCM / File cũ Nhuộm HCM / File cũ Sợi), "Năm" (chỉ với
  File cũ Dệt kim HCM, mặc định năm hiện tại), ô tải file -> UC-22.
- **Bước 3:** ô tổng (tổng dòng, thêm mới, ghi đè, lỗi, từ ngày - đến ngày); bảng kết quả Đơn vị | Ngày | Kết quả | Lý do,
  công tắc "Chỉ hiện dòng lỗi"; nút "Lưu N dòng hợp lệ" -> UC-23 (khoá khi N = 0).
- **Sau khi lưu:** thông báo UC-23; các ngày đã lưu xem được ở Screen 4.

## 9. Acceptance criteria (Tiêu chí nghiệm thu)
- [ ] AC-01: Người nhập được phân SPIN_4 mở Screen 1 vào thứ Hai 30/11/2026 thì đơn vị Sợi 4 được chọn sẵn, ngày mặc định 28/11/2026, hạn gửi "10:00 30/11/2026".
- [ ] AC-02: Người nhập chưa được phân đơn vị mở Screen 1 thì thấy "Bạn chưa được phân đơn vị nào. Liên hệ người phụ trách báo cáo."
- [ ] AC-03: Dệt kim HCM gửi 23.722 / 376 / 977 kg, máy 84 / 66 / 62 với mục tiêu ban đầu: màn hình hiện Total 25.075 / 32.500 = 77,2%, Single 81,6%, Total Knitting mc 150 / 189 = 79,4%; không cần ghi chú (77,2% ≥ 70%).
- [ ] AC-04: Dệt kim HCM gửi số tổng 22.000 kg (67,7%) với ghi chú trống thì không gửi được và thấy câu BR-30 nêu "% sản lượng tổng là 67,7%, vượt ngưỡng (dưới 70%)"; thêm ghi chú tiếng Anh thì gửi được.
- [ ] AC-04b: Dệt thoi đạt 95% (không vượt ngưỡng) vẫn ghi chú "Loom 12 stopped due to power failure at 14:00." và gửi được; ghi chú hiện trong phần Weaving của báo cáo thay cho câu "normal".
- [ ] AC-05: Ghi chú "Sản lượng thấp do thiếu sợi" bị từ chối với câu BR-12.
- [ ] AC-06: Gửi số ngày 28/11 lúc 09:12 30/11 -> "Đã gửi"; đơn vị khác gửi lần đầu lúc 10:05 30/11 -> "Gửi trễ"; sửa lại sau đó vẫn giữ trạng thái của lần đầu.
- [ ] AC-07: Máy Single chạy 110 (tổng 103) bị từ chối với câu BR-15.
- [ ] AC-08: Dệt thoi nhập loại A 36.000 > sản lượng 35.185 bị từ chối với câu BR-16.
- [ ] AC-09: Nhuộm HCM gửi số ngày 03/12/2026 khi chưa có mục tiêu tháng 12/2026 thì thấy "Chưa có mục tiêu tháng 12/2026 của Nhuộm HCM...".
- [ ] AC-10: Nhập mục tiêu tháng nhuộm 825.000 kg, 22 ngày -> mục tiêu ngày 37.500 kg; số ngày 21,5 được chấp nhận; số ngày 0 bị từ chối.
- [ ] AC-11: Nhuộm HCM: nhập kho 21.535 + 6.750 với mục tiêu ngày 34.863 -> % nhập kho 81%; định hình 7.318 + căng sấy 49.087, nhuộm 27.759 -> tỷ lệ 203%, không vượt BR-38; nhuộm lại 9,3% -> bắt ghi chú (BR-37).
- [ ] AC-12: XM2: MO 46,29, giờ 8,79, mục tiêu MO 8h 46,09, mục tiêu 11.231, sản lượng 10.670 -> MO 8h 42,13, % MO 91%, hiệu suất 95%; bắt ghi chú vì hiệu suất < 100% (BR-39); giờ 8,79 không vượt BR-43.
- [ ] AC-13: XM1 VL chuyền mới MO 8h 19,50 -> vượt BR-42; chuyền cũ 34,46 không vượt BR-41; % cắt chỉ hiện ở cột chuyền cũ, mục tiêu cắt trống -> "-".
- [ ] AC-14: Tải file mẫu May của XM3, điền 1 dòng, tải lên -> các ô của phiếu được điền, chưa lưu; tải file của XM2 khi đang chọn XM3 -> câu BR-72; file thiếu cột "Số cắt (pcs)" -> câu BR-71.
- [ ] AC-15: Sợi 1 đóng 3 máy sợi con -> bắt ghi chú (BR-44); Sợi 4 đóng 1 máy MVS, 0 máy sợi con -> không bắt; Sợi 4 nhập kho 36.753 / 21.700 = 169,4% không bắt; 19.000 / 21.700 = 87,6% -> bắt (BR-45).
- [ ] AC-16: Nhuộm ĐN nhuộm 20.000 / 74.000 = 27,0% -> bắt ghi chú; nhuộm lại 8,52% không bắt; 10,5% -> bắt (BR-46).
- [ ] AC-17: Sợi 4 gửi số ngày Chủ nhật 29/11 -> lưu được, thấy "Ngày nghỉ - số được lưu nhưng không đưa vào báo cáo."; Screen 3 chọn 29/11 thấy "Ngày 29/11/2026 là ngày nghỉ, không có báo cáo."
- [ ] AC-18: Đơn vị bấm "Không sản xuất hôm nay" với lý do tiếng Anh -> trạng thái Không sản xuất; ghi chú phần tương ứng có dòng "- <tên trong mail>: No production - <lý do>"; lý do trống -> "Vui lòng nhập lý do."
- [ ] AC-19: Screen 2 ngày 28/11 lúc 10:30 30/11 với 9 đơn vị đã gửi (1 trễ), 1 không sản xuất, 1 chưa gửi -> ô tổng đúng, đơn vị chưa gửi hiện "Quá hạn".
- [ ] AC-20: Người duyệt bấm "Duyệt báo cáo" khi Nhuộm ĐN chưa gửi -> "Chưa thể duyệt: ... Nhuộm ĐN."; khi đủ 11 đơn vị -> "Đã duyệt báo cáo ngày 28/11/2026..."; sau đó người nhập Sợi 4 sửa số -> câu BR-52.
- [ ] AC-21: Trả lại Dệt thoi với lý do -> Dệt thoi thấy lý do ở Screen 1; duyệt bị chặn đến khi Dệt thoi gửi lại.
- [ ] AC-22: Mở lại báo cáo đã duyệt với lý do -> Đang nhận số, Screen 4 không còn hiện ngày đó, đơn vị sửa được; duyệt lại thì hiện lại.
- [ ] AC-23: Báo cáo 28/11 không đơn vị Dệt thoi nào ghi chú -> phần Weaving có dòng "- The control number of Weaving is normal."; người duyệt sửa ghi chú phần Weaving rồi "Lấy lại ghi chú của ngành" -> trở về câu tự ghép.
- [ ] AC-24: Báo cáo 28/11 đã duyệt: "Chép tiêu đề" cho "[28th NOV] DAILY PRODUCTION REPORT"; nội dung bắt đầu bằng lời chào cài đặt, có "I would like to send you the daily report of production on 28th November 2026.", phần "1/ Knitting (Saturday – 28th November)", kết thúc bằng chữ ký cài đặt; trước khi duyệt nút chép bị khoá với câu BR-54.
- [ ] AC-25: Ngày 1, 2, 3, 11, 21, 22, 23 có đuôi st, nd, rd, th, st, nd, rd trong tiêu đề.
- [ ] AC-26: "Tải Excel" ngày 28/11 cho file `bao-cao-san-xuat-2026-11-28.xlsx` có tiêu đề, 6 phần và ghi chú như màn hình.
- [ ] AC-27: Người xem mở Screen 4 thấy ngày gần nhất đã duyệt; chọn ngày chưa duyệt thấy "Báo cáo ngày dd/mm/yyyy chưa được duyệt."
- [ ] AC-28: Sửa mục tiêu Dệt kim HCM Sale order thành 27.000 áp dụng từ 01/12/2026 -> báo cáo 28/11 vẫn dùng 26.500, báo cáo 01/12 dùng 27.000; ngày áp dụng 31/12/2025 bị từ chối.
- [ ] AC-29: Sửa ngưỡng BR-31 thành 80% -> lần gửi sau với 77,2% bắt ghi chú; tắt ngưỡng -> không bắt.
- [ ] AC-30: Thêm câu mẫu có chữ có dấu bị từ chối (BR-12); thêm câu trùng bị từ chối (BR-64).
- [ ] AC-31: Thêm ngày lễ 24/11/2026 -> 24/11 thành ngày nghỉ; hạn gửi của ngày 23/11 là 10:00 25/11; thêm Chủ nhật bị từ chối.
- [ ] AC-32: Câu mở đầu không có {date} bị từ chối (BR-66); đổi chữ ký rồi chép nội dung -> chữ ký mới.
- [ ] AC-33: Phân "thu.le" cho SPIN_4 hai lần -> lần hai bị từ chối (BR-60); người nhập mở đơn vị không được phân -> câu BR-62.
- [ ] AC-34: Tải file cũ Sợi (sheet `bao cao sl ngay`) -> ngày 28/11/2026 có Sợi 4: đóng 0 máy sợi con, 1 máy MVS, 20.202,6 kg, 2.894,6 kg, nhập kho 36.752,6 kg; dòng "Tổng 11.2026", dòng "NGHỈ LỄ" bị bỏ qua.
- [ ] AC-35: Tải file cũ Dệt kim HCM năm 2026, sheet NOVEMBER -> cột Nov.01 (Chủ nhật, trống) bị bỏ qua; ngày 02/11 có Inside Sale 20.214, Processing 2.177, Outside 1.101 + 0 = 1.101, máy 71 / 66 / 67.
- [ ] AC-36: Tải file cũ Nhuộm HCM tháng 09 -> ngày 03/09/2026 có nhuộm 40.128,7 kg (hiện 40.129), định hình 2.607, căng sấy 36.679, nhập kho TC 21.638, GC 2.476, nhuộm lại 7,6%; ngày không có số bị bỏ qua.
- [ ] AC-37: Đưa lịch sử vào ngày đã có báo cáo duyệt -> dòng bị bỏ qua với lý do BR-74; ngày đã có số đơn vị gửi trên màn hình -> bỏ qua; đưa lại cùng file -> các dòng thành "Ghi đè".
- [ ] AC-38: Sau khi lưu lịch sử tháng 11 của Sợi, Screen 4 xem được ngày 28/11 với trạng thái Lịch sử; đơn vị không có số hiện "No data".
- [ ] AC-39: File lịch sử .pdf hoặc trên 10 MB bị từ chối với câu BR-70; chọn "File cũ Sợi" nhưng tải file Dệt kim -> câu BR-73.
- [ ] AC-40: Nhật ký ngày 28/11 hiện các dòng Gửi số, Trả lại, Duyệt với người và thời gian.

## 10. Open questions (Câu hỏi mở)
- Giả định: Nhuộm HCM - ý "tenter cộng lại pre và tenter dưới 200%" được hiểu là (định hình + căng sấy) ÷ nhuộm dưới 200% (BR-24, BR-38), giống cột "Tỷ lệ" trong file Nhuộm của ngành.
- Giả định: Nhuộm ĐN - "dưới 30% capacity" chỉ áp dụng cho % nhuộm (BR-46); % lỗi không có ngưỡng bắt ghi chú (chỉ hiện "target 1%" trong báo cáo).
- Giả định: bảng Nhuộm HCM trong báo cáo có 3 cột số "Target (kg) | Actual (kg) | %" (mail mẫu có tiêu đề "Capacity" nhưng chỉ có một số mục tiêu).
- Giả định: người duyệt (vai trò `APPROVER`) nhập thay được mọi đơn vị; người nhập số do người duyệt phân ở Screen 5.
- Giả định: ghi chú của nhiều đơn vị trong cùng một phần được ghép mỗi ghi chú một dòng "- ...", không thêm tên đơn vị (đơn vị tự ghi trong câu, ví dụ "SF2 efficiency was low..."); đơn vị Không sản xuất có thêm tên.
- Giả định: gửi trễ tính theo lần gửi đầu; sửa hoặc gửi lại sau khi bị trả lại không đổi.
- Giả định: định dạng số và số chữ số lẻ theo BR-58 (giống mail mẫu).
- Giả định: lịch sử từ file cũ Dệt kim, Nhuộm, Sợi không có ghi chú (cột lý do đóng máy của Sợi là tiếng Việt nên không lấy); ghi chú lịch sử chỉ lấy từ file mẫu lịch sử.
- Giả định: mục tiêu của các ngày lịch sử lấy theo mục tiêu cố định đang có (áp dụng từ 01/01/2026, người duyệt thêm giá trị cũ nếu khác) và mục tiêu tháng Nhuộm HCM nhập ở Screen 1; tháng chưa có mục tiêu thì % hiện "-".
- Giả định: chữ ký mail luôn là của người phụ trách (cài đặt), dù ai duyệt.
- Giả định: app không gửi mail; người duyệt chép tiêu đề và nội dung dán vào Outlook. Bảng khi dán vào Outlook có thể không giữ khung / màu; khi đó gửi kèm file Excel (UC-14).
- Giả định: ngành May tải file theo mẫu do app tạo (5.1); đọc thẳng file xuất từ Shopfloor để đợt sau khi có file mẫu.
- Giả định (triển khai): việc phân người nhập cho đơn vị (mục 4.1, UC-20, BR-60) được làm bằng **vai trò** trên trang phân quyền `/admin`: quản trị viên tick vai trò đơn vị (Dệt kim HCM, ..., Nhuộm ĐN) và vai trò "Người duyệt" cho từng người; app không giữ danh sách người dùng riêng. Thẻ "Người nhập số" ở Screen 5 chỉ hướng dẫn việc này. Quản trị viên được coi là người duyệt.
- Giả định (triển khai): mọi việc của người duyệt (trả lại, ghi chú báo cáo, duyệt, mở lại, cài đặt, lịch sử) báo "Chỉ người duyệt báo cáo được làm việc này." khi người khác bấm.
- Giả định (triển khai): báo cáo ngày chỉ được tạo khi có đơn vị gửi số, ghi chú, duyệt hoặc đưa lịch sử; ngày chưa có gì coi như "Đang nhận số".
- Giả định (triển khai): so ngưỡng trên số đã làm tròn như hiển thị (% 1 chữ số lẻ, $ và giờ 2 chữ số lẻ).
- Giả định (triển khai): đơn vị bị trả lại vẫn hiện số trong báo cáo trước khi duyệt nhưng tính là còn thiếu (BR-51); gửi lại thì xoá lý do trả lại. Mỗi dòng ghi chú của đơn vị thành một dòng "- " trong báo cáo.
- Giả định (triển khai): bảng trong nội dung mail là chữ thường, các cột cách nhau bằng " | "; Excel dòng 1 là tiêu đề mail.
- Giả định (triển khai): file cũ - ô số nguyên có số lẻ vẫn nhận (làm tròn 1 chữ số lẻ); ngày trống, dòng tổng, NGHỈ LỄ / ĐÓNG MÁY / OF không hiện trong bảng kết quả; file Dệt kim các tháng chỉ có dòng "Fabric(Set)" (không có Single / Double) bị báo "Thiếu ô Máy Single chạy" - đưa các tháng đó vào bằng file mẫu lịch sử; ô trống "Tổng số máy đóng" / "SLNK" của file Sợi đọc là 0.
- Giả định (triển khai): Screen 5 lưu cả bảng một lần (UC-15..UC-18 nhận danh sách dòng); câu mẫu / ngày lễ bỏ khỏi bảng thì được đánh dấu xoá; đổi tên ngày lễ của ngày đã duyệt vẫn được, chỉ thêm / bỏ bị chặn (BR-65). Mục tiêu cố định không đổi giá trị thì báo "Không có thay đổi nào."
- Giả định (triển khai): Screen 4 với người duyệt liệt kê mọi ngày đã có báo cáo; với người xem chỉ ngày Đã duyệt / Lịch sử.
- Giả định (triển khai): nút "Chép tiêu đề" / "Chép nội dung mail" là nút chép có sẵn ở góc khung chữ; trước khi duyệt khung chữ chỉ xem, không có nút chép.
- Ngoài phạm vi đợt này: gửi mail tự động, nhắc ngành bằng mail, dịch tự động, đọc ảnh chụp, nối thẳng Shopfloor, biểu đồ xu hướng theo tháng.

## 11. Implementation map (filled by the AI)
| Spec item | Code |
|---|---|
Controller: `DailyProductionReportController` (`backend/features/daily_production_report/controllers/daily_production_report_controller.py`); services in `services/`.

| Spec item | Code |
|---|---|
| Mục 3 (đơn vị), 4.2a, 4.4, 4.6 (mặc định), 4.7, 4.8 (mặc định) | `constants.py`, `models/catalog.py`, `models/enums.py` |
| 4.1 / UC-20 / BR-60 | thay bằng vai trò trong `frontend/features/daily_production_report/manifest.py` + `business/access_business.py` |
| 4.2 | `models/unit_daily_entry.py`, `repositories/unit_daily_entry_repository.py` |
| 4.3 | `models/daily_report.py`, `repositories/daily_report_repository.py` |
| 4.4 | `models/fixed_target.py`, `repositories/fixed_target_repository.py` |
| 4.5 | `models/dyeing_monthly_plan.py`, `repositories/dyeing_plan_repository.py` |
| 4.6 | `models/note_threshold.py`, `repositories/note_threshold_repository.py` |
| 4.7 | `models/mail_settings.py`, `repositories/mail_settings_repository.py` |
| 4.8 | `models/note_template.py`, `repositories/note_template_repository.py` |
| 4.9 | `models/holiday.py`, `repositories/holiday_repository.py` |
| 4.10 | `models/action_log.py`, `repositories/action_log_repository.py` |
| 5.1 | `builders/sewing_template_builder.py`, `builders/sewing_file_builder.py` |
| 5.2 | `builders/history_template_builder.py`, `builders/history_template_reader_builder.py` |
| 5.3 / 5.4 / 5.5 | `builders/legacy_knitting_builder.py`, `builders/legacy_dyeing_builder.py`, `builders/legacy_spinning_builder.py`, `builders/raw_sheet.py`, `builders/history_records_builder.py` |
| 5.6 | `builders/report_excel_builder.py` |
| 5.7 | `builders/mail_body_builder.py`, `builders/report_sections_builder.py`, `builders/number_format.py` |
| UC-01 | `open_entry_form()` -> `services/open_entry_form_service.py` |
| UC-02 | `submit_entry()` -> `services/submit_entry_service.py` |
| UC-03 | `report_no_production()` -> `services/report_no_production_service.py` |
| UC-04 | `download_sewing_template()` -> `services/download_sewing_template_service.py` |
| UC-05 | `read_sewing_file()` -> `services/read_sewing_file_service.py` |
| UC-06 | `save_dyeing_plan()` -> `services/save_dyeing_plan_service.py` |
| UC-07 | `get_submission_status()` -> `services/get_submission_status_service.py` |
| UC-08 | `get_daily_report()` -> `services/get_daily_report_service.py` |
| UC-09 | `return_entry()` -> `services/return_entry_service.py` |
| UC-10 | `save_section_note()` -> `services/save_section_note_service.py` |
| UC-11 | `approve_report()` -> `services/approve_report_service.py` |
| UC-12 | `reopen_report()` -> `services/reopen_report_service.py` |
| UC-13 | `get_mail_content()` -> `services/get_mail_content_service.py` |
| UC-14 | `export_report_excel()` -> `services/export_report_excel_service.py` |
| UC-15 | `save_fixed_targets()` -> `services/save_fixed_targets_service.py` |
| UC-16 | `save_thresholds()` -> `services/save_thresholds_service.py` |
| UC-17 | `save_note_templates()` -> `services/save_note_templates_service.py` |
| UC-18 | `save_holidays()` -> `services/save_holidays_service.py` |
| UC-19 | `save_mail_settings()` -> `services/save_mail_settings_service.py` |
| UC-21 | `download_history_template()` -> `services/download_history_template_service.py` |
| UC-22 | `preview_history()` -> `services/preview_history_service.py` |
| UC-23 | `commit_history()` -> `services/commit_history_service.py` |
| UC-24 | `list_action_log()` -> `services/list_action_log_service.py` |
| UC-25 | `preview_entry()` -> `services/preview_entry_service.py` |
| UC-26 | `get_settings()` -> `services/get_settings_service.py` |
| UC-27 | `list_report_days()` -> `services/list_report_days_service.py` |
| BR-01, BR-02, BR-03, BR-05 | `business/calendar_business.py` |
| BR-04, BR-12, BR-18 | `business/text_rules.py` |
| BR-13..BR-17 | `business/entry_rules.py` |
| BR-10, BR-11, BR-19, BR-52 | `business/entry_business.py` |
| BR-20..BR-28, BR-61 (chọn giá trị theo ngày) | `business/calculation_business.py` |
| BR-30..BR-46 | `business/threshold_business.py` |
| BR-50..BR-57 | `business/report_business.py`, `business/report_assembly_business.py` |
| BR-58 | `builders/number_format.py`, `business/number_text.py` |
| BR-22, BR-61, BR-63..BR-66 | `business/settings_business.py` |
| BR-62, BR-53 (vai trò) | `business/access_business.py` |
| BR-70..BR-73 | `business/file_rules.py`, các builder file |
| BR-74, BR-75 | `business/history_business.py` |
| Screen 1 | `frontend/features/daily_production_report/pages/entry_page.py` |
| Screen 2 | `frontend/features/daily_production_report/pages/submission_status_page.py` |
| Screen 3 | `frontend/features/daily_production_report/pages/approval_page.py` |
| Screen 4 | `frontend/features/daily_production_report/pages/daily_report_page.py` |
| Screen 5 | `frontend/features/daily_production_report/pages/settings_page.py` |
| Screen 6 | `frontend/features/daily_production_report/pages/history_import_page.py` |
| Thành phần riêng | `frontend/features/daily_production_report/components/` (flash, labels, badges, entry_grid, report_view, dialogs) |
| Tests | `backend/features/daily_production_report/tests/` |
| Logs | mọi service ghi các bước vào `logs/app.log` |
