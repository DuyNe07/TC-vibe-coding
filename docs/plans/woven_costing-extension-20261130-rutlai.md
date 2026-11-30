# woven_costing - mở rộng 2026-11-30: Rút lại phiếu đang chờ duyệt

## Thêm / thay đổi
- UC-49 Rút lại costsheet đang Chờ duyệt (chủ phiếu / SO) -> Nháp, cùng số, cùng phiên bản, mọi ô giữ nguyên; lý do không
  bắt buộc; lịch sử "Rút lại".
- UC-50 Rút lại phiếu gia công nhuộm đang Chờ duyệt -> Nháp (không có ô lý do vì phiếu gia công không có lịch sử).
- BR-104 quy tắc rút lại (3 thông báo). BR-30, BR-99 sửa: thêm Chờ duyệt -> Nháp.
- 4.19 lịch sử: thêm giá trị "Rút lại".
- Màn hình 2: nút "Rút lại" ở thanh nút + hộp xác nhận có ô lý do. Màn hình 8: nút "Rút lại" + hộp xác nhận.
- Không thêm "gỡ duyệt" (người dùng chọn 8a).
- AC-103..AC-106.

## Ảnh hưởng tới cái đang có
- Các trạng thái, quyền duyệt / sửa, Duyệt, Trả lại, Hủy, Tạo phiên bản mới, OC, chốt đơn, duyệt tự động giữ nguyên.
- Màn hình 3: phiếu rút lại tự biến khỏi "Chờ tôi duyệt" (vì không còn Chờ duyệt) - không đổi code màn hình 3.

## Dữ liệu đã lưu
- Không thêm cột, không cần migration. Phiếu cũ giữ nguyên.
- Lịch sử costsheet có thêm giá trị hành động "Rút lại". Bản app cũ (chưa cập nhật) đọc lịch sử của phiếu đã rút lại có
  thể báo lỗi ở thẻ Lịch sử phiếu đó -> chỉ dùng nút "Rút lại" trên dữ liệu chung sau khi bản mới đã lên server.

## Câu hỏi đã trả lời
1a chủ phiếu + SO; 2a về Nháp giữ nguyên; 3a lý do không bắt buộc; 4a phiếu biến khỏi Chờ tôi duyệt + lịch sử; 5a nút ở
thanh nút cuối phiếu + hộp xác nhận; 6a phiếu gia công cũng có; 7 đồng ý thông báo khi đã duyệt / trả lại; 8a không gỡ duyệt.

## Truy vết (điền khi làm)
| Mục | Code | Test | Trạng thái |
|---|---|---|---|
| BR-104, BR-30, BR-99 | `business/workflow_business.py` | `tests/test_recall_20261130.py` | ✅ |
| UC-49 | `services/recall_costsheet_service.py`, controller `recall_costsheet`, `models/enums.py` (HistoryAction.RECALL) | `test_ac103_*`, `test_ac104_*` | ✅ |
| UC-50 | `services/recall_dyeing_job_service.py`, controller `recall_dyeing_job` | `test_ac105_*` | ✅ |
| Màn hình 2, 8 | `frontend/features/woven_costing/...` (nút + hộp xác nhận) | test hiển thị trang, kiểm tra trên trình duyệt | ✅ |
| AC-106 hồi quy | - | `test_ac106_*`, `scripts/check.py` | ✅ |

Kết quả: ALL CHECKS PASSED (518), Database is up to date, APP IS HEALTHY. Trình duyệt: nút "Rút lại" và hộp xác nhận hiện đúng ở Màn hình 2 (CS-ABLE-2026-00008) và Màn hình 8 (GC-SONE-2026-00001); bấm "Không", hai phiếu vẫn Chờ duyệt (không ghi gì vào dữ liệu chung).
