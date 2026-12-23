# woven_costing – Mở rộng 2026-12-22 (d): báo cáo doanh thu ngành – đợt 2 Dệt HCM

## Yêu cầu
Người dùng: "làm báo cáo doanh thu Dệt đi" (làm lần lượt từng ngành theo file mẫu, Prompt 05). Đợt 1 (Nhuộm TCDN) xong
ngày 2026-12-21. File mẫu: `D:\Vibe Coding\Woven-fabric\Format\BCDT Ngành Dệt HCM -T.10.2026.xlsx`.

## So file mẫu Dệt HCM T10/2026 với app
- Sheet `Details_T  .25`: 75 dòng. 59 "Hàng CTY" (OC KDV10-…), 14 "Hàng NGC" (OC TND10-GC-…: gia công dệt), 2 "NGC se"
  (không OC, kg, ví dụ "GC se sợi OE10/2-200T/M" 7.467,2 kg, Tổng 10.611,8 đ/kg, Giá vốn 11.200 đ/kg).
- Cột: STT, Loại hàng, Số PO, Mặt hàng, Quy trình ("Se - Mắc - Cone - Dệt - Kiểm", "Hồ - Dệt - Kiểm"…), Khách hàng,
  Sản lượng, ĐVT (mét / kg), Chi phí sản xuất (8 khoản + Tổng), Tổng doanh thu (8 khoản + Tổng), AA Chênh lệch GC =
  (AB − Q) × G, AB Giá vốn (giá nhận gia công). Không có Nhuộm?, Nguyên liệu, Cấp màu, GC?, không có USD.
- Sheet BCDT_SO: Sản lượng dệt (mét, trừ dòng kg), Sản lượng GC công đoạn (kg), GP Amount, Tổng doanh thu = tổng 8 khoản
  (không cộng GP), 7 khoản.
- App (đợt 1, phần chung): Loại hàng "Hàng CTY" / "Hàng GC"; đơn giá Dệt = Se + Dệt (đ/m mộc); không đọc dòng không có OC;
  không so quy trình Dệt; file Excel dùng bố cục Nhuộm. Đơn giá app sát mẫu (EF27920021: app 9.739 / mẫu 9.684 đ/m;
  EF15690111: 9.005 / 9.243). Máy này chưa có costsheet mang đúng OC tháng 10.

## Câu hỏi đã chốt ("Theo đề xuất")
1a. "Hàng GC" -> "Hàng NGC".
2a. Dòng "NGC se" lấy từ file sản lượng: kg, 8 cột đ/kg, thêm cột "Giá nhận GC"; app tự tính chênh lệch.
3a. Tổng doanh thu cộng chênh lệch gia công như Nhuộm TCDN.
4a. Tách Sản lượng dệt (m) / Sản lượng GC công đoạn (kg), thêm cột ĐVT.
5a. Chỗ lệch như màn hình Duyệt giá ngành Dệt (BR-126); file trống Quy trình -> app ghi quy trình ngắn.
6a. File Excel đúng bố cục mẫu Dệt (bỏ 4 cột nhuộm, thêm ĐVT, Giá nhận GC; cột của app để cuối).
7a. Giữ USD theo tỷ giá báo cáo ngành của năm (24.200).

## Thêm / sửa trong tài liệu
- Mới: BR-212 (loại hàng Dệt), BR-213 (NGC se), BR-214 (ĐVT, sản lượng tổng), BR-215 (chỗ lệch, quy trình ngắn),
  BR-216 (Excel Dệt); AC-276..AC-283.
- Sửa: 4.30a (ĐVT, Giá nhận GC), F-13 (dòng NGC se, cột Giá nhận GC), F-14, UC-65, UC-66, UC-68, BR-121, BR-198, BR-199
  (ghi chú), Màn hình 11.

## Ảnh hưởng tới cái đang có
- Báo cáo Nhuộm HCM / Nhuộm TCDN: không đổi (1 ô Sản lượng, cột Nhuộm?, GC?, Excel bố cục BR-201); chỉ thêm ĐVT "mét".
  Dòng NGC se trong file bị bỏ qua như dòng không OC trước đây (AC-279, AC-283).
- Báo cáo Dệt đã chốt: giữ nguyên chữ và số (BR-124). Báo cáo Dệt Nháp: đổi khi "Tính lại báo cáo"; dòng NGC se chỉ có
  khi tải lại file (file cũ đã lưu không giữ dòng không OC).
- Bản kế hoạch đã lưu: giữ nguyên số (BR-203).
- Duyệt giá ngành Dệt (Màn hình 9 / 10), costsheet, tính giá: không đổi.

## Dữ liệu
- Dòng báo cáo lưu cùng báo cáo: thêm ĐVT (mặc định "mét") và Giá nhận GC (mặc định trống) – giá trị mặc định, không
  cần đổi dữ liệu cũ, không cần bảng mới.

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| BR-212 | `revenue_report_business.kind` | ac276 |
| BR-213, F-13 | `file_readers.VolumeFileReaderBuilder`, `revenue_report_business.ngc_se_line` | ac277, ac278, ac279 |
| BR-214 | `revenue_report_business.totals / compare_totals`, `revenue_report_page._totals` | ac280 |
| BR-215 | `revenue_report_business.short_process / weaving_gaps` | ac281 |
| BR-216, F-14 | `revenue_builders.RevenueExcelBuilder` (WEAVING_LEFT / RIGHT, BCDT_SO) | ac282 |
| hồi quy báo cáo Nhuộm | `revenue_report_business.lines` (bỏ NGC se) | ac283 |
| hồi quy: các test cũ | – | `scripts/check.py`: ALL CHECKS PASSED (test cũ không sửa) |
