# so_tasks - Mở rộng 2026-12-27 (lần 7): nhân viên tự tạo việc định kỳ

## Yêu cầu
- "Tạo cho mình. Làm theo docs/prompt/05-extend-feature.md, tự tạo cho mình và sửa bước của việc được giao".

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| 4.6 `created_by` | Người tạo khai báo, mặc định trống |
| BR-56 | Mới |
| BR-04 sửa, UC-13, UC-14, UC-15 sửa | Không có nghiệp vụ mới |
| Screen 4 | Nút theo quyền, nhãn "Tự tạo" / "Được giao" |
| AC-119..AC-124 | Mới; AC-124 giữ cách cũ |

## Dữ liệu đã lưu
- Khai báo cũ không có người tạo: coi như do Quản lý tạo. Không chuyển đổi, không có bảng mới.

## Truy vết
| Mục | Kiểm tra |
|---|---|
| BR-56, AC-119..AC-123 | `test_own_recurring_20261227.py`, bấm thử |
| AC-124, các kiểm tra cũ vẫn đạt, không sửa | toàn bộ kiểm tra cũ |

## Cách giữ phần cũ
- Lời gọi lưu khai báo theo kiểu cũ (không nói là khai báo của mình) vẫn chỉ Quản lý, như các kiểm tra cũ; màn hình mới gửi thêm dấu "khai báo của mình", máy chủ tự kiểm tra lại quyền theo BR-56. Cùng cách đã dùng cho dự án của Thành viên (lần 3 ngày 2026-12-25).
- Việc sinh ra từ khai báo tự tạo có dấu riêng; việc định kỳ đã có không có dấu này nên vẫn là việc được giao.
