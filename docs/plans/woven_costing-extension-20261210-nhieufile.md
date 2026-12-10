# Extension 2026-12-10 - woven_costing: tải nhiều file costsheet Excel một lần (tối đa 30 file)

## Thêm / thay đổi
- Màn hình 1, khung "Tải costsheet từ Excel" nhận **1–30 file** F-15 một lần (BR-183, sửa BR-127 "Mỗi lần 1 file").
- UC-103 "Kiểm tra nhiều file costsheet": mỗi file kiểm riêng như UC-69 (BR-127..BR-131, BR-160, BR-161); bảng kết quả
  một dòng / file với trạng thái ✅ / ⚠️ / ⛔ (BR-184), Loại giá app tự nhận từ ô F&I của file (trống / 0 -> FOB, > 0 -> CIF) và Sales đổi được từng dòng (BR-185; tải 1 file: ô Loại giá điền sẵn), file trùng
  báo ⚠️ (BR-186).
- UC-104 "Tạo các costsheet nháp từ nhiều file": tạo phiếu cho các dòng được tích và hợp lệ, file lỗi bỏ qua (BR-187);
  bảng kết quả + tải Excel kết quả F-21 (mới).
- Chọn đúng 1 file: chạy y như UC-69 / UC-70 hiện nay (tạo xong mở phiếu).

## Ảnh hưởng tới phần đã có
- UC-70, UC-71, BR-128..BR-131, BR-160, BR-161 giữ nguyên, áp dụng cho từng file của đợt. UC-69 chỉ đổi: ô Loại giá
  điền sẵn theo ô F&I của file (BR-185), Sales vẫn đổi được.
- BR-127 chỉ đổi câu "Mỗi lần 1 file" thành 1–30 file.
- Phiếu tạo từ đợt nhiều file là costsheet Nháp v1 bình thường, có phần "So sánh với file Excel" (4.31) như tải 1 file.
- Không gửi email (phiếu Nháp không gửi email, như hiện nay).
- Phiếu gia công nhuộm (F-20, UC-97, UC-98) vẫn tải từng file.

## Dữ liệu đã lưu
- Không thêm bảng / trường mới: mỗi phiếu tạo ra có bản ghi 4.31 như hiện nay (tên file, người tải, ngày tải, loại giá,
  bảng so sánh). Kiểm "file đã tạo phiếu" dùng tên file trong 4.31 của phiếu chưa Hủy.
- Không đổi dữ liệu cũ, không cần revision cơ sở dữ liệu.

## Câu hỏi đã trả lời (2026-12-10)
- Chọn Cách 1 (tải nhiều file mẫu đang dùng), tối đa 30 file mỗi lần (đã thử 8 file thật: ~3 MB, 0,5–1 giây / file).
- Vòng 1 (7 câu): 2a 3a 4a 5a 6a 7a; câu 1 người dùng sửa: "loại giá bạn tự check đi, nếu trống F&I thì là FOB thôi, cái này bạn cứ hiển thị ra, xong rồi cho sales chọn lại nếu sai".

## Kiểm tra trước khi làm
- File thật dùng để thử: `Format/EF2551 TEST ROLL- TCDN (Official) 2026 07 01.xlsm` (trống khách hàng),
  `Format/File kết quả/DT T10/HCM/*.xlsm` (EM2204, TS3543 đọc được; `TS18500014.xlsm` mẫu 2023 -> ⛔),
  `Format/File kết quả/DT T10/TCDN/*.xlsm`.

## Kết quả (2026-12-10)
- Đã làm UC-103, UC-104, BR-183..BR-187, F-21, BR-185 cho cả tải 1 file; bản đồ ở mục 11 của tài liệu nghiệp vụ.
- Không thêm bảng, không cần revision cơ sở dữ liệu (mỗi phiếu vẫn có bản ghi 4.31 như tải 1 file).
- Kiểm tra: `scripts/check.py` ALL CHECKS PASSED (971 test, 9 test mới `test_batch_import_20261210.py`: AC-227..AC-234),
  `scripts/doctor.py` APP IS HEALTHY.
- Thử trên trình duyệt (bản không gửi email 8601) với 3 file thật: EF2551 ⚠️ "Cần chọn khách hàng", EM2204 ✅,
  TS18500014 ⛔ "Lỗi: File dùng mẫu tính giá cũ…"; chọn khách hàng ở dòng 1, tích, "Tạo các phiếu nháp" -> hỏi lại
  "Tạo 2 costsheet nháp từ 2 file đã tích?" -> "Đã tạo 2 costsheet nháp từ 2 file.", bảng kết quả 3 dòng, mở được phiếu
  CS-ABLE-2026-00017 (Nháp). Tải 1 file vẫn như cũ, ô Loại giá tự điền FOB theo file.
- Sửa trong lúc thử: cột Tên file quá rộng che các cột khác -> thu hẹp; đưa Khách hàng, Loại giá lên ngay sau Trạng thái.
