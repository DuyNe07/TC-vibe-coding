# Extension 2026-12-09 - woven_costing: 1 OC = 1 costsheet, gom "Lưu OC" + "Chốt đơn", báo cáo doanh thu chọn phiếu chốt đơn + gửi yêu cầu Sales từng dòng + tính lại, dấu * ô bắt buộc, giá mộc mua ngoài luôn hiện + VND / USD

## Thêm / thay đổi
- OC (BR-169, BR-170, sửa UC-24, UC-15, UC-20, UC-21, BR-40): mỗi OC chỉ ở 1 costsheet (khác số) ở mọi trạng thái trừ
  Hủy; các phiên bản cùng costsheet dùng chung OC. Bỏ nút "Chốt đơn": phiếu Đã duyệt bấm "Lưu OC" = chốt đơn (hỏi lại);
  phiếu có OC được duyệt / duyệt tự động -> tự chốt đơn; OC đã chốt ở phiếu khác (dữ liệu cũ) -> dừng ở Đã duyệt + nhắc.
- Danh sách costsheet (BR-176, sửa UC-27): ô lọc "OC trùng" để Sales / SO tự xử lý dữ liệu cũ.
- Báo cáo doanh thu (BR-171, BR-172, BR-173, UC-101, sửa UC-60, UC-65, UC-66, BR-120): chọn costsheet Đã chốt đơn trước,
  rồi Đã duyệt gần nhất, rồi Chờ duyệt; ghi chú "OC có <n> phiếu". Bảng "OC chưa có đơn giá": cột "Sales nhận" từng dòng
  (điền sẵn), gửi nhiều Sales một lần, không gửi trùng yêu cầu đang chờ; Dệt HCM gửi được (4.28 thêm ngành Dệt HCM,
  số YC-DET-…). Báo cáo Nháp: nút "Tính lại báo cáo" dùng dòng file đã lưu + dòng nhắc khi đã có giá mới. 8 cột đ/m
  file ngành giữ nguyên (5a).
- Dấu * ô bắt buộc (BR-174): Màn hình 1 (khung tạo / tải), 2, 8, 10, 11, Yêu cầu báo giá, các trang báo giá TCDN; * ở
  tiêu đề cột bảng; dòng "Ô có dấu * là bắt buộc."; thông báo gộp "Chưa nhập đủ: …" + "Chưa nhập" dưới ô lẻ.
- Giá mộc mua ngoài (BR-175, 4.11 greige_buy_currency, greige_buy_input): luôn hiện ở hàng ô chính khối Thông tin đơn
  (mờ khi không Vải Nhuộm), VND / USD (USD × tỷ giá phiếu, hiện "≈ … VND/m"), cột mới ở Màn hình 1 và F-08.

## Ảnh hưởng tới phần đã có
- AC-24, AC-26 sửa theo BR-169 / BR-170 (bấm "Lưu OC" thay "Chốt đơn"; báo trùng khi lưu). AC-22 vẫn đạt (phiên bản 2
  chỉ đổi OC được duyệt tự động; nay thêm chốt đơn nếu có OC).
- Trạng thái "Đã chốt đơn" giữ nguyên ý nghĩa (không hủy được, BR-36); BR-30 không đổi luồng, chỉ thêm đường tự chốt.
- Phiếu gia công nhuộm: không đổi (OC từng dòng, không thuộc BR-169).
- Báo cáo tháng Đã chốt: không tính lại, không đổi số (BR-124).
- UC-65 "Lưu báo cáo" giữ nguyên; UC-101 là cách lưu lại không cần tải file.
- Email: yêu cầu Sales vẫn E-06; tính lại báo cáo gửi E-12 "cập nhật lần n" như lưu lại báo cáo.

## Dữ liệu đã lưu
- Costsheet: 2 trường mới greige_buy_currency (mặc định "VND"), greige_buy_input (mặc định = greige_buy_price) ->
  migration revision mới nếu bảng lưu theo cột (mặc định cho mọi dòng cũ, không đụng số cũ).
- 4.28: ngành thêm giá trị "Dệt HCM" (dòng cũ giữ nguyên).
- Không tự sửa OC hay trạng thái của costsheet nào đang có; các phiếu trùng OC hiện có được lọc ở Màn hình 1.
- Báo cáo doanh thu Nháp đã lưu: tính lại chỉ khi ngành bấm; Đã chốt không đổi.

## Câu hỏi đã trả lời (2026-12-09)
Vòng 1-3: "ok" toàn bộ đề xuất: 1a (Lưu OC ở Đã duyệt = chốt đơn), 2a sửa (chặn OC trùng ở mọi trạng thái), 3a (duyệt
xong tự chốt), 4a (ưu tiên chốt đơn + ghi chú), 5a (giữ 8 cột đ/m file ngành), 6a + Dệt HCM gửi được, 7a (nhắc + Tính lại
báo cáo), 8a (lọc OC trùng, không tự sửa), 9a + mọi trang có ô nhập, 10a (giá mộc luôn hiện), 11a + chỉ ô giá mộc có
VND / USD.

## Kiểm tra trước khi làm (dữ liệu thử 2026-12-09)
- OC KDV10-SX-EX-1226-7777.2 đang ở CS-ASTY-2026-00007 (Đã chốt đơn), CS-ASTY-2026-00012 (Nháp), CS-TOYO-2026-00014
  (Đã duyệt); KDV10-SX-LO-0726-6564.1 ở CS-CONG39-2026-00002 và 00003 (Nháp) -> dùng cho AC-215.
- Lỗi thấy khi thử: ô Số OC ở phiếu Nháp tự xóa khi rời ô (trang tính lại) -> sửa cùng đợt này vì cùng ô (UC-24).

## Kết quả (2026-12-09)
- Đã làm đủ BR-169..BR-176, UC-101 và sửa ô OC phiếu Nháp; bản đồ ở mục 11 của tài liệu nghiệp vụ.
- Phiếu lưu dạng một tài liệu nên 2 trường giá mộc mới không cần revision cơ sở dữ liệu (phiếu cũ đọc ra VND, số cũ).
- Kiểm tra: `scripts/check.py` ALL CHECKS PASSED (952 test), `scripts/migrate.py status` up to date, `scripts/doctor.py`
  APP IS HEALTHY; test mới `tests/test_oc_20261209.py` (AC-201..AC-208, AC-210, AC-214, AC-215).
- Thử trên trình duyệt (8599): lọc "OC trùng" ra 7 phiếu (gồm CS-ASTY-2026-00007 / 00012, CS-TOYO-2026-00014); khung tạo
  costsheet có dấu * và báo "Chưa nhập đủ: Khách hàng, Mã vải, Số lượng đặt (m)." + "Chưa nhập" dưới ô; phiếu Vải Thành
  Phẩm ô giá mộc mờ "Chỉ dùng khi Vải Nhuộm."; Vải Nhuộm + USD 0,8 -> "≈ 20.640 VND/m" (tỷ giá phiếu 25.800); ô OC phiếu
  Nháp giữ nguyên.
- Sửa trong lúc thử: dấu "Chưa nhập" của khung tạo phiếu còn hiện khi mở phiếu khác -> gắn theo phiếu đang mở.
- Chưa thử trên trình duyệt: bảng "OC chưa có đơn giá" và nút "Tính lại báo cáo" (tháng 11 chưa có báo cáo lưu trên máy
  này; đã kiểm bằng test).
