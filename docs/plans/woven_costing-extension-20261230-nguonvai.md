# woven_costing – Mở rộng 2026-12-30: chọn nguồn mã vải WFX / Peace

## Yêu cầu
Sales chọn nguồn thông số mã vải là WFX hoặc Peace, để sẵn WFX. Mã nào WFX không có thì tự lấy Peace và hiện rõ. Lưu riêng cả hai
nguồn, đổi nguồn thì tính lại giá, phiếu đã gửi duyệt hoặc đã duyệt giữ nguyên.

## Câu hỏi đã chốt
- 1a: WFX có mã nhưng thiếu số -> dùng trọn bộ Peace, ghi rõ thiếu ô nào.
- 2a: phiếu Nháp / Trả lại đang có giữ nguồn đang dùng.
- 3a: sao chép, phiên bản mới giữ nguồn của phiếu gốc.
- 4a: tải từ Excel để sẵn WFX, đổi sau trên phiếu.
- 5a: đổi nguồn phải xem so sánh và giá trước / sau rồi xác nhận, có ghi lịch sử.

## Số liệu tham khảo (file mẫu 20/11/2026)
- Peace 2.741 mã, WFX 379 mã, có ở cả hai 291 mã; 173 mã khác thông số chính, 195 mã khác sợi.
- WFX thiếu số chính mà Peace có mã đó: 59 mã (có mã WFX ghi 0 hoặc 1).

## Thêm / sửa trong tài liệu
- Mới: 4.1a, UC-114, BR-230..BR-234, AC-314..AC-324.
- Sửa: 4.11, BR-01, BR-126, BR-129, UC-01, UC-03, UC-04, UC-15, UC-16, Màn hình 2, Màn hình 4.

## Ảnh hưởng tới cái đang có
- Phiếu lập mới: mã có ở cả hai nguồn nay dùng WFX (trước là Peace) nên giá có thể khác phiếu cũ cùng mã.
- Phiếu đang có: không tự đổi nguồn. Phiếu Chờ duyệt trở đi giữ nguyên thông số và giá.
- BR-129 từ chối file khi sợi khác mã vải: phải so với cả hai nguồn (BR-234), nếu không nhiều file Excel sẽ không tải được.
- BR-126 (b): chỗ lệch của ngành Dệt phải so đúng nguồn phiếu đang dùng.

## Dữ liệu
- Revision 0013: thêm bảng thông số theo nguồn, để trống. Mã chưa có dòng riêng thì dòng cũ được đọc như dữ liệu của nguồn đang ghi
  (thay cho chép sẵn: bản đang chạy lúc nâng cấp có sửa mã vải thì số mới vẫn được dùng); dòng riêng được ghi khi tải file hoặc sửa mã.
  Bảng mã vải cũ giữ nguyên và vẫn được cập nhật, để bản đang chạy đọc và ghi được trong lúc nâng cấp.
- Phiếu cũ không có trường nguồn: lấy nguồn trong bản chụp của phiếu.
- Sau khi lên bản dùng thử và bản chính thức: SO tải lại đủ 4 file ở từng nơi.

## Thứ tự làm
1. models: thông số theo nguồn, trường nguồn trên phiếu; migration.
2. business: tải file theo nguồn, chọn nguồn, đổi nguồn, tải Excel, chỗ lệch ngành Dệt.
3. repositories, dto, services (đổi nguồn: xem trước và xác nhận; dấu của form khi hai người cùng mở), controller.
4. Màn hình 2 (ô chọn, nhãn, dải vàng, cửa sổ so sánh), Màn hình 4 (hai nguồn cạnh nhau), chữ tiếng Anh.
5. Kiểm tra: test mới cho AC-314..AC-324, toàn bộ test cũ không sửa, thử trên màn hình với dữ liệu trên máy.

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| 4.1a, BR-230 | `fabric_import_business.py`, `models/fabric_source.py`, migration 0013 | AC-314: `tests/test_fabric_source_20261230.py` |
| BR-231 | `fabric_source_business.py::choose`, `costsheet_business.py::use_fabric` | AC-315, AC-316, AC-317: `tests/test_fabric_source_20261230.py` |
| UC-114, BR-232 | `compare_fabric_source_service.py`, `change_fabric_source_service.py` | AC-318, AC-319: `tests/test_fabric_source_20261230.py` |
| BR-233 | `costsheet_business.py::refresh_fabric` | AC-320, AC-321: `tests/test_fabric_source_20261230.py` |
| BR-234, BR-129 | `costsheet_import_business.py::source_for` | AC-322: `tests/test_fabric_source_20261230.py` |
| BR-126 | `department_data.py`, `department_review_business.py` | AC-323: `tests/test_fabric_source_20261230.py` |
| hồi quy: các test cũ | - | AC-324 và toàn bộ test cũ |
