# so_tasks - Mở rộng 2026-12-25: nhân viên tạo dự án, giao việc cho nhau, người phụ trách

## Yêu cầu
- "chỗ dự án, tôi muốn mở ra cho các nhân sự cũng có thể xem và tạo mới, cũng như assign cho các nhân sự đồng cấp"
- "chỗ người phụ trách dự án thì sẽ cho họ chọn trường phòng/trưởng team, chứ không mặc định người tạo là người phụ trách dự án; 1a, 2a, 3a"
- "đồng ý đề xuất dự án, chỉ người phụ trách mới được đóng dự án"

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| BR-39 mới; BR-03, 04, 07, 08, 09 sửa | Quyền của Thành viên với dự án |
| BR-40 mới | Người phụ trách dự án |
| 4.1 `is_lead`, 4.2 `owner`, `created_by` | Trường mới |
| UC-02, 03, 04, 10, 11, 12, 20 sửa | Không có nghiệp vụ mới |
| Screen 3, 6 sửa | Thẻ dự án, cửa sổ dự án, giao việc, bảng thành viên |
| AC-60..AC-67 | Mới |

## Ảnh hưởng tới phần đã có
- Quản lý giữ mọi quyền, trừ đóng / mở lại dự án đã có người phụ trách khác.
- Việc phát sinh, Bảng việc, Lịch, Cả team, Việc định kỳ, Tổng quan giữ nguyên.
- Lời gọi cũ (không gửi thông tin mới) trả lời như trước, để các kiểm tra cũ giữ nguyên.

## Dữ liệu đã lưu
- `is_lead` mặc định no; `owner`, `created_by` trống. Đọc được ngay, không cần chuyển đổi, không có bảng mới.
- Sau khi cập nhật: Quản lý đánh dấu Trưởng phòng / Trưởng team ở Cài đặt, rồi chọn người phụ trách cho dự án cũ.

## Truy vết
| Mục | Code | Kiểm tra |
|---|---|---|
| BR-39, AC-60, 62, 63, 67 | `access_business.py`, `board_business.py`, `task_rules.py`, `task_edit_business.py`, `plan_business.py`, `project_page.py`, `task_fields.py` | `test_member_projects_20261225.py` `test_ac60_*`, `test_ac62_*`, `test_ac63_*`, `test_ac67_*`, `test_br39_*`; bấm thử |
| BR-40, AC-61, 64, 65, 66 | `access_business.py`, `project_business.py`, `settings_business.py`, `project_blocks.py`, `settings_page.py` | `test_member_projects_20261225.py` `test_ac61_*`, `test_ac64_*`..`test_ac66_*`, `test_br40_*`; bấm thử |
| Các kiểm tra cũ vẫn đạt, không sửa | lời gọi cũ không gửi `owner_id`, `team_view` giữ nguyên cách trả lời | toàn bộ kiểm tra cũ |
