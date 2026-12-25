# so_tasks - Mở rộng 2026-12-25 (lần 3): các bước và tiến trình của việc

## Yêu cầu
- "ghi nhận thông tin tiến trình hoặc cho phép chia nhỏ task đối với task đã được giao/task đã tạo ... tính toán ở excel, check lại với ngành, nhập mẫu, gửi IT update"
- "Làm như hình vẽ: Làm các bước và tiến trình đúng đề xuất, chưa gửi lên gì"

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| 4.9 TaskStep | Bảng mới `xuan2894__so_tasks__task_step` |
| 4.4 `is_auto` | Dòng tự ghi trong Tiến trình |
| BR-42, BR-43 | Mới |
| UC-03, 04, 07, 08 sửa | Bước là một phần của sửa việc: không có UC mới, mỗi UC vẫn một hàm |
| Screen 1, 3, cửa sổ chi tiết | Thanh bước trên thẻ, phần Các bước, phần Tiến trình |
| AC-76..AC-83 | Mới |

## Dữ liệu đã lưu
- Việc và ghi chú cũ giữ nguyên, không chuyển đổi. Một bảng mới, ứng dụng tự tạo khi được phép; nếu server live không cho tự tạo thì IT tạo trước.

## Truy vết
| Mục | Code | Kiểm tra |
|---|---|---|
| BR-42, BR-43, AC-76..AC-83 | `step_business.py`, `update_task_service.py`, `change_status_service.py`, `get_task_service.py`, `task_steps.py`, `task_card.py`, `task_dialogs.py`, `task_detail_tabs.py` | `test_steps_20261225.py` `test_ac76_*`..`test_ac83_*`, `test_br42_*`; bấm thử |
| Các kiểm tra cũ vẫn đạt, không sửa | việc không có bước đi đúng đường cũ | toàn bộ kiểm tra cũ |
