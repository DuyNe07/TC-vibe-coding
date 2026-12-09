# Extension 2026-12-08 (b) - woven_costing: tải costsheet trống khách, mở + duyệt ngành ngay trên phiếu, "Không duyệt" phiếu gia công, tải phiếu gia công nhuộm từ Excel

## Thêm / thay đổi
- Việc 4 (BR-161, sửa BR-129): file costsheet Excel trống ô Khách hàng (E4), hoặc tên không có / khớp nhiều tên trong
  danh mục -> không còn là lỗi; khung tải hiện ô "Khách hàng" (chọn từ danh mục + "Thêm khách hàng"); "Tạo phiếu nháp"
  chỉ bấm được khi đã chọn khách. Tên trong file không dùng được -> ghi điểm bất thường nhóm "Khách hàng".
- Việc 5 (BR-162, BR-163, UC-100): Màn hình 9 thêm cột "Mở" ở mỗi dòng (mở phiếu ngay trong trang). Màn hình 2 / 8 có
  khung "Duyệt giá ngành <ngành>" (Duyệt / Từ chối + lý do / Quay lại danh sách duyệt) khi người của ngành mở phiếu (hoặc
  dòng gia công) đang chờ ngành mình kiểm, dù mở từ đâu. Duyệt / từ chối xong -> về Màn hình 9 nếu mở từ đó.
- Việc 6 (BR-164): phiếu gia công Chờ duyệt: nút "Không duyệt" cạnh "Duyệt" (người duyệt), hộp hỏi lý do bắt buộc ->
  phiếu Trả lại như UC-43. Khung gập chỉ còn "Hủy phiếu". Costsheet thường giữ nút "Trả lại".
- Việc 7 (F-20, 4.39, UC-97..UC-99, BR-165..BR-168): trang Gia công nhuộm thêm khung "Tải phiếu gia công từ Excel"
  (mẫu "Forrmat NGC Nhuộm TCDN.xlsm", chỉ TCDN): Kiểm tra file -> lỗi hoặc dòng đọc được + bảng so tổng định mức từng
  dòng (lệch > 1% tô màu) -> "Tạo phiếu gia công" (Nháp). Lưu bản ghi 4.39 cùng phiếu để xem lại bảng so sánh.

## Ảnh hưởng tới phần đã có
- BR-129 sửa (khách hàng không còn là lỗi). Các lỗi khác giữ nguyên; AC-134..AC-145 vẫn đạt.
- Màn hình 9: bảng tick Duyệt / Từ chối + "Lưu kết quả kiểm" giữ nguyên; ô "Phiếu" + "Mở phiếu" được thay bằng cột
  "Mở"; ô "Phiếu" còn lại cho "Yêu cầu Sales nhập OC".
- UC-57 / UC-58 không đổi cách lưu (cùng 4.27, cùng email); chỉ thêm chỗ bấm.
- UC-43: trả lại phiếu gia công vẫn là thao tác cũ (cùng trạng thái, lý do, email), chỉ đổi tên nút và chỗ đặt.
- BR-127: file gia công nhuộm tải ở trang Danh sách costsheet vẫn bị từ chối với thông báo cũ (đã chỉ sang trang Gia công
  nhuộm).

## Dữ liệu đã lưu
- Bảng mới 4.39 (phiếu gia công tải từ file) -> migration revision 0008 tạo bảng (không đụng bảng cũ).
- Không đổi trường nào của phiếu, dòng gia công, costsheet, kết quả duyệt ngành.

## Câu hỏi đã trả lời (2026-12-08)
1-7: "ok" toàn bộ đề xuất (1a 2a 3a 4a 5a 6a 7a). Việc 5 thêm: duyệt ngay trên phiếu -> A a (mở ngay trong trang,
khung Duyệt / Từ chối / Quay lại, xong tự về danh sách), B a (hiện khi người của ngành mở phiếu đang chờ ngành mình
kiểm, dù mở từ đâu; phiếu gia công theo đúng dòng đã bấm "Mở").

## Kết quả (2026-12-08)
- check.py: ALL CHECKS PASSED (941 test, 7 test mới trong `test_viec4_7_20261208.py`); migrate: woven_costing 0007 -> 0008,
  up to date; doctor: APP IS HEALTHY.
- Test cũ đổi theo BR-161 (khách hàng không còn là lỗi): AC-135, AC-142; các lỗi khác giữ nguyên.
- Trình duyệt (cổng 8599): trang Gia công nhuộm có khung "Tải phiếu gia công từ Excel"; file mẫu 2 dòng, khách "Khách lạ"
  -> hiện ô Khách hàng, 2 dòng đọc được, bảng so sánh (dòng 1 khớp file 4.860,52 đ/m; dòng 2 file 4.700 -> tô màu), điểm
  bất thường tỷ giá; không bấm tạo để không thêm phiếu thử vào dữ liệu thật. Màn hình 9 ngành Nhuộm TCDN: tick "Mở" ở
  dòng 2 phiếu GC-SONE-2026-00003 -> mở phiếu, khung "Duyệt giá ngành Nhuộm TCDN" chọn sẵn Dòng 2; "Quay lại danh sách
  duyệt" -> về Màn hình 9 (không duyệt để giữ dữ liệu thật).
- Giả định: tính năng đặc biệt của file (BT..BW) nhận tên tự do như phiếu tạo tay TCDN (không có danh sách để so);
  cột số lần xử lý thêm có số mà chưa tick công đoạn -> vẫn thêm công đoạn đó.
