# woven_costing – Mở rộng 2026-12-24: bảng chờ duyệt (bộ lọc, số trung bình, xác nhận GP dưới ngưỡng)

## Yêu cầu
Người dùng: bảng chờ duyệt thêm lọc tên Sales, team, số OC, tên vải; tick một loạt costsheet thì hiện Avg FOB, COGS, GP, OP
của nhóm; duyệt hàng loạt và duyệt từng phiếu đều kiểm GP, có phiếu dưới ngưỡng thì hiện bảng cảnh báo để người duyệt bấm
xác nhận, app ghi nhận lại.

## Câu hỏi đã chốt
1a trung bình theo số mét. 2a FOB = giá bán chưa VAT trên phiếu, giữ nguyên mọi loại giá. 3c chỉ USD/m.
4a ai có quyền duyệt thì xác nhận được. 5a lý do không bắt buộc. 6a áp dụng cả phiếu gia công nhuộm.

## Thêm / sửa trong tài liệu
- Mới: 4.19a, UC-109, UC-110, BR-218..BR-221, AC-285..AC-292.
- Sửa: UC-47, UC-48, Màn hình 2, 3, 8.

## Ảnh hưởng tới cái đang có
- Ngưỡng, cách tính giá, quyền duyệt, email, duyệt tự động: không đổi.
- Phiếu GP đạt ngưỡng: duyệt như cũ. Phiếu dưới ngưỡng: thêm cửa sổ cảnh báo.
- Test cũ gọi duyệt không kèm thông tin đã cảnh báo vẫn phải chạy: thông tin này mặc định trống = cách gọi cũ; các màn hình
  luôn gửi danh sách phiếu đã được cảnh báo.

## Dữ liệu
- Costsheet và phiếu gia công thêm 1 phần ghi nhận (mặc định trống). Dữ liệu cũ giữ nguyên, không cần chuyển đổi.
- Lịch sử costsheet dùng ô ghi chú đang có.

## Nhánh
- Nhánh mới từ `origin/dev`, tách khỏi phần việc `so_tasks` đang làm dở trong cùng thư mục (không đụng tệp của phần đó).

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| BR-218 | `approval_table_business.py`, `filter_approvals_service.py`, `components/approval_table.py` | ac285, ac291 |
| BR-219 | `approval_table_business.py`, `average_approvals_service.py`, `components/approval_table.py` | ac286, ac287, ac291 |
| BR-220 | `approval_business.py` (`GpConfirmedRule`), 4 service duyệt, `low_gp_dialog` | ac288, ac289, ac290, ac291 |
| BR-221 | `approval_business.py` (`confirm_low_gp`), `confirmation_line` | ac288, ac289, ac291 |
| hồi quy: các test cũ | – | ac292, `scripts/check.py` |
