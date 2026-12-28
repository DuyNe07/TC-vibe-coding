# so_tasks - Mở rộng 2026-12-25 (lần 5): giờ bắt đầu, xếp lịch từng bước, trùng giờ

## Yêu cầu
- "tính ra cái này chưa có giờ kế hoạch"; "đúng kèm chia giờ và sắp xếp công việc như vậy, xong đổi lịch thì đổi ngày và giờ, nếu đổi giờ trong cùng ngày mà trùng thì báo và cho điều chỉnh lại các việc bị ảnh hưởng".
- "mấy việc định kỳ của Nhi ... chỉ là deadline thôi, thực tế cô ấy phải chia nó ra làm nhiều bước, thuộc nhiều ngày làm".
- "8:00-17:00, đồng ý, làm theo docs/prompt/05-extend-feature.md" (nghỉ trưa 12:00-13:00 theo lựa chọn đã hiện).
- Không làm: nhắc trước giờ họp, đọc lịch email, bước của việc định kỳ nằm ở tháng trước, cột giờ trong bảng kế hoạch dự án và file Excel.

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| 4.3, 4.5, 4.6, 4.9 | Trường mới, đều có mặc định trống |
| BR-45..BR-49 | Mới: giờ, bước có ngày, trùng giờ, dời lịch, việc định kỳ có bước |
| BR-23, BR-42 sửa | Tải và Lịch tính theo bước đã xếp ngày |
| UC-01, 02, 03, 05, 06, 08, 09, 10, 12-18 sửa | Không có nghiệp vụ mới, mỗi UC vẫn một hàm |
| Screen 1, 2, 4, cửa sổ chi tiết | Ô giờ, bảng bước, cửa sổ Dời lịch, dấu Trùng giờ |
| AC-89..AC-103 | Mới; AC-103 giữ cách cũ |

## Ảnh hưởng tới phần đã có
- Việc không có giờ và không có bước xếp ngày: mọi màn hình, số liệu và email như trước.
- Số lần dời chỉ đếm khi đổi ngày. Chỉ đổi giờ thì có lịch sử, không tăng số đếm.
- Phần cũ của Tổng quan, % dự án, file Excel giữ nguyên; số giờ của việc là tổng các bước khi bước có ghi giờ.

## Dữ liệu đã lưu
- Không có bảng mới, không chuyển đổi, không xóa. Bảng `task_step` vẫn cần IT tạo trước như lần 3.
- `RecurringTask.steps` là danh sách nằm trong khai báo; bước của việc được tạo có mã cố định theo mã việc và thứ tự, nên chạy hai lần không sinh trùng.
- `estimated_hours` đã nhập ở việc không bị ghi đè; tổng các bước được tính khi đọc.
- Lịch sử dời bước nằm chung bảng DateChange với mã bước. Bản app cũ không hiểu mã bước, nên chỉ dùng phần này sau khi server có bản mới.

## Sau khi server có bản mới
- 3 buổi Training Costing: điền giờ vào ô mới, bỏ giờ khỏi tên việc.
- 6 khai báo doanh thu: đổi sang ngày làm việc trong tháng, thêm các bước theo danh sách của Nhi. Việc tháng 01/2027 đã tạo thì thêm bước ngay trong việc nếu còn đang làm.

## Truy vết
| Mục | Code | Kiểm tra |
|---|---|---|
| BR-45, AC-89, AC-90 | `models/clock.py`, `schedule_business.py`, `task_edit_business.py`, `task_fields.py` | `test_schedule_20261225.py`, bấm thử |
| BR-46, AC-96..AC-99 | `step_business.py`, `week_business.py`, `team_business.py`, `mail_business.py`, `task_steps.py` | `test_schedule_20261225.py`, bấm thử |
| BR-47, AC-91, AC-93..AC-95 | `schedule_business.py`, `add_task_service.py`, `update_task_service.py`, `move_tasks_service.py`, cửa sổ Dời lịch | `test_schedule_20261225.py`, bấm thử |
| BR-48, AC-92, AC-97 | `move_business.py`, `undo_last_move_service.py` | `test_schedule_20261225.py`, bấm thử |
| BR-49, AC-100..AC-102 | `recurring_business.py`, `save_recurring_service.py`, `create_due_recurring_service.py`, `recurring_dialog.py` | `test_schedule_20261225.py`, bấm thử |
| AC-103, các kiểm tra cũ vẫn đạt, không sửa | - | toàn bộ kiểm tra cũ |

## Fix log
- Ô giờ trống trong bảng hiện "None" -> bảng không có chữ thay cho ô trống -> dùng danh sách giờ có "Để trống" -> xem lại trên màn hình.
