# so_tasks - Mở rộng 2026-12-24 (lần 2): Thành viên được xem, việc định kỳ hằng tuần

## Yêu cầu
- "phân quyền lại giúp tôi, các tab Việc định kỳ, Tổng quan, Cả team cho tất cả các thành viên đều thấy" -> "đồng ý đề xuất chỉ xem"
- "à thêm cái định kỳ cho tuần nữa nha"

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| BR-37 mới, BR-04, BR-07 sửa | Thành viên xem Cả team, Việc định kỳ, Tổng quan và chi tiết việc; không sửa, không viết ghi chú vào việc ngoài phạm vi BR-07 |
| BR-38 mới, mục 4.6 | Lặp lại hằng tuần theo thứ 2 đến thứ 6 |
| UC-01, 08, 13, 14, 15, 16 sửa | Không có nghiệp vụ mới |
| Screen 4, 5, 7 sửa | Ẩn nút thêm, sửa, tạo việc, xuất Excel với Thành viên |
| AC-52..AC-59 | Mới |

## Ảnh hưởng tới phần đã có
- Bảng việc, Lịch, Dự án của Thành viên giữ nguyên. Cài đặt vẫn chỉ cho Quản lý.
- Quản trị viên cấp thêm Screen 4, 5, 7 cho Thành viên; không cấp vai trò `QUAN_LY`.

## Dữ liệu đã lưu
- `repeat` mặc định Hằng tháng, `due_weekday` trống: khai báo cũ đọc được ngay, không cần chuyển đổi. Việc cũ giữ nguyên.
- Khai báo hằng tuần vẫn lưu một `due_day` hợp lệ để bản app cũ còn đọc được; bản cũ sẽ hiểu nhầm là hằng tháng, nên chỉ khai báo hằng tuần thật sau khi server có bản mới.

## Truy vết
| Mục | Code | Kiểm tra |
|---|---|---|
| BR-37, AC-52..AC-55 | `access_business.py`, `board_business.py`, `team_business.py`, `get_task_service.py`, `team_page.py`, `overview_page.py`, `recurring_page.py`, `task_detail_tabs.py` | `test_team_view_weekly_20261224.py` `test_ac52_*`..`test_ac55_*`; bấm thử với vai nhân viên, trưởng team, người ngoài |
| BR-38, AC-56..AC-59 | `recurring_business.py`, `calendar_business.py`, `recurring_dialog.py` | `test_team_view_weekly_20261224.py` `test_ac56_*`..`test_ac59_*`, `test_br38_*`; bấm thử thêm, sửa |
| Các kiểm tra cũ vẫn đạt, không sửa | quyền xem mới chỉ có khi màn hình gửi `team_view`; mọi lời gọi cũ giữ nguyên | toàn bộ kiểm tra cũ |
