# Extension 2026-12-08 - woven_costing: thanh lý B/C mới + thuế (%) từng dòng sợi

Nguồn: email sales (Juney) về lỗi file CBD; file Excel đã sửa `Tinh Gia Det - TCDN / HCM (Official) 2026 12 08.xlsm`
(ô E15, cột N "Thuế (%)", M21:M38). Người dùng trả lời "ok" cho cả 6 câu (đều chọn a).

## Thêm / thay đổi
- **BR-27 sửa (thanh lý B/C):** chỉ trừ vải B/C bán được thật.
  - Hình thức bán ≠ Vải Nhuộm: Thanh lý B/C = (Số mét mộc × %B/C mộc + (Số mét TP cần − order_meters)) × bc_fabric_price.
  - Vải Nhuộm: Thanh lý B/C = (Số mét TP cần − order_meters) × bc_fabric_price (không có mộc B/C).
  - Mộc: ra số y như cũ (Số mét mộc × %B/C mộc = Số mét mộc − order_meters vì không có tiêu hao nhuộm / độ co).
  - Gia công dệt / Gia công nhuộm: vẫn = 0 (BR-89, BR-90).
  - Giá thanh lý mộc B/C dùng chung bc_fabric_price (câu 2a).
- **BR-160 mới (thuế sợi):** mỗi dòng sợi có tax_rate (0 ≤ x < 1, trống = 0) do Sales nhập.
  Thành tiền = Lượng sợi × price_vnd × (1 + tax_rate) − Kg mộc × ratio × waste_rate × yarn_waste_price.
  Tiền thuế dòng = Lượng sợi × price_vnd × tax_rate. Sợi cặn không nhân thuế.
- **BR-19 sửa:** thành tiền dòng sợi theo BR-160.
- **BR-128 (b) sửa:** khi tải file F-15, đọc thêm cột N "Thuế (%)" của từng dòng sợi (cả mẫu TCDN và HCM). Ô trống / file
  mẫu cũ không có cột thuế -> 0%.
- Màn hình 2: thẻ Sợi thêm cột "Thuế (%)" (sửa được) và "Tiền thuế (đ)" (chỉ xem); Chuỗi nhu cầu dòng Chi phí Sợi ghi
  "trong đó thuế …" khi có thuế; dòng Thanh lý B/C ghi số mét B/C bán được (mộc B/C + TP B/C).

## Ảnh hưởng tới phần đã có
- BR-19, BR-27, BR-128 sửa; BR-160 mới. UC-15, UC-16, UC-19, UC-23, UC-69, UC-70 dùng thêm BR-160 (không đổi luồng).
- Bảng so sánh Excel – App (BR-130) "Sợi + tiêu hao": tiền sợi app đã gồm thuế nên khớp với file mới; không đổi công thức.
- AC mới AC-181..AC-188. AC-15, AC-57, AC-62, các AC tải Excel cũ (file mẫu 2026 07 01) phải vẫn đạt.
- Bộ tham số đang dùng (25/11/2026) có bc_fabric_price = 0 -> phiếu mới hôm nay chưa đổi số vì B/C; chỉ đổi khi giá
  thanh lý > 0 (sales sửa / file Excel có L43).
- Mã nguồn dự kiến: `models/costsheet_input.py` (YarnLine.tax_rate mặc định 0), kết quả dòng sợi (tiền thuế),
  `business/yarn_cost_business.py`, `business/pricing_business.py` (bc_liquidation), `business/costing_business.py`,
  `builders/demand_chain_builder.py`, `business/costsheet_import_business.py` (cột N), dto, `components/costsheet_tabs.py`.

## Dữ liệu đã lưu
- Trường mới tax_rate mặc định 0 cho mọi dòng sợi cũ (đọc thiếu trường -> 0); không xóa, không đổi dòng nào.
- BR-39: phiếu Chờ duyệt / Đã duyệt / Đã chốt đơn / Hủy / Đã thay thế giữ số đã lưu. Phiếu Nháp / Trả lại tính theo
  cách mới ở lần tính tiếp theo (thuế = 0 nên chỉ khác khi có giá thanh lý B/C > 0).
- Nếu dữ liệu phiếu lưu dạng có cấu trúc cố định cần thêm cột: thêm migration với mặc định 0.

## Câu hỏi đã trả lời (2026-12-08, "ok" = toàn bộ a)
1. Công thức B/C mới như file Excel; Vải Nhuộm chỉ trừ TP B/C.
2. Giá thanh lý mộc B/C dùng chung giá TP B/C.
3. Phiếu đã duyệt / khóa giữ số; Nháp / Trả lại tính lại khi lưu; thuế dòng cũ = 0%.
4. Thuế do Sales nhập, 0% đến dưới 100%, trống = 0%; tính trên toàn bộ kg sợi phải mua; sợi cặn không nhân thuế.
5. Thẻ Sợi thêm cột Thuế (%) + Tiền thuế (đ); Chuỗi nhu cầu ghi "trong đó thuế …".
6. Tải Excel đọc cột N cả TCDN và HCM; file cũ -> 0%; so sánh Sợi + tiêu hao gồm thuế.

## Đã làm (2026-12-08)
- BR-27: `PricingBusiness.bc_meters` = mộc m x %B/C mộc (Vải Nhuộm = 0) + (TP cần - đơn); `bc_liquidation` = mét x giá
  TP B/C; gia công = 0. Kết quả lưu thêm `bc_meters` (phiếu cũ không có -> Chuỗi nhu cầu dùng cách tính cũ để hiển thị).
- BR-160: `YarnLine.tax_rate` (mặc định 0); thành tiền sợi = kg x giá x (1 + thuế) - sợi cặn x giá thanh lý;
  `tax_amount` từng dòng, `yarn_tax_total`; gia công dệt = 0. Kiểm tra 0 <= thuế < 100% khi tính / lưu.
- Tải Excel: đọc ô N21:N38 (file 2026 12 08); trống -> 0; sai -> "Ô N<dòng>: thuế (%) của sợi <tên> phải từ 0 đến dưới 100.".
- Màn hình 2 thẻ Sợi: cột "Thuế (%)" (sửa được) và "Tiền thuế (đ)"; khung xem trước khi tải file có cột "Thuế %".
- Kiểm tra AC-09 (4 file thật): số trong file làm bằng Excel 2026 07 01 (công thức B/C cũ). Giữ 2 phép thử: (1) đặt lại
  công thức B/C cũ -> vẫn khớp đúng số trong file (mọi phần khác không đổi); (2) công thức mới -> số mới
  (EM3579 không đổi; TM01510696 GP 14,61 / OP 6,00; EF3532 18,62 / 10,40; EM04150201 20,79 / 12,80).
- Không thêm bảng / migration (trường mới có mặc định). check.py ALL CHECKS PASSED (934 test), migrate status: up to date.
