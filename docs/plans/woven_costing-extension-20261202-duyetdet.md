# woven_costing - mở rộng 2026-12-02: Duyệt giá ngành Dệt HCM

## Thêm / thay đổi
- Ngành "Dệt HCM" vào phần duyệt giá ngành (BR-125): vai trò `NGANH_DET_HCM` (đã có từ báo cáo doanh thu), costsheet có
  phần dệt (Mộc / Vải Thành Phẩm / Gia công dệt), mọi nhà máy nhuộm; mọi việc như ngành Nhuộm.
- BR-126: thông tin Dệt hiện trong khung chi tiết và cột "Thông tin Dệt" của file Excel; chỗ lệch = các bước Se / Hồ / Cone /
  Gia công so với cột Quy trình của file OC Dệt + thông số vải trên phiếu so với dữ liệu mã vải hiện tại.
- Báo cáo doanh thu Dệt gửi được yêu cầu Sales. AC-131..AC-133.

## Ảnh hưởng tới cái đang có
- Phiếu Vải Thành Phẩm có 2 dòng "Kiểm của ngành" (Nhuộm trước, Dệt sau). Không đổi cách tính, dữ liệu đã lưu.

## Câu hỏi đã trả lời
1a phiếu có phần dệt, mọi nhà máy; 2a danh sách thông tin như đề xuất; 3a so bước quy trình + thông số vải; 4a từ chối phiếu
Chờ duyệt -> Trả lại; 5a báo cáo doanh thu Dệt gửi được yêu cầu Sales (người dùng "ok").

## Truy vết
| Mục | Code | Test | Trạng thái |
|---|---|---|---|
| BR-125 | `models/enums.py` (Department.WEAVING_HCM), `models/access.py`, `business/access_business.py`, `business/department_review_business.py` (sheet_in_scope, doc_items, next_request_no), `services/get_doc_review_service.py` | `test_ac131_*`, `test_ac133_*` | ✅ |
| BR-126 | `business/department_review_business.py` (_weaving_item, weaving_steps, _weaving_gaps), `repositories/department_data.py` (fabrics), `models/department_review.py` (info, fabrics), `dto/department_dto.py`, `builders/department_builders.py` | `test_ac132_*` | ✅ |
| Màn hình 9, 11 | `pages/department_review_page.py` (_weaving_part), `pages/revenue_report_page.py` | trình duyệt | ✅ |
| Hồi quy | - | toàn bộ bài kiểm tra | ✅ |

Kết quả 2026-12-02: ALL CHECKS PASSED (811), APP IS HEALTHY. Trình duyệt (xuanttt, SO): Duyệt giá ngành có ngành "Dệt HCM", 2
phiếu chờ kiểm; khung chi tiết CS-ASTY-2026-00007 hiện mã vải, 6 dòng sợi, 4 dòng Se, mắc phân băng, cone, chi phí dệt
10.706 đ/m; không duyệt / từ chối phiếu thật nào.
