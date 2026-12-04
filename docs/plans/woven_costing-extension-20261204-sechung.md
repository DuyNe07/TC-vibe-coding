# Extension 2026-12-04 - woven_costing: sợi ngang se chung nhiều sợi

## Thêm / thay đổi
- BR-159 (mới): trong sợi Ngang tick Se, từ 2 dòng trở lên mỗi dòng dùng trọn 1 sợi (tỷ lệ trong dòng 100%), cùng chi số
  1 phần chưa có "/k" (không phải carbon / spandex), cùng độ săn, tỷ lệ chênh dưới 10% -> se chung:
  - 1 dòng Se Ngang chi số "<chi số>/n" (n = số dòng), SL = tổng; carbon đi kèm -> "75D/2 + CB";
  - cone dùng đúng chi số đó (BR-100 b sửa);
  - nhắc không chặn ở đầu thẻ Ngành Dệt khi app gộp;
  - tên đã có "/k", cùng độ săn, tỷ lệ gần bằng nhau -> giữ như cũ + nhắc "Kiểm tra se chung…".
- Sợi Dọc, sợi chia 2 dòng 50% (TC 45/2, AC 24/2), tỷ lệ chênh từ 10%: không đổi.

## Ảnh hưởng tới phần đã có
- BR-86 sửa (dẫn sang BR-159), BR-100 b sửa. Màn hình 2 thẻ Ngành Dệt: thêm dòng nhắc, không thêm ô / nút.
- AC-85 sửa ví dụ EF15690111 ("75D" -> "75D/2"). AC mới AC-174..AC-180. AC-57, AC-62, AC-84, AC-86..AC-88, AC-141
  phải vẫn đạt.
- Mã nguồn dự kiến: gợi ý dòng Se (`business/hint_business.py`), cone (`business/cone_business.py`), một bài kiểm tra
  mới trong thư mục kiểm tra của tính năng; không thêm bảng, không cần cập nhật dữ liệu.

## Dữ liệu đã lưu
- Phiếu Chờ duyệt / Đã duyệt / Hủy giữ số đã lưu (BR-39). Dòng Se / cone sales đã sửa giữ nguyên. Phiếu Nháp / Trả lại
  còn dòng gợi ý cập nhật ở lần tính tiếp theo. Không xóa dòng nào.
- Sau khi sửa: tạo phiên bản 2 của CS-TOYO-2026-00013 (Se "75D/2", cone "75D/2", giá vốn khoảng 57.602 đ/m) và gửi duyệt.

## Câu hỏi đã trả lời (2026-12-04)
1. "Gần bằng nhau" = tỷ lệ chênh dưới 10% (1a).
2. Chỉ sợi ngang (2a).
3. Tên đã có "/2", tỷ lệ bằng nhau: giữ như cũ + nhắc kiểm tra (3a).
4. Sau khi sửa, AI tạo phiên bản 2 của CS-TOYO-2026-00013 và gửi duyệt (4a).
5. Hai sợi cùng tên (EY 150D hai dòng) -> "150D/2"; sợi chia 2 dòng 50% là 1 sợi, không đổi.
- 2026-12-04 Mở rộng sợi ngang se chung (BR-159): xong; thử phiên bản 2 CS-TOYO-2026-00013 phát hiện dòng Se gợi ý trùng với dòng sales đã sửa -> sửa (không tạo thêm); tên sợi mã vải có /k -> chỉ nhắc; sợi ghép có dấu + -> không tính. check.py 909 đạt, doctor khỏe.
