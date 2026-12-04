# Mở rộng 2026-12-03 – Đợt 2: báo giá ngành Nhuộm TCDN

## Thêm / thay đổi
- Bảng đơn giá hóa chất (SO tải, có ngày hiệu lực, cột Loại tiền) – 4.32, F-16, UC-72..UC-74, BR-132, Màn hình 12.
- Báo giá hóa chất Coating (nhiều lớp keo) / Santa / Bonding / Tính năng đặc biệt; tải 1 lần từ file đang dùng, giữ mã CT /
  SA / BD / DB; lập, sửa (phiên bản), gửi duyệt, trưởng ngành duyệt, tính lại theo giá mới, phiếu "Báo giá cho Sales" –
  4.33, F-17, F-18, UC-75..UC-81, BR-133..BR-139, BR-146, Màn hình 13.
- Báo giá từng mặt hàng (cả quy trình nhuộm) tính theo đơn giá phút × thời gian, tiêu hao / co như costsheet – 4.5.14, 4.34,
  F-19, UC-82..UC-84, BR-140, BR-141, Màn hình 14.
- Nối vào Sales: chọn giá hóa chất (UC-85, BR-142), chọn báo giá mặt hàng làm chi phí phát sinh / báo giá riêng (UC-86,
  BR-143), yêu cầu báo giá (4.35, UC-87..UC-89, BR-144, Màn hình 15, Việc chờ tôi).
- Quyền: 3 vai trò mới `TCDN_BAO_GIA_HC`, `TCDN_BAO_GIA_QT`, `TRUONG_NGANH_TCDN` (BR-145).

## Ảnh hưởng tới phần đang có
- BR-25 (nhuộm TCDN) không đổi công thức: giá hóa chất của công đoạn / tính năng vẫn là số trên dòng; chỉ thêm cách điền số
  đó (chọn mã). Chi phí phát sinh (BR-25 f) và báo giá riêng của phiếu gia công (BR-93) không đổi cách tính.
- Gửi duyệt costsheet / phiếu gia công thêm 1 điều kiện: không còn yêu cầu báo giá đang chờ (BR-144).
- F-05 thêm sheet `NhuomTCDN_DonGiaPhut`; file 13 sheet cũ vẫn nhận.
- Việc chờ tôi thêm 3 nhóm; menu thêm nhóm "Báo giá TCDN" và mục "Đơn giá hóa chất" trong nhóm Phòng SO.

## Dữ liệu đã lưu
- Bảng mới: đơn giá hóa chất, báo giá hóa chất (+ lớp keo), báo giá từng mặt hàng, yêu cầu báo giá, cặp mã vải – tên SY.
- Costsheet / phiếu gia công: trường mới (quote_code, quote_price, quote_date, quote_change_reason, item_quote_no,
  quote_request_nos) mặc định trống -> phiếu cũ đọc như gõ tay, số không đổi.
- Bộ định mức đã lưu: thiếu bảng 4.5.14 -> dùng giá trị ban đầu (sheet "Dinh muc" của file báo giá từng mặt hàng).

## Câu hỏi đã trả lời
- Vòng 1 + vòng 2: "ok" toàn bộ đề xuất; báo giá hóa chất là phần riêng nối với báo giá từng mặt hàng và costsheet.
- Bảng đơn giá hóa chất: SO tải (không phải ngành).
- Công thức: đã đối chiếu file Excel. 1a tính đủ mọi hóa chất (file sót NEOSEED NR-8800, JS-177T ở CT-306, CT-385,
  CT-390); 2a Santa thiếu số yard = "Chưa đủ toa"; 3a khổ Bonding mặc định 60 inch; 4a tiêu hao / co như costsheet; 5a đơn
  giá phút trong bộ định mức, nạp sẵn bản đang dùng; 6a < 500 = USD, file mẫu có cột Loại tiền tự điền.
- Người dùng xác nhận: các dòng liền nhau bỏ trống tên SY của trang Coating là các loại keo (lớp) của cùng mã, giá tổng ở
  cột BZ = cộng các dòng.

## Kiểm tra trên app và các lỗi đã sửa (2026-12-03)
- Nút "Lưu" bảng đơn giá bị mờ sau "Kiểm tra": giữ kết quả kiểm tra theo file + ngày + tỷ giá.
- 107 khách hàng không khớp: nhận "Tất cả khách hàng" và ô giữ nguyên tên.
- WP20 lệch giá: hỗn hợp luôn tính từ các thành phần (đè dòng cùng tên trong bảng giá).
- Bonding chỉ có g/m keo: đọc ngược bằng R / 1,524.
- Mã CT-325 lặp 2 lần trong file làm lệch các mã sau: giữ chỗ các mã đã có + mã trong file; 734 dòng thử bị lệch đã gắn cờ
  xoá (khôi phục được) và tải lại; kiểm CT-390 = 8.724,07.
- Báo giá chưa lưu vẫn hiện nút xuất / sao chép: chỉ hiện khi đã có số.
- Ghi chú cho người phụ trách khung sườn: 1 lần lưu nhiều dòng cùng lúc bị thiếu 15 dòng; phần tải file đã kiểm lại sau
  khi lưu và ghi bù các dòng thiếu.
- Kiểm trên trình duyệt: khung "Giá từ báo giá ngành TCDN" ở thẻ Nhuộm, cửa sổ Chọn giá / Yêu cầu báo giá (không gửi),
  trang Báo giá từng mặt hàng, Yêu cầu báo giá. check.py: ALL CHECKS PASSED (841); doctor.py: APP IS HEALTHY.
