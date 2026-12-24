# so_tasks - Mở rộng 2026-12-24: giao diện bảng việc theo bản mẫu

## Yêu cầu
- "tôi vẫn chưa thích cái cách thiết kế giao diện của bạn, nó bị đơn giản và không thực sự phù hợp đề quản lý task"
- "tôi muốn bạn ra bản prototype bằng html trước, rồi tôi mới quyết định" -> bản mẫu -> "có vẻ ổn hơn đó"
- "làm theo docs/prompt/05-extend-feature.md, giao diện theo bản mẫu"

Bản mẫu: trang riêng "mau/index.html" (5 màn hình: Bảng việc, Lịch tháng, Dự án, Cả team, Việc định kỳ).

## Đề xuất đã nêu, người dùng đã xác nhận ("cách 1, đồng ý")
| # | Nội dung | Đề xuất |
|---|---|---|
| 1 | Mở app thấy gì | Thành viên: việc của mình. Quản lý: việc của cả team, lọc được theo người |
| 2 | Cách xếp mặc định | Theo trạng thái; đổi được sang Theo hạn, Theo người (chỉ Quản lý), Dạng bảng |
| 3 | Lịch tuần | Đề xuất ban đầu là thay bằng lịch tháng. Khi viết tài liệu đổi thành: mặc định Tháng, vẫn giữ Tuần trong cùng màn hình, vì chỉ lịch tuần cho thấy quá tải của cả tuần |

## So bản mẫu với app hiện tại
| Bản mẫu | App hiện tại | Cách làm |
|---|---|---|
| Bảng việc dạng thẻ, 4 cột trạng thái | Bảng dòng theo nhóm hạn | Sửa Screen 1. Bảng dòng cũ giữ lại ở lựa chọn "Dạng bảng" |
| Theo hạn / Theo người | Chỉ theo hạn, chỉ việc của mình | UC-01 thêm lựa chọn phạm vi cả team (BR-30) |
| − / + và nút trạng thái trên thẻ | Tick rồi bấm nút | Dùng UC-04, UC-05 sẵn có (BR-31) |
| Hoàn tác trên thông báo, gồm cả đổi trạng thái | Nút Hoàn tác, chỉ lần dời ngày | Giữ nút Hoàn tác cho dời ngày (BR-16). Đổi nhầm trạng thái thì bấm nút trạng thái khác trên thẻ |
| "+ Thêm việc" cuối mọi cột | Nút trên đầu màn hình | Nút ở cột Chưa làm và ở cột từng người; việc mới luôn là Chưa làm (UC-02) |
| Lịch tháng | Lịch tuần | UC-09 thêm kiểu xem tháng (BR-33) |
| Thẻ dự án, thanh thời gian, thẻ việc | Bảng dự án, bảng kế hoạch | Sửa Screen 3; bảng kế hoạch giữ ở thẻ riêng. Thanh thời gian thành bảng theo tuần, bấm được tên việc (người dùng chọn "cách 1" sau khi xem hình so sánh) |
| Cả team | Chưa có | Screen 7 mới (BR-34) |
| Việc định kỳ dạng danh sách | Bảng chọn dòng | Sửa Screen 4, đủ thông tin cũ |
| Màu, menu riêng của bản mẫu | Kiểu chung của công ty | Giữ kiểu chung |
| Kéo thả | Không có | Không làm được |
| Không có trong bản mẫu | Tổng quan, Xuất Excel, Cài đặt | Giữ nguyên |

## Ảnh hưởng tới phần đã có
- Sửa: UC-01, UC-09, UC-10 (thêm thông tin, cách gọi cũ cho kết quả như cũ); Screen 1, 2, 3, 4; "Giao diện đã chốt".
- Mới: BR-30..BR-36, Screen 7, AC-39..AC-51. Không có UC mới: Bảng việc và Cả team dùng UC-01, lịch tháng dùng UC-09,
  nên danh sách 23 nghiệp vụ và bài kiểm tra đếm nghiệp vụ giữ nguyên.
- Không đổi: BR-01..BR-29, mục 4, file Excel, email, việc tự chạy.
- Quyền: Screen 7 là màn hình mới, quản trị viên phải cấp thêm cho sếp và trưởng team. Địa chỉ các màn hình cũ giữ nguyên.

## Dữ liệu đã lưu
Không thêm, đổi hay bỏ trường nào; không cần chuyển đổi dữ liệu.

## Cách làm (dự kiến)
1. `dto`: `ListMyTasksRequest.whole_team=False`, `member_id=None`; `MyTasksResponse` thêm `people` và `counts` (mặc định trống);
   `GetWeekRequest.month=None`; `WeekResponse` thêm `month` (mặc định None); `ProjectRowDTO.people=[]`.
2. `business`: phạm vi bảng việc (BR-30), số tóm tắt (BR-32), lưới tháng (BR-33), từng người hôm nay (BR-34);
   giờ và quá tải dùng lại `WeekBusiness`.
3. `services` UC-01, UC-09, UC-10: trả thêm phần mới khi được yêu cầu.
4. `components`: `task_card.py`, `board.py`, `month_grid.py`, `week_progress.py` (bảng theo tuần), `project_cards.py`; dùng lại cửa sổ
   chi tiết, thêm việc, lý do, bảng dòng, thanh nút.
5. `pages`: sửa 4 màn hình, thêm `team_page.py`; manifest thêm Screen 7.

## Truy vết
Kiểm tra: `backend/features/so_tasks/tests/test_board_20261224.py` (viết tắt: B). "Bấm thử" = chạy thử màn hình với dữ liệu giả.
| Mục | Code | Kiểm tra |
|---|---|---|
| UC-01 (sửa), BR-30, BR-32, AC-39..AC-42 | `services/list_my_tasks_service.py`, `business/team_business.py`, `pages/my_tasks_page.py` | B `test_ac39_*`..`test_ac42_*`; bấm thử |
| BR-31, AC-43, AC-44 | `components/task_card.py`, `components/task_actions.py` | B `test_ac43_*`, `test_ac44_*`; bấm thử (gồm cửa sổ lý do, Hoàn tác) |
| BR-35, AC-45 | `components/board.py` | bấm thử: thêm đúng 15 thẻ mỗi lần |
| UC-09 (sửa), BR-33, AC-46, AC-47 | `business/week_business.py`, `components/month_grid.py`, `pages/week_page.py` | B `test_ac46_*`, `test_ac47_*`, `test_month_only_*`; bấm thử |
| UC-10 (sửa), BR-36, Screen 3, AC-48 | `business/project_business.py`, `components/week_progress.py`, `pages/project_page.py` | B `test_ac48_*`, `test_br36_*`; bấm thử |
| Screen 7, BR-34, AC-49 | `business/team_business.py`, `pages/team_page.py` | B `test_ac49_*`; bấm thử |
| Screen 4 (sửa), AC-50 | `pages/recurring_page.py` | bấm thử |
| AC-51 cách làm cũ vẫn chạy | Dạng bảng, lịch Tuần, Kế hoạch | B `test_ac51_*`, các kiểm tra cũ; bấm thử |
| Các kiểm tra cũ vẫn đạt, không sửa | - | toàn bộ kiểm tra cũ của chức năng |

## Khác với kế hoạch ban đầu
- Thứ tự thẻ dùng một danh sách chung (`MyTasksResponse.tasks`); màn hình chỉ chia cột theo trạng thái hoặc theo người.
