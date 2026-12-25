# so_tasks - Mở rộng 2026-12-25 (lần 2): giao một việc cho nhiều người

## Yêu cầu
- "task ở dự án cần có thêm phần giao việc cho nhiều người" -> "giao nhiều người theo cách 1" (một việc chung)

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| 4.3 `co_workers` | Danh sách mã thành viên, mặc định trống |
| BR-41 mới | Quyền và cách tính của người cùng làm |
| UC-01, 02, 03, 04, 05, 09, 12, 16, 17, 18, 20 | Việc tính theo nhóm người; không có nghiệp vụ mới |
| Screen 1, 2, 3, 5, 7 | Hiện đủ tên; cửa sổ việc và bảng kế hoạch có Người cùng làm |
| AC-68..AC-75 | Mới |

## Dữ liệu đã lưu
- `co_workers` trống với mọi việc cũ, không cần chuyển đổi, không có bảng mới.
- Bản cũ đọc được nhưng khi lưu lại sẽ mất người cùng làm: chỉ dùng thật sau khi server có bản mới.

## Truy vết
| Mục | Code | Kiểm tra |
|---|---|---|
| BR-41, AC-68..AC-75 | `entities.py`, `task_rules.py`, `task_edit_business.py`, `access_business.py`, `board_business.py`, `week_business.py`, `overview_business.py`, `mail_business.py`, `team_business.py`, `task_fields.py`, `project_blocks.py`, `board.py`, `week_grid.py` | `test_co_workers_20261225.py` `test_ac68_*`..`test_ac75_*`, `test_br41_*`; bấm thử |
| Các kiểm tra cũ vẫn đạt, không sửa | lời gọi cũ không gửi `co_worker_ids` giữ nguyên người cùng làm | toàn bộ kiểm tra cũ |
