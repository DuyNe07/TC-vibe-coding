# woven_costing - Mở rộng 2026-12-02: Tải costsheet từ file Excel

## Thêm / thay đổi
- Màn hình 1: nút "Tải costsheet từ Excel" (UC-69 kiểm tra, UC-70 tạo phiếu Nháp). Màn hình 2: phần "So sánh với file
  Excel" (UC-71) cho phiếu tạo từ file.
- File mới F-15 (mẫu tính giá HCM / TCDN, sheet CostSheet). Quy tắc BR-127..BR-130. Tiêu chí AC-134..AC-139.
- Dữ liệu mới 4.31 (bảng riêng): mỗi lần tạo phiếu từ file + bảng so sánh.

## Ảnh hưởng đến cái đang có
- UC-15 / UC-16 dùng lại nguyên; không đổi cách tính, không đổi BR cũ. Phiếu tạo từ file là costsheet bình thường.
- Không thêm trường vào costsheet đã lưu, không thêm loại lịch sử mới (bản app cũ trên server vẫn đọc được phiếu).

## Dữ liệu đã lưu
- Không đổi. Bảng mới 4.31 cần 1 lần thêm bảng (migration mới); phiếu cũ không có bản ghi 4.31.

## Câu hỏi đã trả lời
- Vòng 1: 1a cả 2 mẫu; 2a chỉ ô Sales điền, app tính lại; 3a bảng so sánh; 4a mỗi lần 1 file; 5a phiếu Nháp; 6b có lỗi
  thì không tạo phiếu, báo từng chỗ.
- Vòng 2 ("ok"): sợi khác mã vải -> lỗi; nhà máy tự nhận theo mẫu; Se / cone lấy đúng file; Loại giá chọn lúc tải; Số PO
  vào Ghi chú; bảng so sánh lưu cùng phiếu.
- Vòng 3 ("ok"): tick Se / Hồ, bảng Se, cone do app tự xác định, file chỉ để so -> điểm bất thường (BR-131, 4.31b); có bất thường vẫn tạo phiếu; tham số khác giữ số file + báo; kiểm cả tỷ lệ sợi, tỷ giá, công đoạn nhuộm TCDN, giá.
- Giao diện ("ok"): khung bấm để mở trên Màn hình 1; xem thêm sợi / Se / cone đọc được; phần so sánh ở thẻ Giá bán & lợi nhuận; không hỏi lại khi tạo phiếu nháp.

## Truy vết (mới / đổi)
| Mục | Code | Test |
|---|---|---|
| BR-127, AC-137 | `business/costsheet_import_business.py` template | test_ac137_template_and_hcm_file |
| BR-128, UC-69, UC-70, AC-134 | `business/costsheet_import_business.py` read / apply / prepare; services preview / create | test_ac134_file_creates_a_draft_with_app_decisions_and_anomalies |
| BR-129, AC-135, AC-136 | check / _check_yarns / _check_lists | test_ac135_ac136_errors_block_the_costsheet |
| BR-130, UC-71, AC-138 | compare; `services/get_costsheet_import_service.py`; Màn hình 2 | test_ac134…, test_ac139… |
| BR-131, AC-140 | anomalies | test_ac134… |
| 4.31 | `models/costsheet_import.py`, migration 0005, `repositories/costsheet_import_repository.py` | test_ac134… |
| hồi quy: test cũ | - | scripts/check.py (toàn bộ) |

## Vòng 4 (2026-12-03, sau khi thử 13 file DT T10; người dùng chọn 1a 2a 3a 4a 5a)
- 1a: bảng Se gộp sợi carbon vào sợi chính cùng hướng, cùng độ săn, sợi dài bằng nhau ("75D + CB") - BR-86 sửa, mọi phiếu.
- 2a: chi số spun se đôi lấy theo tên sợi của mã vải ("60/2"), gộp dòng cùng chi số + độ săn - BR-86 sửa.
- 3a: tên khách hàng viết tắt nằm trong đúng 1 tên danh mục -> lấy tên đó + điểm bất thường; nhiều tên -> lỗi - BR-129 sửa.
- 4a: tìm trang theo tiêu đề "BẢNG TÍNH GIÁ ĐƠN HÀNG VẢI DỆT"; nhiều trang -> Sales chọn ở ô "Trang tính giá" - BR-127 sửa.
- 5a: chỉ nhận mẫu 2025-2026; mẫu cũ và file gia công nhuộm báo rõ chưa nhận; tải file gia công nhuộm để sau - BR-127 sửa.
- Ảnh hưởng: không đổi dữ liệu đã lưu. Dòng Se còn là gợi ý của app đổi theo cách mới ở lần Tính lại kế tiếp. AC-57, AC-62,
  AC-137 đổi theo quy tắc mới (bài kiểm tra cũ đổi theo).
- Kết quả thử lại (chỉ đọc, không lưu): Se khớp file ở EF2899, EM2338, TM1404, TS3543, EM2204; giá vốn lệch ≤ 0,55% ở 7/8
  file đọc được (EF1569 -1,07%, EF2792 2,93% do Dệt).

| Mục | Code | Test |
|---|---|---|
| BR-86 sửa, AC-141 | `business/hint_business.py` | test_ac141_* |
| BR-129 sửa, AC-142 | `business/costsheet_import_business.py` customer | test_ac142_short_customer_name_taken_from_the_list |
| BR-127 sửa, AC-143 | `builders/costsheet_excel_reader.py`, sheet_choice, ô Trang tính giá | test_ac143_costing_sheet_found_by_title_and_chosen_when_several |
| BR-127 sửa, AC-144, AC-145 | template | test_ac144_ac145_dyeing_job_and_old_templates_are_named |
| AC-57, AC-62, AC-137 sửa | - | test_ac57…, test_ac62…, test_ac137… (đổi theo quy tắc mới) |
| hồi quy: test cũ | - | scripts/check.py (toàn bộ) |
