# woven_costing - mở rộng 2026-12-02: Duyệt giá ngành (đợt 1: Nhuộm HCM, Nhuộm TCDN)

## Thêm / thay đổi
- Vai trò mới: Ngành Nhuộm HCM (`NGANH_NHUOM_HCM`), Ngành Nhuộm TCDN (`NGANH_NHUOM_TCDN`); SO làm được việc của cả 2.
- Dữ liệu mới: 4.27 Kết quả kiểm của ngành, 4.28 Yêu cầu Sales, 4.29 Lần tải file OC ngành. Không thêm cột vào bảng cũ
  (bản app trên server vẫn đọc được mọi dòng; lịch sử dùng hành động "Trả lại" sẵn có).
- File: F-11 File OC ngành (OC bắt buộc; Mã hàng, Nguyên liệu, Cấp màu, Quy trình, Ngày, Buyer tùy chọn), F-12 xuất Excel.
- UC-56..UC-64; BR-110..BR-118; Màn hình 9 "Duyệt giá ngành", Màn hình 10 "Yêu cầu Sales" (nhóm menu "Ngành"); thay đổi
  Màn hình 2, 3, 5, 8; AC-116..AC-123.

## Ảnh hưởng tới cái đang có
- Kiểm của ngành không chặn Duyệt / Chốt đơn. Chỉ một chỗ đổi luồng: ngành từ chối phiếu Chờ duyệt -> phiếu Trả lại (như
  người duyệt trả lại), lịch sử thêm hành động "Ngành từ chối".
- Process reference (BR-107) đọc thêm các dòng file OC ngành Nhuộm TCDN. Cách tính, các nút cũ không đổi.
- UC-52, UC-53 thêm người dùng là Ngành Nhuộm TCDN.

## Dữ liệu đã lưu
- 3 bảng mới (migration 0003); không đổi bảng cũ. Phiếu cũ không đổi; phiếu đang Chờ duyệt /
  Đã duyệt / Đã chốt đơn tự hiện "Chờ kiểm" cho ngành (không cần chạy gì thêm).

## Câu hỏi đã trả lời
Vòng 1: 3 ngành (Nhuộm HCM, Nhuộm TCDN, Dệt); 2 kiểu kiểm (ngành tự tìm theo OC / danh sách; ngành tải danh sách OC); 3a không
chặn; 4 báo cả thiếu lẫn dư; 5 nội dung theo từng ngành, Dệt thêm thông tin sợi / mã vải; 6a costsheet + phiếu gia công; 7 như
câu 2. Email: không làm được -> báo trong app + xuất Excel.
Vòng 2: 1a chia đợt (Dệt đợt 2); 2a từ Chờ duyệt; 3a gợi ý Sales theo khách hàng; 4a file riêng mỗi ngành, ô trống thì
không so; 5a (phiếu Chờ duyệt sửa ngay, phiếu đã duyệt mới tạo phiên bản mới); 6a trạng thái từng ngành; 7b Dệt để sau;
duyệt hàng loạt: chỉ đánh Từ chối dòng sai, nút duyệt các dòng còn lại.
Vòng 3: 1a từ chối phiếu Chờ duyệt -> Trả lại; 2a HCM chỉ so nguyên liệu, cấp màu; 3a duyệt hàng loạt gồm dòng lệch; 4a
phiếu gia công theo dòng; 5a 2 màn hình mới trong nhóm "Ngành" + "Ngành yêu cầu" ở Việc chờ tôi.

## Truy vết (điền khi làm)
| Mục | Code | Test | Trạng thái |
|---|---|---|---|
| 4.27..4.29, F-11, F-12 | `models/department_review.py`, migration 0003, `repositories/department_repository.py`, `builders/file_readers.py`, `builders/department_builders.py` | `test_ac120_*`, `test_ac121_*` | ✅ |
| BR-110, BR-111, UC-56, UC-57 | `business/department_review_business.py`, `business/access_business.py`, services list / review | `test_ac116_*`, `test_ac118_*`, `test_ac122_*` | ✅ |
| BR-112, BR-114 | `business/department_review_business.py` (gaps, plant_process, match_items) | `test_ac117_*` | ✅ |
| BR-113, UC-58 | `repositories/department_data.py` (save_review), `services/review_document_service.py` | `test_ac118_*` | ✅ |
| BR-115, BR-118, UC-59, UC-60, UC-64 | services search_oc / create_sales_requests / list_sales_requests / close_sales_request, `refresh_requests` | `test_ac119_*` | ✅ |
| BR-116, BR-117, UC-61..UC-63 | services preview_oc_file / save_oc_file / get_oc_upload / bulk_review_oc_file | `test_ac120_*`, `test_ac121_*` | ✅ |
| Màn hình 9, 10; Màn hình 2, 3, 5, 8 | `pages/department_review_page.py`, `pages/sales_request_page.py`, `pages/my_tasks_page.py`, `pages/costsheet_page.py`, `pages/dyeing_job_page.py`, `pages/norm_parameter_page.py` | trình duyệt + test_pages_render | ✅ |
| AC-123 hồi quy: test cũ | - | `test_ac123_*`, toàn bộ bài kiểm tra | ✅ |

Kết quả 2026-12-02: ALL CHECKS PASSED (798), migration 0003 đã chạy (3 bảng mới), APP IS HEALTHY. Trình duyệt (xuanttt, vai
trò SO): menu "Ngành" có 2 mục; ngành Nhuộm TCDN thấy 2 phiếu Chờ kiểm; khung chi tiết CS-ASTY-2026-00007 (Poly · Dark,
"Phiếu chưa có Số OC…"); "Kiểm tra" file OC thử 2 dòng -> "Đọc được 2 OC: ghép được 1 phiếu, 1 OC chưa có phiếu." (không
lưu); Yêu cầu Sales trống; Việc chờ tôi có nhóm "Ngành yêu cầu"; costsheet hiện "Kiểm của ngành: Nhuộm TCDN – Chờ kiểm".
Không duyệt / từ chối phiếu thật nào khi thử.

## Sửa 2026-12-02 sau lần thử
- Gợi ý Sales và ô chọn Sales nhận bỏ người lập phiếu team SO (BR-118).
- Bảng Chờ kiểm / Đã kiểm hiện đủ thông tin theo chiều ngang, tick Duyệt / Từ chối + lý do, nút Lưu kết quả kiểm (service bulk_review_items, test test_review_table_20261202.py); khung chi tiết cũ bỏ. ALL CHECKS PASSED (813), APP IS HEALTHY; trình duyệt: bảng Nhuộm TCDN hiện cột Duyệt / Từ chối / Lý do và các cột thông tin khi kéo ngang (không lưu gì).
