# so_tasks - Mở rộng 2026-12-25 (lần 4): Việc định kỳ theo ngày làm việc thứ mấy của tháng

## Yêu cầu
- 6 việc doanh thu có hạn "ngày làm việc thứ 2, 3, 4, 5 của tháng"; "Để app tự tính ... thêm ngày làm việc thứ mấy; chưa gồm chia giờ".
- Không làm: lặp hằng ngày (2 việc đó thuộc nhóm phát sinh), chia giờ theo ngày.

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| BR-44 mới, mục 4.6 | Cách lặp "Ngày làm việc trong tháng", nhập số 1-20 |
| UC-13, 14, 15 sửa | Không có nghiệp vụ mới |
| Screen 4 sửa | Ô "Lặp lại" có 3 lựa chọn; danh sách ghi "Ngày làm việc thứ 2 hằng tháng" |
| AC-84..AC-88 | Mới |

## Ảnh hưởng tới phần đã có
- BR-19 (Hằng tháng), BR-38 (Hằng tuần) giữ nguyên. Email, bảng việc, lịch không đổi.

## Dữ liệu đã lưu
- Thêm trường `due_working_day`, mặc định trống: khai báo cũ đọc được ngay, không cần chuyển đổi, không có bảng mới.
- Lưu `repeat` = Hằng tháng kèm `due_working_day`, và một `due_day` hợp lệ, để bản app cũ vẫn đọc được danh sách. Màn hình phân biệt bằng `due_working_day`.
- Bản app cũ hiểu là hằng tháng theo `due_day`, nên chỉ khai báo cách mới sau khi server có bản mới.
- Kỳ của việc vẫn là tháng (YYYY-MM): đổi cách lặp không sinh việc trùng trong tháng đã có việc.

## Sau khi server có bản mới
Sửa 6 khai báo trên server: Sợi 2, Đan 2, Dệt 3, Nhuộm TCDN 4, Nhuộm HCM 4, May 5. Cần xong trước 21/01/2027 (ngày khai báo cũ "ngày 5" bắt đầu tạo việc tháng 02/2027 với hạn 05/02).

## Truy vết
| Mục | Code | Kiểm tra |
|---|---|---|
| BR-44, AC-84..AC-87 | `recurring_business.py`, `calendar_business.py`, `recurring_dialog.py`, `recurring_page.py` | `test_working_day_20261225.py`; bấm thử thêm, sửa |
| AC-88, các kiểm tra cũ vẫn đạt, không sửa | - | toàn bộ kiểm tra cũ |
