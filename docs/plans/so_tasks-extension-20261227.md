# so_tasks - Mở rộng 2026-12-27 (lần 6): nhóm A và B

## Yêu cầu
- "làm theo docs/prompt/05-extend-feature.md, nhóm A và B trước". Các lựa chọn: `docs/business/_sources/so-team-tasks-discovery.md` mục 11.
- Không làm đợt này: email tổng kết tuần (C), email soạn sẵn và bước dùng chung (D), bảng tải 2-4 tuần, giờ trong bảng kế hoạch dự án và file Excel.

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| 4.10 Overtime | Bảng mới `xuan2894__so_tasks__overtime` |
| 4.3 `given` | Lúc được người khác giao, mặc định trống |
| BR-50..BR-55 | Mới |
| BR-05, BR-23, BR-45 sửa | Theo tăng ca và thời lượng bắt buộc |
| UC-01, 02, 03, 05, 09, 10, 12, 14, 16, 18, 21 sửa | Không có nghiệp vụ mới: khai tăng ca là một phần của UC-21 (các ngày khác với lịch làm việc chung) |
| Screen 1-5, 7 | Ô Thời lượng, bảng bước, khối Dự kiến trễ, cửa sổ Tăng ca, cột thứ 7 và Chủ nhật khi cần |
| AC-104..AC-118 | Mới; AC-118 giữ cách cũ |

## Ảnh hưởng tới phần đã có
- Chưa ai khai tăng ca thì mức giờ vẫn là 8, Lịch vẫn 5 cột, thứ 7 và Chủ nhật vẫn không xếp việc.
- Trước đây cho lưu giờ bắt đầu mà không có số giờ; nay bắt buộc.
- Ngày nghỉ của người A không ảnh hưởng người B: mức giờ và quyền xếp việc xét theo từng người.

## Dữ liệu đã lưu
- Không chuyển đổi, không xóa. IT tạo trước 2 bảng trên server: `xuan2894__so_tasks__task_step` (lần 3) và `xuan2894__so_tasks__overtime`, mỗi bảng gồm `id` varchar(64) khóa chính, `data` jsonb not null.

## Phụ thuộc
- Lần 5 (giờ bắt đầu, bước có ngày, trùng giờ) đã làm xong trên máy, còn chờ VPN để kiểm tra với máy chủ. Lần 6 làm tiếp trên phần đó.

## Truy vết
| Mục | Kiểm tra |
|---|---|
| BR-50, AC-104..AC-108 | `test_overtime_risk_20261227.py`, bấm thử |
| BR-51, BR-52, AC-109..AC-111 | `test_overtime_risk_20261227.py`, bấm thử |
| BR-53, BR-54, AC-112..AC-116 | `test_overtime_risk_20261227.py`, bấm thử |
| BR-55, AC-117 | `test_overtime_risk_20261227.py` |
| AC-118, các kiểm tra cũ vẫn đạt, không sửa | toàn bộ kiểm tra cũ |

## Fix log
- Bảng các bước trống không biết bấm vào đâu -> bảng không có dòng nào -> cho sẵn 3 dòng trống -> gõ thử trên màn hình.
