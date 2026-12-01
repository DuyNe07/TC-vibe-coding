# woven_costing - mở rộng 2026-11-30: hiện Quy trình chuẩn ở thẻ Nhuộm

## Thêm / thay đổi
- BR-105 (mới, chỉ xem): dòng "Quy trình chuẩn: …" như ô D90 sheet CostSheet file TCDN.
  - TCDN: lấy cột "Quy trình chuẩn" (4.5.10) của dòng `Nhuộm tiêu chuẩn-<nguyên liệu>-…` trong bộ định mức của phiếu,
    giữ nguyên chữ; một dòng cho mọi cấp màu / Blended.
  - Yarn dyed, ô trống -> "Chuẩn Bị-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói".
  - Chưa chọn nguyên liệu -> không hiện. HCM -> nhãn "Quy trình chuẩn" giá trị "—".
  - Không cảnh báo công đoạn trùng (5a).
- UC-29, UC-41: thêm BR-105 vào Rules applied.
- 4.16: thêm dòng "(chỉ xem) quy trình chuẩn".
- Màn hình 2 khối E và Màn hình 8 Chi tiết dòng: dòng chữ ngay dưới ô Nguyên liệu nhuộm / Cấp màu (1a).
- AC-107, AC-108, AC-109 (hồi quy).

## Ảnh hưởng tới cái đang có
- Không đổi cách tính, không đổi số tiền, không đổi nút, quyền, trạng thái.

## Dữ liệu đã lưu
- Không thêm cột, không migration: chữ đọc từ bộ định mức đã lưu của phiếu. Phiếu cũ tự hiện dòng này.

## Câu hỏi đã trả lời
1a dưới ô chọn; 2 một dòng; 3 Yarn dyed = "Chuẩn Bị-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói"; 4 HCM hiện nhãn, để
trống; 5a không nhắc; 6 phiếu gia công cũng hiện.

## Truy vết (điền khi làm)
| Mục | Code | Test | Trạng thái |
|---|---|---|---|
| BR-105 | `business/norm_lookup_business.py` (tcdn_standard_processes), `constants.py` | `test_ac107_*`, `test_ac108_yarn_*` | ✅ |
| UC-51 (thêm khi làm: lấy chuỗi theo bộ định mức của phiếu) | `services/get_standard_processes_service.py`, `dto/list_dto.py`, controller `get_standard_processes` | `test_ac108_service_*` | ✅ |
| UC-29 (costsheet) | `pages/costsheet_page.py`, `components/costsheet_dyeing.py` | trình duyệt | ✅ |
| UC-41 (phiếu gia công) | `pages/dyeing_job_page.py`, `components/costsheet_dyeing.py` | trình duyệt | ✅ |
| Màn hình 2, 8 | `components/costsheet_dyeing.py` (standard_process_line) | trình duyệt | ✅ |
| AC-109 hồi quy: test cũ | - | `test_ac109_*`, toàn bộ bài kiểm tra | ✅ |

Kết quả: ALL CHECKS PASSED (522), Database is up to date, APP IS HEALTHY. Trình duyệt (xuanttt, localhost:8599):
CS-CONG39-2026-00003 nhà máy HCM -> "Quy trình chuẩn: —"; đổi thử sang TCDN (không lưu): chưa chọn nguyên liệu -> không
hiện; Poly -> chuỗi Poly; Yarn dyed -> "Chuẩn Bị-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói". GC-SONE-2026-00001 Chi
tiết dòng (Poly) -> chuỗi Poly. Không có lỗi trong nhật ký.
