# Công việc phòng SO

| Feature key | `so_tasks` (= folder name in `backend/features/` and `frontend/features/`) |
|---|---|
| Home group (Nhóm trên Trang chủ) | Phòng SO |
| Icon (Biểu tượng) | ✅ |
| Owner (Người phụ trách) | Phòng SO |
| Run mode (Chạy ở đâu) | Server |
| Status (Trạng thái) | Implemented |
| Last updated | 2026-12-25 |

> Nguồn: `docs/business/_sources/so-team-tasks-discovery.md` và phần trả lời của người dùng ngày 2026-12-24
> (`docs/plans/business-analysis-plan.md`, phần "Công việc phòng SO").

## 1. Goal (Mục tiêu)
Phòng SO có 5 người và hiện chưa có công cụ theo dõi công việc. Ứng dụng cho sếp và trưởng team lập kế hoạch theo dự án,
giao việc và nhìn thấy danh sách việc hằng ngày của từng người. Mỗi thành viên có danh sách việc của mình, tự đổi trạng
thái và dời ngày làm. Việc định kỳ hằng tuần, hằng tháng tự xuất hiện trước hạn; mỗi sáng ứng dụng gửi email nhắc việc hôm nay và
việc trễ hạn.

## 2. Actors (Người dùng)
| Actor | Description |
|---|---|
| Quản lý (vai trò `QUAN_LY`, nhãn "Sếp / Trưởng team") | 1 sếp và 1 trưởng team, quyền như nhau. Xem và sửa việc của mọi người; lập dự án, giao việc; khai báo việc định kỳ; xem tổng quan; quản lý thành viên và ngày nghỉ. Cũng có việc riêng như thành viên |
| Thành viên | Xem việc của mình và mọi dự án; tạo dự án, lập kế hoạch và giao việc cho Thành viên khác trong dự án mình tạo (BR-39) (sửa 2026-12-25: trước đây chỉ xem dự án mình tham gia); xem, không sửa, 3 màn hình Cả team, Việc định kỳ, Tổng quan (sửa 2026-12-24: trước đây chỉ Quản lý) (BR-37); tự thêm việc cho mình; đổi trạng thái, dời ngày, ghi chú việc của mình |
| Quản trị viên | Tạo tài khoản, cấp màn hình và vai trò `QUAN_LY` trên trang phân quyền có sẵn; điền hộp thư của ứng dụng; bật 2 việc tự chạy (UC-15, UC-18). Trong ứng dụng có quyền như Quản lý |
| Ứng dụng | Tự tạo việc định kỳ (UC-15) và gửi email buổi sáng (UC-18) |

## 3. Glossary (Thuật ngữ)
| Term | Meaning |
|---|---|
| Phát sinh | Việc ngoài kế hoạch (ad hoc) |
| Định kỳ | Việc lặp lại hằng tháng hoặc hằng tuần, sinh ra từ một khai báo việc định kỳ |
| Dự án | Việc thuộc một dự án |
| Ngày kế hoạch | Ngày người làm dự định làm việc đó |
| Deadline | Hạn cuối phải xong |
| Việc được giao | Việc do người khác tạo cho người làm, gồm mọi việc định kỳ |
| Việc tự thêm | Việc do chính người làm tạo |
| Việc đang mở | Việc có trạng thái Chưa làm, Đang làm hoặc Chờ người khác |
| Trễ hạn | Việc đang mở có deadline trước hôm nay (BR-10) |
| Ngày làm việc | Thứ 2 đến thứ 6, trừ ngày nghỉ đã khai báo (BR-05) |
| Tham gia dự án | Có ít nhất một việc không bị Hủy trong dự án đó |
| Báo cáo pre/post | Tên một báo cáo hằng tháng của phòng SO, hạn ngày 12 |

## 4. Data (Dữ liệu)

### 4.1 Thành viên (Member)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| username | text ≤ 50, không trùng | Yes | Tên đăng nhập, đúng như tài khoản trong ứng dụng | nguyenvana |
| full_name | text ≤ 100 | Yes | Họ tên hiện trên màn hình | Nguyễn Văn A |
| email | text ≤ 200, dạng email | No | Địa chỉ nhận email nhắc việc; trống = không gửi | a@congty.vn |
| receives_reminder | yes-no | Yes (mặc định yes) | Nhận email việc của mình | yes |
| receives_summary | yes-no | Yes (mặc định no) | Nhận email tổng hợp cả team | no |
| is_lead | yes-no | Yes (mặc định no) | Trưởng phòng / Trưởng team: được chọn làm người phụ trách dự án; Thành viên không giao việc cho người này. Không thay cho quyền Quản lý (thêm 2026-12-25) | yes |
| sort_order | integer 1-999 | Yes (mặc định 1) | Thứ tự hiện trong lịch tuần | 2 |
| is_active | yes-no | Yes (mặc định yes) | Còn làm trong team | yes |

### 4.2 Dự án (Project)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| name | text 3-200, không trùng | Yes | Tên dự án | Báo cáo giá 2027 |
| description | text ≤ 2000 | No | Mô tả, mục tiêu | Làm lại mẫu báo cáo |
| start_date | date | Yes | Ngày bắt đầu | 2027-01-04 |
| end_date | date ≥ start_date | Yes | Ngày kết thúc dự kiến | 2027-02-26 |
| status | list of values: Đang làm / Hoàn thành / Hủy | Yes (mặc định Đang làm) | Đang làm -> Hoàn thành hoặc Hủy khi không còn việc đang mở (BR-18); Hoàn thành / Hủy -> Đang làm khi người phụ trách mở lại (sửa 2026-12-25: trước đây là Quản lý) (BR-40) | Đang làm |
| owner | Thành viên (4.1) có is_lead | Yes | Người phụ trách (BR-40) (thêm 2026-12-25; dự án đã lưu: trống) | Nguyễn Văn A |
| created_by | text | Yes (tự ghi) | Người tạo dự án (BR-39) (thêm 2026-12-25; dự án đã lưu: trống) | Trần Thị B |
| progress_percent | integer (tính) | - | % hoàn thành (BR-17) | 60 |

### 4.3 Công việc (Task)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| title | text 3-200 | Yes | Tên việc | Báo cáo doanh thu tháng 01/2027 |
| description | text ≤ 2000 | No | Mô tả | Gồm Dệt và Nhuộm |
| category | list of values: Phát sinh / Định kỳ / Dự án | Yes | Phân loại (BR-02) | Định kỳ |
| project | Dự án (4.2) | Khi category = Dự án | Dự án của việc | Báo cáo giá 2027 |
| recurring | Việc định kỳ (4.6) | Khi category = Định kỳ | Khai báo sinh ra việc này | Báo cáo doanh thu |
| period | text YYYY-MM hoặc YYYY-Www (sửa 2026-12-24: thêm tuần) | Khi category = Định kỳ | Tháng hoặc tuần của việc định kỳ | 2027-01, 2026-W53 |
| assignee | Thành viên (4.1) đang làm | Yes | Người làm chính | Nguyễn Văn A |
| co_workers | danh sách Thành viên (4.1), không trùng, không gồm người làm chính | No | Người cùng làm, chỉ có ở việc loại Dự án (BR-41) (thêm 2026-12-25; việc đã lưu: trống) | Trần Thị B, Lê Văn C |
| created_by | text | Yes (tự ghi) | Người tạo; việc định kỳ do ứng dụng tạo | trưởng team |
| planned_date | date, ngày làm việc | Yes | Ngày kế hoạch | 2027-01-05 |
| due_date | date | Yes | Deadline | 2027-01-05 |
| status | list of values: Chưa làm / Đang làm / Chờ người khác / Hoàn thành / Hủy | Yes (mặc định Chưa làm) | Chuyển được giữa mọi trạng thái, theo quyền ở BR-08, BR-09 | Đang làm |
| waiting_for | text ≤ 200 | No | Đang chờ ai, chờ gì; chỉ dùng khi Chờ người khác, tự xóa khi sang trạng thái khác | Chờ kế toán gửi số |
| priority | list of values: Cao / Trung bình / Thấp | Yes (mặc định Trung bình) | Mức ưu tiên | Cao |
| estimated_hours | decimal > 0 và ≤ 200, 2 số lẻ | No | Số giờ dự kiến | 2.5 |
| completed_date | date (tự ghi) | Khi Hoàn thành | Ngày bấm Hoàn thành; tự xóa khi mở lại | 2027-01-05 |
| is_late | yes-no (tính) | - | Trễ hạn (BR-10) | no |
| plan_after_due | yes-no (tính) | - | Việc đang mở có planned_date > due_date | no |
| move_count | integer (tính) | - | Số lần dời ngày kế hoạch, không tính lần đã hoàn tác (BR-15) | 2 |

### 4.4 Tiến trình (TaskNote) (sửa 2026-12-25: trước đây tên là Ghi chú)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| task | Công việc (4.3) | Yes | Việc được ghi chú | Báo cáo doanh thu tháng 01/2027 |
| author | text | Yes (tự ghi) | Người viết | Nguyễn Văn A |
| written_at | datetime | Yes (tự ghi) | Lúc viết | 2027-01-04 09:15 |
| content | text 1-2000 | Yes | Nội dung | Đã xin số Nhuộm |
| is_auto | yes-no | Yes (mặc định no) | Dòng do ứng dụng tự ghi khi xong hoặc bỏ đánh dấu xong một bước (thêm 2026-12-25) | no |

### 4.5 Lịch sử đổi ngày (DateChange)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| task | Công việc (4.3) | Yes | Việc bị đổi ngày | Báo cáo doanh thu tháng 01/2027 |
| kind | list of values: Ngày kế hoạch / Deadline | Yes | Loại ngày bị đổi | Ngày kế hoạch |
| old_date | date | Yes | Ngày cũ | 2027-01-05 |
| new_date | date | Yes | Ngày mới | 2027-01-06 |
| reason | text ≤ 500 | Theo BR-13 | Lý do | Chờ số kế toán |
| changed_by | text | Yes (tự ghi) | Người đổi | Nguyễn Văn A |
| changed_at | datetime | Yes (tự ghi) | Lúc đổi | 2027-01-05 10:00 |
| batch | text | Yes (tự ghi) | Các việc dời cùng một lần bấm có cùng mã lần dời, dùng cho UC-06 | - |
| is_undone | yes-no | Yes (mặc định no) | Đã hoàn tác | no |

### 4.6 Việc định kỳ (RecurringTask)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| title | text 3-180 | Yes | Tên việc | Báo cáo doanh thu |
| description | text ≤ 2000 | No | Mô tả | Gồm Dệt và Nhuộm |
| assignee | Thành viên (4.1) đang làm | Yes | Người làm | Nguyễn Văn A |
| repeat | list of values: Hằng tháng / Ngày làm việc trong tháng / Hằng tuần | Yes (mặc định Hằng tháng) | Lặp lại theo ngày của tháng, theo ngày làm việc của tháng hay theo tuần (thêm 2026-12-24; khai báo đã lưu là Hằng tháng) (sửa 2026-12-25: thêm Ngày làm việc trong tháng) | Hằng tuần |
| due_day | integer 1-31 | Khi repeat = Hằng tháng | Ngày hạn hằng tháng (BR-19) | 5 |
| due_working_day | integer 1-20 | Khi repeat = Ngày làm việc trong tháng | Hạn là ngày làm việc thứ mấy của tháng (BR-44) (thêm 2026-12-25; khai báo đã lưu để trống) | 2 |
| due_weekday | list of values: Thứ 2 / Thứ 3 / Thứ 4 / Thứ 5 / Thứ 6 | Khi repeat = Hằng tuần | Thứ là hạn mỗi tuần (BR-38) (thêm 2026-12-24) | Thứ 6 |
| priority | list of values: Cao / Trung bình / Thấp | Yes (mặc định Trung bình) | Mức ưu tiên | Cao |
| estimated_hours | decimal > 0 và ≤ 200, 2 số lẻ | No | Số giờ dự kiến | 4 |
| is_active | yes-no | Yes (mặc định yes) | Còn áp dụng; no = không sinh việc mới | yes |

### 4.7 Ngày nghỉ (Holiday)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| date | date, không trùng | Yes | Ngày nghỉ | 2027-01-01 |
| name | text 1-100 | Yes | Tên ngày nghỉ | Tết Dương lịch |

### 4.8 Đường dẫn (TaskLink) (thêm 2026-12-24 theo yêu cầu người dùng)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| task | Công việc (4.3) | Yes | Việc có đường dẫn | Báo cáo doanh thu tháng 01/2027 |
| name | text 1-100 | Yes | Tên gợi nhớ | File số liệu tháng 1 |
| address | text ≤ 2000 | Yes | Địa chỉ web (`http://`, `https://`, ví dụ file trên SharePoint) hoặc đường dẫn thư mục (`D:\...`, `\\máy chủ\...`) | https://congty.sharepoint.com/so/t1.xlsx |
| added_by | text | Yes (tự ghi) | Người thêm | Nguyễn Văn A |
| added_at | datetime | Yes (tự ghi) | Lúc thêm | 2027-01-04 09:20 |

### 4.9 Bước của việc (TaskStep) (thêm 2026-12-25)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| task | Công việc (4.3) | Yes | Việc được chia nhỏ | Cập nhật master chi phí định mức nhuộm |
| title | text 2-200 | Yes | Tên bước | Check lại với ngành |
| position | integer (tự đánh số) | Yes | Thứ tự bước | 2 |
| assignee | một người trong nhóm làm việc đó | No | Người làm bước | Trần Thị B |
| due_date | date | No | Hạn của bước | 2026-12-28 |
| done_at | datetime (tự ghi) | No | Lúc đánh dấu xong; trống = chưa xong | 2026-12-24 16:30 |
| done_by | text (tự ghi) | No | Người đánh dấu xong | Trần Thị B |

## 5. Input / output files (File nhập / xuất)
Không có file nhập.

| File | Direction (in/out) | Format | Columns / placeholders |
|---|---|---|---|
| `cong-viec-so_<từ ngày>_<đến ngày>.xlsx` (ngày dạng YYYYMMDD) | out | .xlsx | Sheet `Cong viec`: Người làm (việc nhiều người: người làm chính trước, rồi người cùng làm, cách nhau dấu phẩy; mỗi việc một dòng) (sửa 2026-12-25), Tên việc, Phân loại, Dự án, Ngày kế hoạch, Deadline, Trạng thái, Trễ hạn (Có / để trống), Ưu tiên, Số giờ dự kiến, Ngày hoàn thành, Số lần dời ngày, Đang chờ, Người tạo. Sheet `Tong hop`: Người làm, Tổng số việc, Hoàn thành, Đang mở, Trễ hạn, Tỷ lệ đúng hạn (%), Phát sinh, Định kỳ, Dự án, Số giờ dự kiến; dòng cuối là Cả team |

Nguồn cột: các cột của `Cong viec` lấy từ mục 4.3; `Tong hop` tính theo BR-20, BR-21. Cùng bộ lọc với màn hình Tổng quan.

## 6. Use cases (Nghiệp vụ) - each UC becomes ONE controller method + ONE service

### UC-01: Xem việc
(sửa 2026-12-24: trước đây tên là "Xem việc của tôi" và chỉ có việc của người đang đăng nhập)
- **Actor:** Thành viên, Quản lý
- **Trigger:** mở màn hình Bảng việc hoặc Cả team, đổi cách xếp, đổi bộ lọc
- **Input:** phạm vi (việc của mình; hoặc cả team, một người - chỉ Quản lý), phân loại, trạng thái, từ khóa trong tên việc (đều không bắt buộc)
- **Main flow:**
  1. Lấy các việc theo phạm vi của BR-30.
  2. Chia nhóm theo BR-11: Trễ hạn, Hôm nay, Tuần này, Sắp tới, Đã xong.
  3. Tính số tóm tắt theo BR-32 và tình hình hôm nay của từng người theo BR-34.
- **Output:** số việc của mỗi nhóm; danh sách việc từng nhóm; số tóm tắt; Quản lý có thêm tình hình hôm nay của từng người.
- **Errors / alternative flows:** Thành viên đăng nhập chưa có trong danh sách thành viên: hiện "Bạn chưa có trong danh sách thành viên. Hãy nhờ trưởng team thêm ở màn hình Cài đặt." và không hiện danh sách. Quản lý chưa có trong danh sách vẫn xem được việc của cả team.
- **Rules applied:** BR-07, BR-10, BR-11, BR-23, BR-30, BR-32, BR-34, BR-35, BR-37, BR-41

### UC-02: Thêm việc
- **Actor:** Thành viên, Quản lý
- **Trigger:** bấm "Thêm việc"
- **Input:** tên việc, mô tả, phân loại (Phát sinh / Dự án), dự án, người làm (Quản lý chọn mọi thành viên; Thành viên chọn Thành viên khác trong dự án mình tạo, còn lại luôn là chính mình) (sửa 2026-12-25), ngày kế hoạch (mặc định hôm nay, hoặc ngày làm việc kế tiếp), deadline, ưu tiên, số giờ dự kiến
- **Main flow:**
  1. Kiểm tra thông tin.
  2. Lưu việc với trạng thái Chưa làm.
- **Output:** "Đã thêm việc."; việc hiện trong danh sách.
- **Errors / alternative flows:** sai quy tắc thì hiện thông báo của quy tắc đó và không lưu.
- **Rules applied:** BR-01, BR-02, BR-03, BR-04, BR-05, BR-06, BR-22, BR-39, BR-41

### UC-03: Sửa việc
- **Actor:** Thành viên, Quản lý
- **Trigger:** sửa trong ô chi tiết việc rồi bấm "Lưu"; hoặc thêm, sửa, xóa, đổi thứ tự, tick xong một bước ở phần "Các bước" (thêm 2026-12-25)
- **Input:** các thông tin được phép sửa theo BR-08; lý do (khi cần theo BR-13); các bước (4.9)
- **Main flow:**
  1. Kiểm tra quyền và thông tin.
  2. Lưu; nếu đổi ngày kế hoạch hoặc deadline thì ghi vào lịch sử đổi ngày.
- **Output:** "Đã lưu thay đổi."
- **Errors / alternative flows:** sai quyền hoặc sai quy tắc thì hiện thông báo và không lưu.
- **Rules applied:** BR-01, BR-02, BR-03, BR-05, BR-06, BR-08, BR-13, BR-15, BR-22, BR-39, BR-41, BR-42, BR-43

### UC-04: Đổi trạng thái
- **Actor:** Thành viên, Quản lý
- **Trigger:** chọn một hoặc nhiều việc, chọn trạng thái mới rồi bấm "Đổi trạng thái"; hoặc bấm nút trạng thái trên thẻ việc theo BR-31 (thêm 2026-12-24)
- **Input:** danh sách việc, trạng thái mới, đang chờ ai (chỉ khi Chờ người khác)
- **Main flow:**
  1. Kiểm tra quyền trên từng việc.
  2. Lưu trạng thái; sang Hoàn thành thì ghi ngày hoàn thành là hôm nay; rời Hoàn thành thì xóa ngày hoàn thành.
- **Output:** "Đã đổi trạng thái <N> việc."
- **Errors / alternative flows:** chuyển sang Hoàn thành khi còn bước chưa xong thì hỏi lại theo BR-42 (thêm 2026-12-25). có một việc không được phép thì không đổi việc nào và hiện thông báo BR-09. Chưa chọn việc: "Hãy chọn ít nhất một việc."
- **Rules applied:** BR-08, BR-09, BR-31, BR-39, BR-41, BR-42

### UC-05: Dời ngày kế hoạch
- **Actor:** Thành viên, Quản lý
- **Trigger:** (a) tick một hoặc nhiều việc rồi bấm "Lùi 1 ngày", "Sớm 1 ngày", "Sang tuần sau", hoặc chọn ngày và bấm "Dời"; (b) sửa ngày kế hoạch ngay trong bảng rồi bấm "Lưu"; (c) bấm "−" (Sớm 1 ngày) hoặc "+" (Lùi 1 ngày) trên thẻ việc (thêm 2026-12-24)
- **Input:** danh sách việc, cách dời hoặc ngày mới của từng việc, lý do (khi cần theo BR-13)
- **Main flow:**
  1. Tính ngày mới của từng việc theo BR-12.
  2. Kiểm tra quyền, ngày mới, lý do.
  3. Lưu ngày mới và ghi lịch sử, chung một mã lần dời.
- **Output:** "Đã dời <N> việc." và, nếu có, "Có <M> việc nằm sau deadline."
- **Errors / alternative flows:** có một việc sai thì không dời việc nào và hiện thông báo. Chưa chọn việc: "Hãy chọn ít nhất một việc." Lý do nhập một lần dùng cho mọi việc trong lần dời đó.
- **Rules applied:** BR-05, BR-08, BR-12, BR-13, BR-14, BR-15

### UC-06: Hoàn tác lần dời gần nhất
- **Actor:** Thành viên, Quản lý
- **Trigger:** bấm "Hoàn tác"
- **Main flow:**
  1. Tìm lần dời gần nhất chưa hoàn tác của chính người bấm, trong hôm nay.
  2. Trả ngày kế hoạch cũ cho mọi việc của lần dời đó, đánh dấu đã hoàn tác.
- **Output:** "Đã trả lại ngày cũ cho <N> việc."
- **Errors / alternative flows:** theo thông báo BR-16.
- **Rules applied:** BR-16

### UC-07: Thêm ghi chú vào Tiến trình
- **Actor:** Thành viên (việc mình xem được), Quản lý
- **Trigger:** viết ghi chú trong ô chi tiết việc rồi bấm "Gửi ghi chú"
- **Input:** nội dung
- **Output:** ghi chú mới ở đầu danh sách, có tên người viết và giờ. Ghi chú không sửa, không xóa.
- **Errors / alternative flows:** nội dung trống: "Hãy nhập nội dung ghi chú."; quá 2000 ký tự: "Ghi chú tối đa 2000 ký tự."
- **Rules applied:** BR-07, BR-43

### UC-08: Xem chi tiết một việc
- **Actor:** Thành viên, Quản lý
- **Trigger:** chọn một việc ở bất kỳ danh sách nào
- **Output:** toàn bộ thông tin ở mục 4.3, các bước theo thứ tự (thêm 2026-12-25), tiến trình (mới nhất trước), lịch sử đổi ngày (mới nhất trước: lúc đổi, người đổi, loại ngày, ngày cũ, ngày mới, lý do, đã hoàn tác hay chưa).
- **Errors / alternative flows:** không có quyền xem: thông báo BR-07.
- **Rules applied:** BR-07, BR-10, BR-15, BR-37, BR-42, BR-43

### UC-09: Xem lịch
(sửa 2026-12-24: trước đây tên là "Xem lịch tuần" và chỉ xem theo tuần)
- **Actor:** Thành viên, Quản lý
- **Trigger:** mở màn hình Lịch, chọn "Tháng" hoặc "Tuần", chuyển tháng hoặc tuần, đổi bộ lọc
- **Input:** kiểu xem (mặc định Tháng), tháng hoặc tuần (mặc định hiện tại), phân loại, người làm (chỉ Quản lý)
- **Main flow:**
  1. Lấy các việc không bị Hủy có ngày kế hoạch trong tháng hoặc tuần, theo quyền xem.
  2. Kiểu Tuần: xếp theo người làm và ngày; tính tổng số giờ dự kiến của việc đang mở trong từng ô.
  3. Kiểu Tháng: xếp theo ngày, theo BR-33.
- **Output:** kiểu Tuần: bảng 5 cột thứ 2 đến thứ 6; Quản lý thấy một dòng cho mỗi thành viên đang làm, Thành viên chỉ thấy dòng của mình. Ngày nghỉ ghi tên ngày nghỉ ở đầu cột. Ô vượt mức BR-23 có dấu "Quá tải". Kiểu Tháng: lưới ngày của BR-33.
- **Rules applied:** BR-07, BR-10, BR-23, BR-33

### UC-10: Xem dự án
- **Actor:** Thành viên, Quản lý (mọi dự án) (sửa 2026-12-25: trước đây Thành viên chỉ thấy dự án mình tham gia)
- **Trigger:** mở màn hình Dự án, chọn một dự án
- **Input:** trạng thái dự án (mặc định Đang làm)
- **Output:** danh sách dự án (tên, người phụ trách, người tạo, ngày bắt đầu, ngày kết thúc, trạng thái, số việc, số việc trễ hạn, % hoàn thành, số việc đã xong và những người có việc trong dự án (2 mục sau thêm 2026-12-24)); với dự án đã chọn: mọi việc của dự án, gồm việc của người khác.
- **Rules applied:** BR-10, BR-17, BR-36, BR-39, BR-40

### UC-11: Thêm / sửa dự án
- **Actor:** Quản lý, Thành viên (tạo mới; sửa dự án mình tạo) (sửa 2026-12-25: trước đây chỉ Quản lý)
- **Trigger:** bấm "Thêm dự án" hoặc "Sửa dự án", rồi "Lưu"
- **Input:** tên, mô tả, người phụ trách, ngày bắt đầu, ngày kết thúc, trạng thái (chỉ người phụ trách đổi được)
- **Output:** "Đã lưu dự án."
- **Errors / alternative flows:** sai quy tắc thì hiện thông báo và không lưu.
- **Rules applied:** BR-18, BR-39, BR-40

### UC-12: Lập kế hoạch và phân bổ việc trong dự án
- **Actor:** Quản lý, Thành viên (dự án mình tạo) (sửa 2026-12-25: trước đây chỉ Quản lý)
- **Trigger:** thêm hoặc sửa nhiều dòng trong bảng kế hoạch của dự án rồi bấm "Lưu kế hoạch"
- **Input:** mỗi dòng: tên việc, người làm chính, người cùng làm (thêm 2026-12-25), ngày kế hoạch, deadline, ưu tiên, số giờ dự kiến; lý do chung (khi cần theo BR-13)
- **Main flow:**
  1. Kiểm tra mọi dòng.
  2. Dòng mới thành việc loại Dự án, trạng thái Chưa làm; dòng cũ được cập nhật; đổi ngày thì ghi lịch sử.
- **Output:** "Đã lưu kế hoạch: thêm <N> việc, sửa <M> việc."
- **Errors / alternative flows:** có dòng sai thì không lưu dòng nào; hiện danh sách "Dòng <số>: <thông báo>". Bỏ một việc khỏi kế hoạch thì đổi trạng thái việc đó sang Hủy (UC-04).
- **Rules applied:** BR-01, BR-03, BR-05, BR-13, BR-15, BR-22, BR-39, BR-41

### UC-13: Xem việc định kỳ
- **Actor:** Quản lý, Thành viên (chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Trigger:** mở màn hình Việc định kỳ
- **Output:** danh sách khai báo (tên việc, người làm, lặp lại hằng tháng, theo ngày làm việc trong tháng (thêm 2026-12-25) hay hằng tuần, ngày hạn hoặc thứ hạn, ưu tiên, số giờ dự kiến, còn áp dụng), hạn kế tiếp của từng khai báo theo BR-19, BR-44 hoặc BR-38.
- **Rules applied:** BR-19, BR-37, BR-38, BR-44

### UC-14: Thêm / sửa việc định kỳ
- **Actor:** Quản lý
- **Trigger:** thêm hoặc sửa khai báo rồi bấm "Lưu"
- **Input:** các thông tin ở mục 4.6
- **Main flow:**
  1. Kiểm tra và lưu khai báo.
  2. Tạo ngay các việc đã đến lúc hiện của khai báo đó, theo BR-19, BR-44 hoặc BR-38.
- **Output:** "Đã lưu việc định kỳ." và, nếu có, "Đã tạo <N> việc."
- **Errors / alternative flows:** sai quy tắc thì hiện thông báo và không lưu. Thay đổi chỉ áp dụng cho việc sinh ra sau đó; việc đã sinh giữ nguyên.
- **Rules applied:** BR-01, BR-04, BR-19, BR-22, BR-38, BR-44

### UC-15: Tạo việc định kỳ
- **Actor:** Ứng dụng (hằng ngày lúc 06:00); Quản lý (bấm "Tạo việc đến hạn ngay")
- **Main flow:** với mỗi khai báo còn áp dụng, tạo việc còn thiếu theo BR-19, BR-44 hoặc BR-38.
- **Output:** "Đã tạo <N> việc định kỳ." hoặc "Chưa có việc định kỳ nào đến lúc tạo."
- **Rules applied:** BR-04 (khi bấm nút), BR-19, BR-38, BR-44

### UC-16: Xem tổng quan
- **Actor:** Quản lý, Thành viên (chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Trigger:** mở màn hình Tổng quan, đổi bộ lọc
- **Input:** từ ngày, đến ngày theo deadline (mặc định ngày đầu và ngày cuối của tháng này), người làm, phân loại
- **Output:** tổng số việc, hoàn thành, đang mở, trễ hạn, tỷ lệ đúng hạn; số việc theo phân loại; số việc theo người và trạng thái; bảng tổng hợp từng người; danh sách việc trễ hạn (người làm, tên việc, deadline, số ngày trễ, trạng thái, đang chờ, số lần dời).
- **Errors / alternative flows:** từ ngày sau đến ngày: "Từ ngày phải trước hoặc bằng Đến ngày."
- **Rules applied:** BR-10, BR-20, BR-21, BR-37

### UC-17: Xuất Excel
- **Actor:** Quản lý
- **Trigger:** bấm "Xuất Excel" ở màn hình Tổng quan
- **Input:** cùng bộ lọc UC-16
- **Output:** file ở mục 5.
- **Errors / alternative flows:** không có việc nào: "Không có việc nào để xuất. Hãy đổi bộ lọc."
- **Rules applied:** BR-04, BR-20, BR-21

### UC-18: Gửi email buổi sáng
- **Actor:** Ứng dụng (07:30 thứ 2 đến thứ 6, trừ ngày nghỉ đã khai báo); gửi bằng hộp thư của ứng dụng
- **Main flow:**
  1. Với mỗi thành viên đang làm, có email và bật nhận nhắc việc: lấy nhóm Trễ hạn và nhóm Hôm nay (BR-11).
  2. Có ít nhất một việc thì gửi email "[Công việc SO] Việc hôm nay <dd/mm/yyyy>": bảng Trễ hạn (tên việc, deadline, số ngày trễ, trạng thái) và bảng Hôm nay (tên việc, phân loại, deadline, ưu tiên, số giờ dự kiến).
  3. Với mỗi thành viên đang làm, có email và bật nhận tổng hợp: gửi email "[Công việc SO] Tổng hợp team <dd/mm/yyyy>": bảng mỗi người (số việc hôm nay, số việc trễ hạn, tổng giờ dự kiến của việc hôm nay) và bảng mọi việc trễ hạn.
- **Output:** email đã gửi. Bảng dài hơn 200 dòng thì email ghi số dòng còn lại.
- **Errors / alternative flows:** không có việc trễ hạn và việc hôm nay thì không gửi email nhắc việc cho người đó; email tổng hợp vẫn gửi. Ngày nghỉ thì không gửi gì. Một địa chỉ bị lỗi thì vẫn gửi cho những người còn lại.
- **Rules applied:** BR-05, BR-10, BR-11, BR-24

### UC-19: Xem cài đặt
- **Actor:** Quản lý
- **Trigger:** mở màn hình Cài đặt
- **Output:** danh sách thành viên và danh sách ngày nghỉ.
- **Rules applied:** BR-04

### UC-20: Lưu thành viên
- **Actor:** Quản lý
- **Trigger:** thêm hoặc sửa trong bảng thành viên rồi bấm "Lưu thành viên"
- **Input:** các thông tin ở mục 4.1
- **Output:** "Đã lưu danh sách thành viên."
- **Errors / alternative flows:** có dòng sai thì không lưu dòng nào; hiện "Dòng <số>: <thông báo>".
- **Rules applied:** BR-04, BR-25, BR-26, BR-40

### UC-21: Lưu ngày nghỉ
- **Actor:** Quản lý
- **Trigger:** thêm, sửa, bỏ dòng trong bảng ngày nghỉ rồi bấm "Lưu ngày nghỉ"
- **Input:** các thông tin ở mục 4.7
- **Output:** "Đã lưu ngày nghỉ." Việc đã có ngày kế hoạch hoặc deadline trùng ngày nghỉ mới giữ nguyên ngày.
- **Rules applied:** BR-04, BR-27

### UC-22: Thêm đường dẫn vào việc (thêm 2026-12-24)
- **Actor:** người làm việc đó, người tạo việc đó, Quản lý
- **Trigger:** nhập tên và địa chỉ trong ô chi tiết việc rồi bấm "Thêm đường dẫn"
- **Input:** tên gợi nhớ, địa chỉ
- **Output:** đường dẫn mới trong danh sách của việc. Địa chỉ web thì bấm là mở; đường dẫn thư mục thì hiện để chép ra và mở trên máy.
- **Errors / alternative flows:** sai quy tắc thì hiện thông báo và không lưu.
- **Rules applied:** BR-28, BR-29

### UC-23: Gỡ đường dẫn (thêm 2026-12-24)
- **Actor:** người đã thêm đường dẫn đó, Quản lý
- **Trigger:** bấm "Gỡ" cạnh đường dẫn
- **Output:** đường dẫn không còn trong danh sách; file gốc không bị ảnh hưởng.
- **Rules applied:** BR-29

## 7. Business rules (Quy tắc nghiệp vụ)
| ID | Rule | Error message shown to user (VI) |
|---|---|---|
| BR-01 | Tên việc bắt buộc, 3-200 ký tự (khai báo việc định kỳ: 3-180 ký tự) | Tên việc phải có từ 3 đến 200 ký tự (việc định kỳ tối đa 180 ký tự). |
| BR-02 | Phân loại bắt buộc. Loại Dự án phải chọn dự án đang ở trạng thái Đang làm; loại Phát sinh không có dự án. Loại Định kỳ chỉ do UC-14, UC-15 tạo ra, không chọn tay và không đổi sang loại khác | Hãy chọn dự án đang làm cho việc loại Dự án. |
| BR-03 | Thành viên chỉ thêm việc cho chính mình, và chỉ thêm vào dự án mình tham gia; trong dự án mình tạo thì giao được cho Thành viên khác theo BR-39 (sửa 2026-12-25). Quản lý giao cho mọi thành viên đang làm. Người làm phải là thành viên đang làm | Bạn chỉ được thêm việc cho mình, trong dự án mình tham gia. |
| BR-04 | Chỉ Quản lý và Quản trị viên được: lập kế hoạch và sửa dự án của người khác (dự án mình tạo: BR-39) (sửa 2026-12-25), khai báo việc định kỳ, xuất Excel, sửa cài đặt (sửa 2026-12-24: xem tổng quan chuyển sang BR-37) | Chỉ sếp hoặc trưởng team được làm việc này. |
| BR-05 | Ngày làm việc là thứ 2 đến thứ 6 và không nằm trong danh sách ngày nghỉ. Ngày kế hoạch mới nhập hoặc mới đổi phải là ngày làm việc | Ngày <dd/mm/yyyy> không phải ngày làm việc. Hãy chọn ngày khác. |
| BR-06 | Khi thêm việc, deadline phải bằng hoặc sau ngày kế hoạch | Deadline phải bằng hoặc sau ngày kế hoạch. |
| BR-07 | Bảng việc, Lịch, Dự án: Quản lý xem mọi việc; Thành viên xem việc của mình; ở màn hình Dự án xem mọi việc của mọi dự án (BR-39) (sửa 2026-12-25). Ghi chú: Thành viên chỉ viết được ở việc của mình và việc của dự án mình tham gia hoặc mình tạo. Chi tiết của việc khác: xem theo BR-37 (sửa 2026-12-24) | Bạn không có quyền xem việc này. |
| BR-08 | Quyền sửa: Quản lý sửa mọi thông tin của mọi việc. Thành viên với việc tự thêm: sửa mọi thông tin trừ người làm. Thành viên với việc được giao: chỉ đổi ngày kế hoạch, trạng thái, đang chờ ai. Thành viên không sửa việc của người khác, trừ việc trong dự án mình tạo (BR-39) (sửa 2026-12-25) | Bạn không được sửa thông tin này. Hãy nhờ sếp hoặc trưởng team. |
| BR-09 | Người làm tự chuyển sang Hoàn thành, không cần xác nhận. Chuyển sang Hủy: Quản lý với mọi việc, Thành viên chỉ với việc tự thêm và việc trong dự án mình tạo (BR-39) (sửa 2026-12-25). Mở lại việc Đã Hủy: cùng quyền như khi Hủy | Việc được giao chỉ sếp hoặc trưởng team được hủy hoặc mở lại sau khi hủy. |
| BR-10 | Trễ hạn khi việc đang mở và deadline < hôm nay. Số ngày trễ = hôm nay − deadline, tính theo ngày lịch | - |
| BR-11 | Mỗi việc vào đúng một nhóm, xét lần lượt: Đã xong (Hoàn thành hoặc Hủy); Trễ hạn (BR-10); Hôm nay (ngày kế hoạch ≤ hôm nay, hoặc deadline = hôm nay); Tuần này (ngày kế hoạch từ ngày mai đến Chủ nhật tuần này); Sắp tới (còn lại). Trong nhóm sắp theo deadline tăng dần, rồi ưu tiên Cao, Trung bình, Thấp. Nhóm Đã xong chỉ hiện việc có deadline trong 30 ngày gần nhất hoặc sau hôm nay | - |
| BR-12 | "Lùi 1 ngày" = ngày làm việc kế tiếp sau ngày kế hoạch. "Sớm 1 ngày" = ngày làm việc liền trước. "Sang tuần sau" = ngày kế hoạch + 7 ngày; nếu không phải ngày làm việc thì lấy ngày làm việc kế tiếp. Chọn ngày = đúng ngày đã chọn | - |
| BR-13 | Dời ngày kế hoạch sang một ngày sau deadline thì vẫn cho, nhưng bắt buộc có lý do 3-500 ký tự. Các trường hợp khác không cần lý do | Ngày mới nằm sau deadline. Hãy ghi lý do (từ 3 đến 500 ký tự). |
| BR-14 | Không dời ngày việc Hoàn thành hoặc Hủy | Việc '<tên việc>' đã xong hoặc đã hủy nên không dời ngày được. |
| BR-15 | Mỗi lần ngày kế hoạch hoặc deadline thay đổi thì ghi một dòng lịch sử. Số lần dời = số dòng loại Ngày kế hoạch chưa bị hoàn tác | - |
| BR-16 | Chỉ hoàn tác được lần dời gần nhất của chính mình trong hôm nay, và khi ngày kế hoạch của các việc đó chưa bị đổi tiếp | Không có lần dời nào để hoàn tác, hoặc ngày của việc đã được đổi tiếp. |
| BR-17 | % hoàn thành dự án = số việc Hoàn thành / số việc không bị Hủy × 100, làm tròn đến số nguyên; chưa có việc nào thì 0 | - |
| BR-18 | Tên dự án bắt buộc, 3-200 ký tự, không trùng (không phân biệt hoa thường); ngày kết thúc ≥ ngày bắt đầu; chỉ chuyển sang Hoàn thành hoặc Hủy khi không còn việc đang mở | Tên dự án phải có từ 3 đến 200 ký tự và không trùng; ngày kết thúc không trước ngày bắt đầu; dự án còn việc đang mở thì chưa đóng được. |
| BR-19 | Việc định kỳ của tháng T: hạn gốc = ngày `due_day` của tháng T, tháng không có ngày đó thì lấy ngày cuối tháng; hạn gốc không phải ngày làm việc thì deadline là ngày làm việc liền trước. Việc được tạo khi hôm nay từ (deadline − 15 ngày lịch) đến deadline. Mỗi khai báo chỉ có một việc cho mỗi tháng T, kể cả khi việc đó đã Hủy. Tên việc = tên khai báo + " tháng MM/YYYY". Ngày kế hoạch = deadline. `due_day` là số nguyên 1-31 | Ngày hạn hằng tháng phải từ 1 đến 31. |
| BR-20 | Tổng quan tính trên các việc không bị Hủy có deadline trong khoảng đã chọn, gồm: tổng số việc, Hoàn thành, đang mở, trễ hạn (BR-10), số việc theo phân loại, tổng số giờ dự kiến (việc trống số giờ tính là 0) | - |
| BR-21 | Tỷ lệ đúng hạn = số việc Hoàn thành có ngày hoàn thành ≤ deadline / (số việc Hoàn thành + số việc trễ hạn) × 100, 1 chữ số lẻ; mẫu số bằng 0 thì hiện "-" | - |
| BR-22 | Số giờ dự kiến để trống, hoặc lớn hơn 0 và không quá 200 | Số giờ dự kiến phải lớn hơn 0 và không quá 200. |
| BR-23 | Quá tải khi tổng số giờ dự kiến của các việc đang mở của một người trong một ngày kế hoạch lớn hơn 8 giờ | - |
| BR-24 | Chỉ gửi email cho thành viên đang làm và có email. Nhắc việc theo `receives_reminder`, tổng hợp theo `receives_summary` | - |
| BR-25 | Tên đăng nhập bắt buộc và không trùng; họ tên bắt buộc; email nếu có phải đúng dạng; thứ tự từ 1 đến 999 | Tên đăng nhập và họ tên bắt buộc, tên đăng nhập không trùng, email đúng dạng, thứ tự từ 1 đến 999. |
| BR-26 | Không xóa thành viên; chỉ chuyển sang không còn làm. Chỉ chuyển được khi người đó không còn việc đang mở và không còn khai báo định kỳ đang áp dụng | <Họ tên> còn <N> việc đang mở hoặc việc định kỳ. Hãy giao lại cho người khác trước. |
| BR-27 | Ngày nghỉ bắt buộc có ngày và tên, tên tối đa 100 ký tự, ngày không trùng | Ngày nghỉ phải có ngày và tên, và không được trùng ngày. |
| BR-28 | Đường dẫn: tên 1-100 ký tự; địa chỉ tối đa 2000 ký tự, bắt đầu bằng `http://`, `https://`, ổ đĩa (`D:\`) hoặc `\\`; mỗi việc tối đa 20 đường dẫn | Hãy nhập tên (tối đa 100 ký tự) và địa chỉ bắt đầu bằng http://, https://, ổ đĩa (ví dụ D:\) hoặc \\. Mỗi việc tối đa 20 đường dẫn. |
| BR-29 | Thêm đường dẫn: người làm, người tạo việc, Quản lý. Gỡ: người đã thêm, Quản lý | Bạn không được thêm hoặc gỡ đường dẫn này. |
| BR-30 | (thêm 2026-12-24) Phạm vi Bảng việc: Thành viên luôn chỉ thấy việc của mình. Quản lý mặc định thấy việc của mọi thành viên, lọc được còn một người | - |
| BR-31 | (thêm 2026-12-24) Nút trạng thái trên thẻ, bấm một lần là đổi: Chưa làm có "Bắt đầu" (sang Đang làm) và "Xong" (sang Hoàn thành); Đang làm có "Chờ" (sang Chờ người khác) và "Xong"; Chờ người khác có "Làm tiếp" (sang Đang làm) và "Xong"; Hoàn thành có "Mở lại" (sang Đang làm). Chỉ hiện khi người xem được đổi trạng thái việc đó theo BR-08 | - |
| BR-32 | (thêm 2026-12-24) Số tóm tắt của Bảng việc: trễ hạn (BR-10); hạn hôm nay (việc đang mở có deadline = hôm nay); đang chờ người khác; đã xong (việc Hoàn thành đang hiện theo BR-11). Tính theo người đang lọc, không đổi khi lọc phân loại hoặc tìm tên việc | - |
| BR-33 | (thêm 2026-12-24) Lịch tháng: cột thứ 2 đến thứ 6, đủ các tuần có ngày làm việc của tháng; việc nằm ở ngày kế hoạch; ngày của tháng khác hiện mờ; hôm nay được đánh dấu; ngày nghỉ ghi tên. Mỗi ngày hiện 4 việc đầu, nhiều hơn thì có nút "+<N> việc nữa" để xem hết. Quản lý thấy tên người trước tên việc | - |
| BR-34 | (thêm 2026-12-24) Cả team hôm nay, mỗi thành viên đang làm một dòng: việc nhóm Trễ hạn và nhóm Hôm nay (BR-11); số giờ = tổng số giờ dự kiến của việc đang mở có ngày kế hoạch hôm nay, so với 8 giờ, quá tải theo BR-23; số việc trễ hạn; số việc đang mở | - |
| BR-35 | (thêm 2026-12-24) Mỗi cột thẻ hiện 15 việc đầu, bấm "Xem thêm" thì hiện thêm 15 việc. Số ở đầu cột luôn là tổng số việc. Thứ tự thẻ: deadline tăng dần, rồi ưu tiên Cao, Trung bình, Thấp | - |
| BR-36 | (thêm 2026-12-24) Tiến độ theo tuần của dự án: mỗi việc không bị Hủy một dòng, mỗi cột một tuần (ghi ngày thứ 2), tuần này được đánh dấu. Ô được tô khi tuần đó có ngày nằm từ ngày kế hoạch đến deadline (ngày kế hoạch sau deadline thì chỉ tô tuần của ngày kế hoạch) và ghi trạng thái, trễ hạn thì ghi "Trễ" màu đỏ. Hiện 6 tuần liền nhau, bắt đầu từ tuần trước tuần này; dự án chưa bắt đầu thì từ tuần của ngày bắt đầu, dự án đã qua ngày kết thúc thì 6 tuần cuối; có nút xem các tuần trước và sau. Hiện 15 việc đầu theo ngày kế hoạch, bấm "Xem thêm" thì hiện thêm 15 việc | - |
| BR-37 | (thêm 2026-12-24) Mọi thành viên đang làm xem được, không sửa được: Cả team, danh sách Việc định kỳ, Tổng quan của cả team, và chi tiết mọi việc mở từ các màn hình này. Người chưa có trong danh sách thành viên thì không xem được | Bạn chưa có trong danh sách thành viên. Hãy nhờ trưởng team thêm ở màn hình Cài đặt. |
| BR-38 | (thêm 2026-12-24) Việc định kỳ hằng tuần: hạn gốc = thứ đã chọn của tuần; hạn gốc không phải ngày làm việc thì deadline là ngày làm việc liền trước trong cùng tuần; trước đó trong tuần không còn ngày làm việc thì lấy ngày làm việc đầu tiên sau đó trong tuần; cả tuần nghỉ thì tuần đó không có việc. Việc được tạo khi hôm nay từ (deadline − 6 ngày lịch) đến deadline. Mỗi khai báo chỉ có một việc cho mỗi tuần, kể cả khi việc đó đã Hủy. Tên việc = tên khai báo + " tuần dd/mm/yyyy" (ngày thứ 2 của tuần). Ngày kế hoạch = deadline. Phân loại, người làm, ưu tiên, số giờ như BR-19 | Hãy chọn thứ là hạn mỗi tuần, từ thứ 2 đến thứ 6. |
| BR-39 | (thêm 2026-12-25) Dự án với Thành viên đang làm: xem mọi dự án và mọi việc trong đó; tạo dự án mới; với dự án do chính mình tạo thì sửa tên, mô tả, ngày, lập kế hoạch, giao việc cho mình và cho Thành viên khác (một hoặc nhiều người, BR-41), sửa mọi thông tin, đổi người làm, hủy, mở lại việc trong dự án đó. Không giao việc cho người được đánh dấu Trưởng phòng / Trưởng team và không sửa việc của những người này. Với dự án của người khác: chỉ xem, tự đổi việc của mình theo BR-08 và tự thêm việc cho mình theo BR-03. Quản lý làm được mọi điều trên với mọi dự án | Chỉ người tạo dự án, sếp hoặc trưởng team được làm việc này. / Bạn chỉ giao được việc cho mình và cho nhân viên, trong dự án mình tạo. |
| BR-40 | (thêm 2026-12-25) Người phụ trách dự án: bắt buộc chọn khi tạo hoặc sửa dự án, là thành viên đang làm được đánh dấu Trưởng phòng / Trưởng team; người tạo không tự thành người phụ trách. Chỉ người phụ trách được chuyển dự án sang Hoàn thành, Hủy hoặc mở lại. Chỉ Quản lý được đổi người phụ trách của dự án đã có. Dự án có từ trước chưa có người phụ trách: hiện "Chưa chọn người phụ trách", Quản lý chọn; trong lúc chưa chọn thì Quản lý đóng được. Người đang phụ trách dự án Đang làm thì không bỏ được dấu Trưởng phòng / Trưởng team và không chuyển sang không còn làm | Hãy chọn người phụ trách là trưởng phòng hoặc trưởng team. / Chỉ người phụ trách dự án được đóng hoặc mở lại dự án. / <Họ tên> đang phụ trách <N> dự án. Hãy đổi người phụ trách trước. |
| BR-41 | (thêm 2026-12-25) Giao một việc cho nhiều người: việc loại Dự án có một người làm chính và có thể có nhiều người cùng làm; đây vẫn là một việc, một trạng thái, một ngày kế hoạch, một deadline. Người cùng làm có quyền như người làm được giao việc: đổi trạng thái, ngày kế hoạch, đang chờ ai, viết ghi chú, thêm đường dẫn; ai bấm Hoàn thành thì việc xong cho cả nhóm. Chọn hoặc bớt người cùng làm: Quản lý với mọi thành viên đang làm; người tạo dự án chỉ với Thành viên không được đánh dấu Trưởng phòng / Trưởng team (BR-39). Đổi việc sang loại khác Dự án thì bỏ người cùng làm. Việc tính là của từng người trong nhóm ở: Bảng việc, Lịch, Cả team, email buổi sáng, dự án mình tham gia (BR-07), bảng từng người ở Tổng quan, không còn làm (BR-26). Số giờ dự kiến tính đủ cho từng người. Các số chung (4 số tóm tắt của cả team, dòng Cả team ở Tổng quan, số việc của dự án, email tổng hợp phần việc trễ) chỉ tính việc đó một lần | Người cùng làm phải là thành viên đang làm, không trùng với người làm chính. |
| BR-42 | (thêm 2026-12-25) Chia nhỏ việc: mọi loại việc có thể có tối đa 30 bước; mỗi bước có tên, có thể có người làm (trong nhóm làm việc đó) và hạn. Ai được đổi trạng thái việc theo BR-08, BR-39, BR-41 thì được thêm, sửa, xóa, đổi thứ tự, tick xong và bỏ tick mọi bước của việc. Chỉ khi việc đang mở. Tick một bước khi việc Chưa làm thì việc thành Đang làm. Xong hết các bước không tự kết thúc việc. Chuyển việc sang Hoàn thành khi còn bước chưa xong thì phải xác nhận; các bước đó giữ nguyên là chưa xong. Thẻ việc hiện số bước đã xong và bước chưa xong đầu tiên. Bước không tính vào % dự án, số giờ, Lịch, Tổng quan. Người làm bước không còn trong nhóm thì bước đó hiện là chưa có người | Mỗi bước phải có tên từ 2 đến 200 ký tự, người làm thuộc nhóm làm việc này; mỗi việc tối đa 30 bước. / Việc đã xong hoặc đã hủy. Hãy mở lại việc trước khi sửa các bước. / Việc "<tên>" còn <N> bước chưa xong. |
| BR-43 | (thêm 2026-12-25) Tiến trình của việc gồm ghi chú do mọi người viết và các dòng ứng dụng tự ghi khi tick hoặc bỏ tick một bước: tên người, ngày giờ, tên bước. Không sửa, không xóa. Ghi chú đã có giữ nguyên | - |
| BR-44 | (thêm 2026-12-25) Việc định kỳ theo ngày làm việc trong tháng: deadline của tháng T = ngày làm việc thứ N của tháng T, N = `due_working_day`, đếm từ ngày 1 của tháng, bỏ qua thứ 7, Chủ nhật và ngày nghỉ (4.7). Tháng có ít hơn N ngày làm việc thì lấy ngày làm việc cuối cùng của tháng. Thời điểm tạo (trước deadline 15 ngày lịch), mỗi khai báo một việc cho mỗi tháng kể cả việc đã Hủy, tên việc, ngày kế hoạch: như BR-19. Khai báo đổi từ Hằng tháng sang cách này thì tháng đã có việc không tạo thêm. Ngày nghỉ thêm sau khi việc đã tạo thì hạn của việc đó giữ nguyên | Ngày làm việc thứ mấy của tháng phải từ 1 đến 20. |

## 8. Screens (Màn hình) - each screen becomes ONE page
### Giao diện đã chốt (UI concept)
Chốt ngày 2026-12-24 ("ok" cho toàn bộ đề xuất; phần đường dẫn do người dùng yêu cầu thêm).
Sửa ngày 2026-12-24 theo bản mẫu người dùng đã xem ("giao diện theo bản mẫu"): menu, Bảng việc, Lịch, Dự án, Cả team, Việc
định kỳ như mô tả ở Screen 1, 2, 3, 4, 7; các dòng dưới đây có chữ "(cũ)" chỉ còn đúng cho phần được nêu trong ngoặc.
- **Chốt thêm 2026-12-24 ("ok" cho toàn bộ đề xuất):** màu phân loại: Phát sinh cam, Định kỳ xanh dương, Dự án tím, đỏ chỉ dành cho trễ hạn và quá tải; bấm "Chờ" trên thẻ là đổi ngay, ghi đang chờ ai trong chi tiết việc; mở một dự án thì tiến độ theo tuần ở trên, các thẻ việc ở dưới, cùng một trang; Cả team mỗi người một dòng.
- **Menu:** mỗi màn hình một mục, 2 nhóm: "Công việc" (Bảng việc, Lịch, Dự án), "Quản lý" (Cả team, Việc định kỳ, Tổng quan, Cài đặt). (sửa 2026-12-24: trước đây là Việc của tôi, Lịch tuần, chưa có Cả team)
- **Dùng chung:** thêm việc và xem chi tiết việc mở trong cửa sổ nhỏ ngay trên màn hình. Cửa sổ chi tiết có: Thông tin, Các bước (thêm 2026-12-25), Tiến trình (sửa 2026-12-25: trước đây là Ghi chú), Đường dẫn, Lịch sử đổi ngày. Chỉ hỏi lại khi chuyển việc sang Hủy; dời ngày không hỏi lại vì có "Hoàn tác". Dời quá deadline thì hiện cửa sổ nhỏ xin lý do.
- **Việc của tôi (cũ, nay là cách xem "Dạng bảng" của Bảng việc):** bộ lọc và nút "Thêm việc"; 4 ô số; hàng nút dời ngày, Hoàn tác, đổi trạng thái; bảng tick chọn việc theo nhóm, cột Tên việc, Phân loại, Dự án, Ngày kế hoạch, Deadline, Trạng thái, Ưu tiên, Số giờ dự kiến, Đang chờ, Số lần dời; công tắc "Sửa ngày trong bảng" để sửa ngày kế hoạch trong ô rồi bấm "Lưu".
- **Lịch tuần (cũ, nay là kiểu xem "Tuần" của Lịch):** nút chuyển tuần, bộ lọc; hàng nút dời ngày; lưới mỗi người một dòng, 5 cột thứ 2 đến thứ 6, mỗi việc có ô tick và bấm vào tên để xem chi tiết.
- **Dự án (cũ, bảng dự án nay là các thẻ dự án):** lọc trạng thái, nút "Thêm dự án"; bảng dự án chọn một dòng; bảng kế hoạch gõ nhiều dòng trong ô như Excel và "Lưu kế hoạch"; Thành viên thấy bảng chỉ xem, tick việc của mình để dời ngày, đổi trạng thái.
- **Việc định kỳ:** danh sách khai báo, mỗi dòng có nút "Sửa" mở cửa sổ nhỏ (sửa 2026-12-24: trước đây là bảng chọn một dòng); nút "Thêm việc định kỳ", "Tạo việc đến hạn ngay".
- **Tổng quan:** bộ lọc và "Xuất Excel"; 5 ô số; biểu đồ tròn tỷ trọng theo phân loại, biểu đồ cột chồng số việc theo người và trạng thái; bảng từng người; bảng việc trễ hạn.
- **Cài đặt:** bảng thành viên và bảng ngày nghỉ sửa trong ô, mỗi bảng một nút Lưu.

Quyền mở màn hình: Screen 1, 2, 3, 4, 5, 7 cấp cho cả 5 người; Screen 6 chỉ cấp cho sếp và trưởng team (sửa 2026-12-24: trước đây Screen 4, 5, 7 cũng chỉ cho sếp và trưởng team).

### Screen 1: Bảng việc (landing page)
(sửa 2026-12-24: trước đây là màn hình "Việc của tôi", chỉ có bảng dòng)
- **Purpose:** thấy ngay việc nào chưa làm, đang làm, đang chờ, đã xong; Quản lý thấy của cả team, Thành viên thấy của mình.
- **Blocks / widgets:**
  - Tiêu đề nhỏ: "Việc của cả team" (Quản lý), "Việc của <họ tên>" khi lọc một người, "Việc của tôi" (Thành viên); nút "Thêm việc", "Hoàn tác".
  - Số tóm tắt BR-32: Trễ hạn, Hạn hôm nay, Đang chờ người khác, Đã xong.
  - Cách xem: Theo trạng thái (mặc định), Theo hạn, Theo người (chỉ Quản lý), Dạng bảng.
  - Bộ lọc: Phân loại, Người làm (chỉ Quản lý, mặc định Tất cả), tìm tên việc.
  - Theo trạng thái: 4 cột Chưa làm, Đang làm, Chờ người khác, Hoàn thành. Theo hạn: 4 cột Trễ hạn, Hôm nay, Tuần này, Sắp tới. Theo người: mỗi thành viên đang làm một cột gồm việc đang mở, đầu cột ghi "<số giờ>/8 giờ hôm nay" (BR-34). Việc đã Hủy chỉ có ở Dạng bảng.
  - Mỗi thẻ: phân loại, "Ưu tiên cao" (chỉ khi Cao và chưa xong), tên việc (bấm để xem chi tiết), dự án, "Đang chờ: ...", hạn ("Trễ <N> ngày" chữ đỏ / "Hạn hôm nay" / "Hạn dd/mm" / "Đã xong"), người làm, "<x>/<y> bước xong" kèm thanh và "Đang ở: <bước>" khi việc có bước (thêm 2026-12-25) (BR-42), "Làm dd/mm" kèm nút "−" và "+" (chỉ việc đang mở), nút trạng thái BR-31.
  - Nút "Thêm việc" ở cuối cột Chưa làm và cuối cột từng người (điền sẵn người làm).
  - Dạng bảng: bảng tick chọn nhiều việc theo nhóm BR-11 như trước, cột: Tên việc, Người làm (chỉ Quản lý), Phân loại, Dự án, Ngày kế hoạch, Deadline, Trạng thái, Ưu tiên, Số giờ dự kiến, Đang chờ, Số lần dời; lọc Trạng thái; hàng nút dời ngày, đổi trạng thái (gồm Hủy); công tắc "Sửa ngày trong bảng".
  - Khi trống: "Chưa có việc nào."; cột trống ghi "Không có việc".
  - Chi tiết việc đã chọn: thông tin, đường dẫn, ghi chú, lịch sử đổi ngày.
- **Actions:** mở màn hình, lọc, đổi cách xem -> UC-01; "Thêm việc" -> UC-02; bấm tên việc -> UC-08; "Lưu" trong chi tiết -> UC-03; nút trạng thái trên thẻ, "Đổi trạng thái" -> UC-04; "−", "+", "Lùi 1 ngày", "Sớm 1 ngày", "Sang tuần sau", "Dời", "Lưu" ngày sửa trong bảng -> UC-05; "Hoàn tác" -> UC-06; "Gửi ghi chú" -> UC-07; "Thêm đường dẫn" -> UC-22; "Gỡ" -> UC-23 (có ở mọi cửa sổ chi tiết việc, gồm Screen 2, 3 và 7).

### Screen 2: Lịch
(sửa 2026-12-24: trước đây là màn hình "Lịch tuần", chỉ có kiểu Tuần)
- **Purpose:** xem việc nào rơi vào ngày nào trong tháng; xem ai quá tải, ai còn trống trong tuần; dời ngày nhanh.
- **Blocks / widgets:**
  - Kiểu xem: Tháng (mặc định), Tuần; bộ lọc Phân loại, Người làm (chỉ Quản lý).
  - Tháng: "Tháng trước", "Hôm nay", "Tháng sau"; lưới ngày theo BR-33, việc có màu theo phân loại, chữ đỏ khi trễ hạn hoặc sau deadline, gạch ngang khi Hoàn thành; bấm tên việc để xem chi tiết. Khi trống: "Tháng này chưa có việc nào."
  - Tuần: "Tuần trước", "Tuần này", "Tuần sau"; mỗi người một dòng, 5 cột thứ 2 đến thứ 6 có ngày; hôm nay được đánh dấu; mỗi việc ghi tên, trạng thái, deadline, màu theo phân loại, chữ đỏ khi trễ hạn hoặc sau deadline; mỗi ô có tổng giờ dự kiến và dấu "Quá tải" (BR-23). Tick một hoặc nhiều việc để dời ngày hoặc đổi trạng thái. Khi trống: "Tuần này chưa có việc nào."
- **Actions:** mở, đổi kiểu xem, đổi tháng, đổi tuần, lọc -> UC-09; các nút dời ngày -> UC-05; "Hoàn tác" -> UC-06; "Đổi trạng thái" -> UC-04; chọn một việc -> UC-08, sửa -> UC-03, "Gửi ghi chú" -> UC-07; "Thêm việc" -> UC-02.

### Screen 3: Dự án
(sửa 2026-12-24: trước đây danh sách dự án là bảng, chưa có tiến độ theo tuần và thẻ việc)
- **Purpose:** lập kế hoạch dự án, phân bổ việc, theo dõi tiến độ.
- **Blocks / widgets:**
  - Bộ lọc: Trạng thái dự án (mặc định Đang làm).
  - Danh sách dự án, mỗi dự án một thẻ: Tên, Người phụ trách (sửa 2026-12-25), Ngày bắt đầu - Ngày kết thúc, Trạng thái, thanh % hoàn thành, "<x>/<y> việc xong", người tham gia, số việc trễ hạn; bấm "Xem" để chọn. Khi trống: "Chưa có dự án nào."
  - Nút "Thêm dự án" cho mọi người (sửa 2026-12-25: trước đây chỉ Quản lý). Cửa sổ có ô Người phụ trách, chọn trong các Trưởng phòng / Trưởng team; chưa đánh dấu ai thì ghi "Chưa có trưởng phòng / trưởng team nào. Hãy nhờ sếp hoặc trưởng team đánh dấu ở màn hình Cài đặt."
  - Dự án đã chọn: người phụ trách, người tạo, mô tả, tiến độ, và 3 phần:
    - Bảng việc: "Tiến độ theo tuần" (BR-36; dưới tên việc ghi người làm, ngày kế hoạch và deadline; bấm tên việc để xem chi tiết) và các thẻ việc theo trạng thái như Screen 1; Quản lý và người tạo dự án có nút "Giao việc trong dự án", chọn Người làm chính và Người cùng làm (BR-41) (sửa 2026-12-25) (cửa sổ Thêm việc, điền sẵn dự án).
    - Kế hoạch (Quản lý và người tạo dự án) (sửa 2026-12-25: trước đây chỉ Quản lý): bảng kế hoạch sửa trong ô như trước (Tên việc, Người làm, Người cùng làm (thêm 2026-12-25), Ngày kế hoạch, Deadline, Trạng thái, Ưu tiên, Số giờ dự kiến).
    - Dời nhiều việc: bảng tick chọn việc và hàng nút dời ngày, đổi trạng thái như trước; Thành viên đổi được việc của mình và việc trong dự án mình tạo. Nút "Sửa dự án": Quản lý và người tạo; ô Trạng thái chỉ người phụ trách đổi được.
- **Actions:** mở, chọn dự án -> UC-10; "Thêm dự án", "Sửa dự án" -> UC-11; "Lưu kế hoạch" -> UC-12; "Giao việc trong dự án" -> UC-02; "−", "+", các nút dời ngày -> UC-05; "Hoàn tác" -> UC-06; nút trạng thái trên thẻ, "Đổi trạng thái" -> UC-04; bấm tên việc -> UC-08, "Gửi ghi chú" -> UC-07.

### Screen 4: Việc định kỳ (Thành viên chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Purpose:** khai báo một lần, mỗi tuần hoặc mỗi tháng tự có việc.
- **Blocks / widgets:** danh sách khai báo, mỗi khai báo một dòng (sửa 2026-12-24: trước đây là bảng): Tên việc, Người làm, Lặp lại ("Ngày 5 hằng tháng", "Ngày làm việc thứ 2 hằng tháng" (thêm 2026-12-25) hoặc "Thứ 6 hằng tuần") (sửa 2026-12-24), Hạn kế tiếp, Ưu tiên, Số giờ dự kiến, "Ngừng áp dụng" khi không còn áp dụng, nút "Sửa"; ô nhập khai báo: chọn Hằng tháng thì nhập ngày 1-31, chọn Ngày làm việc trong tháng thì nhập ngày làm việc thứ mấy 1-20 (thêm 2026-12-25), chọn Hằng tuần thì chọn thứ 2 đến thứ 6. Thành viên không có nút "Thêm việc định kỳ", "Tạo việc đến hạn ngay", "Sửa". Khi trống: "Chưa có việc định kỳ nào. Hãy thêm việc đầu tiên."
- **Actions:** mở -> UC-13; "Lưu" -> UC-14; "Tạo việc đến hạn ngay" -> UC-15.

### Screen 5: Tổng quan (Thành viên chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Purpose:** nhìn nhanh tình hình cả team. Thành viên không có nút "Xuất Excel".
- **Blocks / widgets:**
  - Bộ lọc: Từ ngày, Đến ngày (mặc định tháng này), Người làm, Phân loại.
  - Số tổng: Tổng số việc, Hoàn thành, Đang mở, Trễ hạn, Tỷ lệ đúng hạn.
  - Biểu đồ: tỷ trọng theo phân loại; số việc theo người và trạng thái.
  - Bảng tổng hợp từng người (cột như sheet `Tong hop`) và bảng việc trễ hạn (UC-16). Khi trống: "Không có việc nào trong khoảng ngày này."
- **Actions:** mở, lọc -> UC-16; "Xuất Excel" -> UC-17.

### Screen 6: Cài đặt (chỉ Quản lý)
- **Purpose:** quản lý thành viên, người nhận email và ngày nghỉ.
- **Blocks / widgets:** bảng thành viên (các cột mục 4.1, thêm cột "Trưởng phòng / Trưởng team" 2026-12-25); bảng ngày nghỉ (Ngày, Tên ngày nghỉ); dòng ghi chú "Email nhắc việc gửi lúc 07:30, thứ 2 đến thứ 6, trừ ngày nghỉ." (UC-18).
- **Actions:** mở -> UC-19; "Lưu thành viên" -> UC-20; "Lưu ngày nghỉ" -> UC-21.

### Screen 7: Cả team (thêm 2026-12-24) (Thành viên chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Purpose:** sáng mở ra biết hôm nay ai làm gì, ai quá tải, ai đang trễ.
- **Blocks / widgets:** mỗi thành viên đang làm một dòng, theo thứ tự ở Cài đặt: họ tên; việc hôm nay (bấm tên việc để xem chi tiết, việc trễ hạn chữ đỏ); thanh "<số giờ>/8 giờ" và dấu "Quá tải"; số việc trễ hạn; số việc đang mở (BR-34). Người không có việc: "Hôm nay chưa có việc". Chưa có thành viên: "Chưa có thành viên nào." Thành viên bấm tên việc của người khác thì xem được chi tiết, ghi chú, đường dẫn, lịch sử, không có nút sửa hay ô viết ghi chú.
- **Actions:** mở -> UC-01; bấm tên việc -> UC-08.

## 9. Acceptance criteria (Tiêu chí nghiệm thu)
Hôm nay trong các ví dụ là thứ 5, 24/12/2026, trừ khi ghi khác.

- [x] AC-01 (UC-01, BR-11): Given việc A deadline 23/12, việc B kế hoạch 24/12 deadline 28/12, việc C kế hoạch 25/12, việc D kế hoạch 28/12, đều đang mở, When mở Việc của tôi, Then A ở Trễ hạn, B ở Hôm nay, C ở Tuần này, D ở Sắp tới.
- [x] AC-02 (UC-01): Given người đăng nhập chưa có trong danh sách thành viên, When mở Việc của tôi, Then hiện "Bạn chưa có trong danh sách thành viên. Hãy nhờ trưởng team thêm ở màn hình Cài đặt."
- [x] AC-03 (UC-02, BR-03): Given Thành viên thêm việc Phát sinh, When lưu, Then người làm là chính họ và trạng thái là Chưa làm.
- [x] AC-04 (UC-02, BR-06): Given ngày kế hoạch 28/12, deadline 25/12, When lưu việc mới, Then báo "Deadline phải bằng hoặc sau ngày kế hoạch." và không lưu.
- [x] AC-05 (UC-02, BR-02): Given phân loại Dự án, không chọn dự án, When lưu, Then báo "Hãy chọn dự án đang làm cho việc loại Dự án."
- [x] AC-06 (UC-02, BR-05): Given ngày kế hoạch thứ 7, 26/12/2026, When lưu, Then báo "Ngày 26/12/2026 không phải ngày làm việc. Hãy chọn ngày khác."
- [x] AC-07 (UC-03, BR-08): Given việc được giao, When Thành viên đổi deadline, Then báo không được sửa và deadline giữ nguyên; When Quản lý đổi, Then lưu được và có một dòng lịch sử loại Deadline.
- [x] AC-08 (UC-03, BR-08): Given việc tự thêm, When Thành viên đổi deadline, Then lưu được.
- [x] AC-09 (UC-04, BR-09): Given việc được giao, When Thành viên bấm Hoàn thành, Then việc thành Hoàn thành, ngày hoàn thành 24/12/2026, không cần ai xác nhận.
- [x] AC-10 (UC-04, BR-09): Given việc được giao, When Thành viên chọn Hủy, Then báo lỗi BR-09 và trạng thái giữ nguyên.
- [x] AC-11 (UC-05, BR-12): Given việc kế hoạch thứ 6, 25/12/2026, When bấm "Lùi 1 ngày", Then ngày mới là thứ 2, 28/12/2026.
- [x] AC-12 (UC-05, BR-12): Given 01/01/2027 là ngày nghỉ và việc kế hoạch 25/12/2026 deadline 15/01/2027, When bấm "Sang tuần sau", Then ngày mới là thứ 2, 04/01/2027.
- [x] AC-13 (UC-05, BR-13): Given deadline 25/12, When dời sang 28/12 không ghi lý do, Then báo "Ngày mới nằm sau deadline. Hãy ghi lý do (từ 3 đến 500 ký tự)."; When ghi lý do, Then dời được, việc hiện chữ đỏ và báo "Có 1 việc nằm sau deadline."
- [x] AC-14 (UC-05, BR-15): Given tick 3 việc, When bấm "Lùi 1 ngày", Then cả 3 việc dời và số lần dời của mỗi việc tăng 1.
- [x] AC-15 (UC-05, BR-14): Given một việc Hoàn thành trong các việc đã tick, When dời, Then báo lỗi BR-14 và không việc nào bị dời.
- [x] AC-16 (UC-06, BR-16): Given vừa dời 3 việc, When bấm "Hoàn tác", Then cả 3 về ngày cũ và số lần dời trở lại như trước; When bấm lần nữa mà không còn lần dời nào, Then báo lỗi BR-16.
- [x] AC-17 (UC-07, UC-08): Given một việc, When gửi ghi chú, Then ghi chú ở đầu danh sách, có tên và giờ; gửi ghi chú trống thì báo "Hãy nhập nội dung ghi chú."
- [x] AC-18 (UC-09, BR-07): Given 5 thành viên, When Quản lý mở Lịch tuần, Then thấy 5 dòng và 5 cột từ 21/12 đến 25/12; When Thành viên mở, Then chỉ thấy dòng của mình.
- [x] AC-19 (UC-09, BR-23): Given một người có 2 việc đang mở cùng ngày, 5 giờ và 4 giờ, Then ô đó ghi 9 giờ và "Quá tải"; tổng đúng 8 giờ thì không có dấu.
- [x] AC-20 (UC-10, BR-07): Given Thành viên có 1 việc trong dự án X và không có việc trong dự án Y, When mở Dự án, Then thấy X cùng mọi việc của X, không thấy Y.
- [x] AC-21 (UC-10, BR-17): Given dự án có 5 việc, 1 Hủy, 3 Hoàn thành, Then % hoàn thành là 75.
- [x] AC-22 (UC-11, BR-18): Given dự án còn việc đang mở, When chuyển sang Hoàn thành, Then báo lỗi BR-18 và không đổi.
- [x] AC-23 (UC-12): Given bảng kế hoạch có 3 dòng mới, dòng 2 thiếu tên, When bấm "Lưu kế hoạch", Then báo "Dòng 2: ..." kèm thông báo BR-01 và không lưu dòng nào; sửa xong thì thêm 3 việc loại Dự án.
- [x] AC-24 (UC-13, UC-14, BR-19): Given hôm nay 24/12/2026, When khai báo "Báo cáo doanh thu" ngày 5, Then tạo ngay việc "Báo cáo doanh thu tháng 01/2027", deadline và ngày kế hoạch 05/01/2027.
- [x] AC-25 (UC-15, BR-19): Given khai báo ngày 12, tháng 12/2026, Then deadline là thứ 6, 11/12/2026 vì 12/12/2026 là thứ 7.
- [x] AC-26 (UC-15, BR-19): Given khai báo ngày 5, Then việc tháng 02/2027 được tạo từ 21/01/2027, ngày 20/01/2027 chưa có; chạy 2 lần trong một ngày vẫn chỉ có một việc.
- [x] AC-27 (UC-15, BR-19): Given khai báo ngày 31, tháng 02/2027, Then deadline là thứ 6, 26/02/2027 vì 28/02/2027 là Chủ nhật.
- [x] AC-28 (UC-16, BR-21): Given trong khoảng có 8 việc Hoàn thành, 6 đúng hạn, và 2 việc trễ hạn, Then tỷ lệ đúng hạn là 60,0%; không có việc nào thì hiện "-".
- [x] AC-29 (UC-17): Given cùng bộ lọc, When xuất Excel, Then file có 2 sheet `Cong viec`, `Tong hop` và số ở `Tong hop` khớp màn hình.
- [x] AC-30 (UC-18, BR-24): Given thành viên có 1 việc trễ hạn và 2 việc hôm nay, When 07:30 thứ 5, Then nhận một email có 2 bảng; người không có việc nào trong 2 nhóm thì không nhận email nhắc việc.
- [x] AC-31 (UC-18): Given 01/01/2027 là ngày nghỉ, When 07:30 ngày đó, Then không gửi email nào.
- [x] AC-32 (UC-18): Given sếp và trưởng team bật nhận tổng hợp, When 07:30 ngày làm việc, Then hai người nhận thêm email tổng hợp có đủ 5 thành viên.
- [x] AC-33 (UC-20, BR-26): Given thành viên còn 2 việc đang mở, When chuyển sang không còn làm, Then báo lỗi BR-26 và không lưu.
- [x] AC-34 (UC-19, UC-21, BR-27): Given đã có ngày nghỉ 01/01/2027, When thêm lại ngày đó, Then báo lỗi BR-27; mở lại Cài đặt thì vẫn thấy ngày nghỉ đã lưu.
- [x] AC-35 (BR-04): Given Thành viên không có vai trò Quản lý, When lập dự án, khai báo việc định kỳ hoặc xuất Excel, Then báo "Chỉ sếp hoặc trưởng team được làm việc này."
- [x] AC-36 (UC-22, BR-28): Given một việc, When thêm đường dẫn "File số liệu" với địa chỉ https://congty.sharepoint.com/so/t1.xlsx, Then đường dẫn hiện trong chi tiết việc và bấm được để mở; địa chỉ "abc" thì báo lỗi BR-28.
- [x] AC-37 (UC-22, BR-28): Given địa chỉ thư mục trên ổ D, When thêm, Then lưu được và hiện dạng chữ để chép.
- [x] AC-38 (UC-23, BR-29): Given đường dẫn do trưởng team thêm, When Thành viên bấm "Gỡ", Then báo lỗi BR-29; When trưởng team bấm "Gỡ", Then đường dẫn không còn hiện.

Thêm 2026-12-24 (giao diện theo bản mẫu):
- [x] AC-39 (UC-01, BR-30): Given 5 thành viên đều có việc, When Quản lý mở Bảng việc, Then thấy việc của cả 5 người; When lọc Người làm là Bình, Then chỉ còn việc của Bình.
- [x] AC-40 (UC-01, BR-30): Given Thành viên An, When mở Bảng việc, Then chỉ thấy việc của An, không có bộ lọc Người làm và không có cách xem Theo người.
- [x] AC-41 (UC-01): Given một việc ở mỗi trạng thái, gồm Hủy, When xem Theo trạng thái, Then 4 cột có mỗi cột 1 việc và việc Hủy chỉ thấy ở Dạng bảng.
- [x] AC-42 (UC-01, BR-32): Given 1 việc trễ hạn, 1 việc hạn hôm nay, 1 việc đang chờ có deadline sau hôm nay, 1 việc Hoàn thành hôm nay, Then số tóm tắt là 1, 1, 1, 1; When lọc phân loại Định kỳ, Then 4 số giữ nguyên.
- [x] AC-43 (UC-04, BR-31): Given việc Chưa làm, When bấm "Bắt đầu" rồi "Chờ" rồi "Làm tiếp" rồi "Xong", Then việc lần lượt là Đang làm, Chờ người khác, Đang làm, Hoàn thành; When bấm "Mở lại", Then việc là Đang làm và ngày hoàn thành trống.
- [x] AC-44 (UC-05, BR-12, BR-13): Given việc kế hoạch và deadline thứ 6, 25/12/2026, When bấm "+" trên thẻ, Then hiện cửa sổ xin lý do; ghi lý do thì ngày làm là 28/12; When bấm "Hoàn tác", Then ngày làm trở lại 25/12.
- [x] AC-45 (UC-01, BR-35): Given cột Chưa làm có 40 việc, Then đầu cột ghi 40 và hiện 15 thẻ; When bấm "Xem thêm", Then hiện 30 thẻ.
- [x] AC-46 (UC-09, BR-33): Given tháng 12/2026, When mở Lịch, Then lưới bắt đầu thứ 2, 30/11/2026 và kết thúc thứ 6, 01/01/2027, ngày 24/12 được đánh dấu, ngày 01/01/2027 ghi "Tết Dương lịch" nếu đã khai báo.
- [x] AC-47 (UC-09, BR-07, BR-33): Given một ngày có 6 việc của nhiều người, When Quản lý xem tháng, Then ngày đó hiện 4 việc có tên người và nút "+2 việc nữa"; When Thành viên xem, Then chỉ có việc của mình.
- [x] AC-48 (UC-10, BR-17, BR-36): Given dự án có 5 việc, 1 Hủy, 3 Hoàn thành, Then thẻ dự án ghi "3/4 việc xong", 75%, và tiến độ theo tuần có 4 dòng, tuần này được đánh dấu; việc kế hoạch 24/12 deadline 28/12 được tô ở tuần 21/12 và tuần 28/12; bấm tên việc thì mở chi tiết.
- [x] AC-49 (UC-01, BR-34): Given hôm nay Bình có 1 việc 9 giờ và 1 việc trễ hạn, When Quản lý mở Cả team, Then dòng của Bình ghi 9/8 giờ, "Quá tải", 1 việc trễ hạn (sửa 2026-12-24: Thành viên cũng xem được, xem AC-52).
- [x] AC-50 (UC-13, UC-14): Given một khai báo định kỳ, When bấm "Sửa", đổi ngày hạn rồi "Lưu", Then danh sách ghi ngày hạn mới và hạn kế tiếp mới.
- [x] AC-51 (giữ cách làm cũ; UC-04, UC-05, UC-09, UC-12): Given Dạng bảng, When tick 3 việc rồi bấm "Lùi 1 ngày", Then cả 3 việc dời; sửa ngày trong bảng, đổi trạng thái sang Hủy, lịch kiểu Tuần có dấu "Quá tải" và bảng kế hoạch dự án vẫn dùng được như trước.

Thêm 2026-12-24 (Thành viên được xem 3 màn hình, việc định kỳ hằng tuần):
- [x] AC-52 (UC-01, UC-08, BR-37): Given Thành viên An, When mở Cả team, Then thấy đủ 5 người như Quản lý; When bấm tên việc của Bình, Then xem được chi tiết, không có nút sửa, không viết được ghi chú; Bảng việc và Lịch của An vẫn chỉ có việc của An.
- [x] AC-53 (UC-13, BR-04, BR-37): Given Thành viên An, When mở Việc định kỳ, Then thấy mọi khai báo, không có nút thêm, sửa, tạo việc; gọi lưu hoặc tạo việc thì báo lỗi BR-04.
- [x] AC-54 (UC-16, UC-17, BR-37): Given Thành viên An, When mở Tổng quan, Then số liệu giống Quản lý cùng bộ lọc và không có nút "Xuất Excel".
- [x] AC-55 (BR-37): Given người chưa có trong danh sách thành viên, When mở 3 màn hình trên, Then báo lỗi BR-37 và không thấy số liệu.
- [x] AC-56 (UC-14, BR-38): Given hôm nay thứ 5, 24/12/2026, 25/12 là ngày làm việc, When khai báo "Báo cáo tồn kho" thứ 6 hằng tuần, Then tạo ngay việc "Báo cáo tồn kho tuần 21/12/2026" hạn 25/12/2026; việc của tuần 28/12 chưa có.
- [x] AC-57 (UC-15, BR-38): Given khai báo trên, Then việc của tuần 04/01/2027 hạn 08/01/2027 được tạo từ 02/01/2027, ngày 01/01/2027 chưa có; chạy 2 lần trong một ngày vẫn chỉ có một việc.
- [x] AC-58 (UC-15, BR-38): Given 01/01/2027 là ngày nghỉ, Then việc của tuần 28/12/2026 có hạn thứ 5, 31/12/2026; khai báo thứ 2 mà thứ 2 nghỉ thì hạn là thứ 3; cả tuần nghỉ thì tuần đó không có việc.
- [x] AC-59 (UC-13, UC-14, giữ cách cũ): Given khai báo hằng tháng đã lưu từ trước, Then vẫn là Hằng tháng, giữ ngày hạn và tạo việc như BR-19; đổi sang Hằng tuần thì chỉ áp dụng cho việc sinh ra sau đó.

Thêm 2026-12-25 (Thành viên tạo dự án và giao việc, người phụ trách dự án):
- [x] AC-60 (UC-10, BR-39): Given Thành viên An không có việc trong dự án Y, When mở Dự án, Then thấy dự án Y và mọi việc trong đó, không có nút sửa; người chưa có trong danh sách thành viên thì không thấy.
- [x] AC-61 (UC-11, BR-39, BR-40): Given An tạo dự án Z, When không chọn người phụ trách, Then báo lỗi và không lưu; When chọn trưởng team, Then lưu được, người phụ trách là trưởng team, người tạo là An.
- [x] AC-62 (UC-02, UC-12, BR-39): Given dự án Z do An tạo, When An giao việc cho Bình, cả bằng nút giao việc và bảng kế hoạch, Then Bình có việc; When An giao cho trưởng team hoặc giao trong dự án của người khác, Then báo lỗi và không lưu.
- [x] AC-63 (UC-03, UC-04, BR-39): Given việc An giao cho Bình trong dự án Z, When An đổi deadline, đổi người làm sang Chi, rồi hủy việc, Then lưu được; When Bình đổi deadline, Then báo lỗi BR-08.
- [x] AC-64 (UC-11, BR-18, BR-40): Given dự án Z hết việc đang mở, When An hoặc sếp (không phụ trách) chuyển sang Hoàn thành, Then báo lỗi BR-40; When trưởng team phụ trách chuyển, Then đóng được và mở lại được.
- [x] AC-65 (UC-11, BR-40): Given dự án có từ trước chưa có người phụ trách, Then hiện "Chưa chọn người phụ trách", các việc giữ nguyên, Quản lý chọn được người phụ trách và vẫn đóng được; An không đổi được người phụ trách của dự án Z sau khi đã tạo.
- [x] AC-66 (UC-20, BR-40): Given trưởng team đang phụ trách 1 dự án Đang làm, When bỏ dấu Trưởng phòng / Trưởng team hoặc chuyển sang không còn làm, Then báo lỗi và không lưu.
- [x] AC-67 (giữ cách cũ; UC-02, BR-03): Given Thành viên An, When thêm việc Phát sinh, Then người làm vẫn luôn là An; Quản lý vẫn tạo, sửa, lập kế hoạch mọi dự án như trước.

Thêm 2026-12-25 (giao một việc cho nhiều người):
- [x] AC-68 (UC-02, BR-41): Given dự án Z do An tạo, When An giao "Làm mẫu vải", người làm chính An, người cùng làm Bình và Chi, Then dự án có 1 việc ghi "An, Bình, Chi"; Bảng việc và Lịch của cả 3 người đều có việc này.
- [x] AC-69 (UC-04, UC-05, BR-41): Given việc trên, When Bình dời ngày rồi bấm "Xong", Then việc Hoàn thành cho cả 3 người; When Chi đổi deadline, Then báo lỗi BR-08.
- [x] AC-70 (UC-01, UC-09, BR-23, BR-34, BR-41): Given việc trên 9 giờ, kế hoạch hôm nay, Then ở Cả team, Theo người và lịch Tuần, An, Bình, Chi mỗi người được tính 9 giờ và "Quá tải"; 4 số tóm tắt của cả team chỉ tính 1 việc.
- [x] AC-71 (UC-16, UC-17, BR-20, BR-41): Given việc trên, Then bảng từng người ở Tổng quan tính 1 việc cho mỗi người, dòng Cả team tính 1 việc; file Excel có 1 dòng, cột Người làm ghi đủ 3 tên.
- [x] AC-72 (UC-18, BR-41): Given việc trên trễ hạn, When gửi email buổi sáng, Then cả 3 người nhận email có việc này; email tổng hợp liệt kê việc đó một lần.
- [x] AC-73 (UC-02, UC-12, BR-39, BR-41): Given dự án Z do An tạo, When An thêm trưởng team làm người cùng làm, hoặc chọn trùng người làm chính, Then báo lỗi và không lưu; bảng kế hoạch thêm và sửa được người cùng làm.
- [x] AC-74 (UC-20, BR-26, BR-41): Given Chi là người cùng làm của việc đang mở, When chuyển Chi sang không còn làm, Then báo lỗi BR-26; bớt Chi khỏi việc thì chuyển được.
- [x] AC-75 (giữ cách cũ): Given việc đã lưu từ trước, Then vẫn có một người làm, mọi số liệu giữ nguyên; việc Phát sinh và Định kỳ không có người cùng làm.

Thêm 2026-12-25 (các bước và tiến trình của việc):
- [x] AC-76 (UC-03, BR-42): Given việc "Cập nhật master chi phí định mức nhuộm" của An và Bình, When An nhập 4 dòng "Tính toán ở Excel", "Check lại với ngành", "Nhập mẫu", "Gửi IT update" rồi bấm "Thêm bước", Then việc có 4 bước đúng thứ tự, thẻ ghi "0/4 bước xong", "Đang ở: Tính toán ở Excel".
- [x] AC-77 (UC-03, BR-42, BR-43): Given việc trên Chưa làm, When Bình tick bước 1, Then bước ghi tên Bình và giờ, việc thành Đang làm, thẻ ghi 1/4, Tiến trình có dòng "Xong bước "Tính toán ở Excel"" của Bình; When bỏ tick, Then bước trở lại chưa xong và Tiến trình có thêm một dòng.
- [x] AC-78 (UC-03, BR-42): Given một bước, When sửa tên, người làm, hạn, đổi thứ tự hoặc xóa, Then lưu đúng; When người làm không thuộc nhóm, tên 1 ký tự hoặc quá 30 bước, Then báo lỗi và không lưu.
- [x] AC-79 (UC-04, BR-42): Given việc còn 2 bước chưa xong, When bấm "Xong", Then app hỏi lại, việc chưa đổi; When xác nhận, Then việc Hoàn thành, 2 bước vẫn là chưa xong.
- [x] AC-80 (UC-03, UC-08, BR-37, BR-42): Given việc của Bình không thuộc dự án của An, When An mở từ Cả team, Then xem được các bước, không tick, không sửa được; việc đã Hoàn thành thì không ai sửa bước được.
- [x] AC-81 (UC-07, BR-43): Given việc có ghi chú từ trước, When mở Tiến trình, Then ghi chú cũ còn nguyên, lẫn với các dòng tự ghi theo thời gian, mới nhất trước.
- [x] AC-82 (UC-10, UC-16): Given việc có 4 bước xong 2, Then % dự án và Tổng quan vẫn tính việc đó là chưa xong.
- [x] AC-83 (giữ cách cũ): Given việc không có bước, Then thẻ, nút trạng thái và cửa sổ sửa việc như trước; bấm "Xong" không bị hỏi.

Thêm 2026-12-25 (việc định kỳ theo ngày làm việc trong tháng):
- [x] AC-84 (UC-14, BR-44): Given hôm nay 25/12/2026, 01/01/2027 là ngày nghỉ, When khai báo "Doanh thu Sợi" ngày làm việc thứ 2, Then tạo ngay việc "Doanh thu Sợi tháng 01/2027", deadline và ngày kế hoạch thứ 3, 05/01/2027.
- [x] AC-85 (UC-15, BR-44): Given khai báo trên, Then việc tháng 02/2027 hạn thứ 3, 02/02/2027, được tạo từ 18/01/2027, ngày 17/01/2027 chưa có; chạy 2 lần trong một ngày vẫn chỉ có một việc.
- [x] AC-86 (UC-15, BR-44): Given 05/02/2027 đến 11/02/2027 là ngày nghỉ, When khai báo ngày làm việc thứ 5, Then hạn tháng 02/2027 là thứ 6, 12/02/2027; tháng chỉ có 13 ngày làm việc mà khai báo thứ 20 thì hạn là ngày làm việc cuối cùng của tháng.
- [x] AC-87 (UC-14, BR-44): Given khai báo Hằng tháng ngày 5 đã tạo việc tháng 01/2027, When sửa sang ngày làm việc thứ 2, Then không tạo thêm việc tháng 01/2027, việc cũ giữ nguyên, danh sách ghi "Ngày làm việc thứ 2 hằng tháng"; để trống hoặc ngoài 1-20 thì báo lỗi BR-44 và không lưu.
- [x] AC-88 (giữ cách cũ; UC-13, UC-15, BR-19, BR-38): Given khai báo Hằng tháng và Hằng tuần đã lưu từ trước, Then giữ nguyên cách lặp, hạn kế tiếp và việc được tạo như trước.

## 10. Open questions (Câu hỏi mở)
Không còn câu hỏi mở. Các giả định đã được người dùng xác nhận ngày 2026-12-24:
- Giả định: "Hôm nay" gồm cả việc đã qua ngày kế hoạch mà chưa xong nhưng chưa quá deadline, để không bị bỏ sót.
- Giả định: Thành viên không hủy được việc được giao; chỉ sếp hoặc trưởng team hủy. Không có nút xóa việc, dùng trạng thái Hủy.
- Giả định: Một người bị báo "Quá tải" khi tổng giờ dự kiến trong ngày lớn hơn 8 giờ. Việc không ghi số giờ không được cộng.
- Giả định: Thành viên thấy mọi dự án (sửa 2026-12-25: trước đây chỉ dự án mình có việc); được tự thêm việc cho mình vào dự án mình có việc.
- Giả định: Dự án còn việc chưa xong thì chưa đóng được.
- Giả định: Người không có việc hôm nay và việc trễ thì không nhận email nhắc việc.
- Giả định: Hai người sửa cùng một việc thì lần lưu sau cùng được giữ.
- Giả định: Việc định kỳ theo tháng và theo tuần, chưa có theo quý (sửa 2026-12-24: trước đây chỉ theo tháng). Kéo thả bổ sung sau.
- Bổ sung theo yêu cầu người dùng (2026-12-24): mỗi việc có danh sách đường dẫn (4.8, UC-22, UC-23, BR-28, BR-29). Hình ảnh và email để trên SharePoint rồi dán link; ứng dụng không lưu file.
- Giả định (triển khai): Trong bảng, việc trễ hạn hoặc có ngày kế hoạch sau deadline có nhãn đỏ ở cột Cảnh báo ghi rõ lý do; trong lịch tuần thì tên việc hiện chữ đỏ.
- Giả định (triển khai): Đổi ngày kế hoạch trong cửa sổ chi tiết hoặc bảng kế hoạch dự án cũng tính là một lần dời và hoàn tác được.
- Giả định (triển khai): Người không còn làm không vào được danh sách của ứng dụng và không nhận việc định kỳ mới.
- Giả định (triển khai): Số giờ và dấu "Quá tải" ở lịch tuần tính mọi việc của người đó, kể cả khi đang lọc theo phân loại.
- Giả định (triển khai): Số việc của dự án không tính việc đã Hủy.
- Giả định (triển khai): Hai thành viên trùng họ tên thì hiện thêm tên đăng nhập để phân biệt.
- Mở rộng 2026-12-24: đổi giao diện theo bản mẫu người dùng đã xem: Bảng việc dạng thẻ, lịch tháng, thẻ dự án có tiến độ theo tuần, màn hình Cả team, danh sách việc định kỳ. Dữ liệu đã lưu giữ nguyên. Chi tiết: `docs/plans/so_tasks-extension-20261224.md`.
- Giả định (người dùng xác nhận 2026-12-24): Quản lý mở ứng dụng thấy việc của cả team, Thành viên thấy việc của mình; mặc định xếp theo trạng thái.
- Giả định (người dùng xác nhận 2026-12-24): Lịch mặc định theo tháng, vẫn giữ kiểu xem Tuần để thấy quá tải cả tuần.
- Giả định (người dùng xác nhận 2026-12-24): "Hoàn tác" chỉ cho dời ngày; đổi nhầm trạng thái thì bấm nút trạng thái khác trên thẻ. Bấm "Chờ" đổi ngay, ghi đang chờ ai ở chi tiết việc.
- Giả định (người dùng xác nhận 2026-12-24): Màu sắc và menu theo kiểu chung của các ứng dụng công ty; chưa có kéo thả; tiến độ dự án là bảng theo tuần, bấm được tên việc (người dùng chọn "cách 1").
- Giả định (triển khai): Tên việc dài quá một dòng trên thẻ và trong lịch được canh giữa, vì tên việc là nút bấm.
- Giả định (triển khai): Khi bảng kế hoạch dự án có thay đổi chưa lưu, các nút trên thẻ việc của dự án tạm khóa để không mất phần đang gõ.
- Giả định (triển khai): Trong bảng tiến độ theo tuần, trạng thái Chờ người khác ghi gọn là "Đang chờ".
- Mở rộng 2026-12-24 (lần 2): Thành viên xem được Cả team, Việc định kỳ, Tổng quan; thêm việc định kỳ hằng tuần. Chi tiết: `docs/plans/so_tasks-extension-20261224-tuan.md`.
- Giả định (người dùng xác nhận 2026-12-24): Mỗi khai báo hằng tuần có một thứ; việc 2 lần mỗi tuần thì khai báo 2 dòng.
- Giả định (người dùng xác nhận 2026-12-24): Việc hằng tuần hiện trước hạn 6 ngày, nên mỗi khai báo thường chỉ có một việc sắp tới.
- Giả định (triển khai): Khai báo hằng tuần không có ngày hạn trong tháng; bản ứng dụng cũ vẫn đọc được nhưng hiểu là hằng tháng, nên chỉ khai báo hằng tuần sau khi server có bản mới.
- Mở rộng 2026-12-25: Thành viên xem mọi dự án, tạo dự án và giao việc cho nhau trong dự án mình tạo; thêm người phụ trách dự án. Chi tiết: `docs/plans/so_tasks-extension-20261225.md`.
- Người dùng xác nhận 2026-12-25: người phụ trách chọn trong trưởng phòng / trưởng team, không mặc định là người tạo; chỉ người phụ trách được đóng dự án; Thành viên không giao việc cho cấp quản lý; việc phát sinh giữ như cũ.
- Giả định (người dùng xác nhận 2026-12-25): Mở lại dự án đã đóng cũng chỉ người phụ trách; đổi người phụ trách chỉ Quản lý; dự án cũ chưa có người phụ trách thì Quản lý đóng được.
- Giả định (triển khai): Người được chọn phụ trách mà chưa có vai trò Quản lý vẫn sửa, lập kế hoạch và giao việc được trong dự án mình phụ trách.
- Giả định (triển khai): Dự án mới luôn ở trạng thái Đang làm. Người tạo không chuyển việc của người khác ra ngoài dự án của mình.
- Mở rộng 2026-12-25 (lần 2): giao một việc trong dự án cho nhiều người. Người dùng chọn "cách 1": một việc chung, một người làm chính và người cùng làm. Chi tiết: `docs/plans/so_tasks-extension-20261225-nhom.md`.
- Giả định (người dùng xác nhận 2026-12-25): Lịch tháng của Quản lý và danh sách chung hiện việc một lần, ghi đủ tên; ở lịch Tuần và Theo người thì hiện ở dòng, cột của từng người.
- Mở rộng 2026-12-25 (lần 3): chia nhỏ việc thành các bước, Ghi chú đổi thành Tiến trình. Người dùng xem hình vẽ và chọn "Làm như hình vẽ". Chi tiết: `docs/plans/so_tasks-extension-20261225-buoc.md`.
- Giả định (triển khai): Thêm nhiều bước một lần bằng cách nhập mỗi dòng một bước. Các bước là một phần của sửa việc (UC-03), không có nghiệp vụ mới.
- Mở rộng 2026-12-25 (lần 4): việc định kỳ theo ngày làm việc thứ mấy của tháng; chưa gồm chia giờ theo ngày. Chi tiết: `docs/plans/so_tasks-extension-20261225-ngaylamviec.md`.
- Giả định (người dùng xác nhận 2026-12-25): Hạn nhập từ 1 đến 20; hiện trước hạn 15 ngày như việc hằng tháng.
- Giả định (triển khai): Khai báo theo ngày làm việc vẫn đọc được ở bản ứng dụng cũ nhưng hiểu là ngày cố định, nên chỉ đổi 6 việc doanh thu sau khi server có bản mới.

## 11. Implementation map (filled by the AI)
| Spec item | Code |
|---|---|
| 4.1-4.8 | `backend/features/so_tasks/models/entities.py` |
| 5 | `builders/overview_builders.py` |
| UC-01 | `SoTasksController.list_my_tasks()` -> `services/list_my_tasks_service.py` |
| UC-02 | `SoTasksController.add_task()` -> `services/add_task_service.py` |
| UC-03 | `SoTasksController.update_task()` -> `services/update_task_service.py` |
| UC-04 | `SoTasksController.change_status()` -> `services/change_status_service.py` |
| UC-05 | `SoTasksController.move_tasks()` -> `services/move_tasks_service.py` |
| UC-06 | `SoTasksController.undo_last_move()` -> `services/undo_last_move_service.py` |
| UC-07 | `SoTasksController.add_note()` -> `services/add_note_service.py` |
| UC-08 | `SoTasksController.get_task()` -> `services/get_task_service.py` |
| UC-09 | `SoTasksController.get_week()` -> `services/get_week_service.py` |
| UC-10 | `SoTasksController.get_projects()` -> `services/get_projects_service.py` |
| UC-11 | `SoTasksController.save_project()` -> `services/save_project_service.py` |
| UC-12 | `SoTasksController.save_project_plan()` -> `services/save_project_plan_service.py` |
| UC-13 | `SoTasksController.list_recurring()` -> `services/list_recurring_service.py` |
| UC-14 | `SoTasksController.save_recurring()` -> `services/save_recurring_service.py` |
| UC-15 | `SoTasksController.create_due_recurring()` -> `services/create_due_recurring_service.py` |
| UC-16 | `SoTasksController.get_overview()` -> `services/get_overview_service.py` |
| UC-17 | `SoTasksController.export_overview()` -> `services/export_overview_service.py` |
| UC-18 | `SoTasksController.send_morning_mail()` -> `services/send_morning_mail_service.py` |
| UC-19 | `SoTasksController.get_settings_view()` -> `services/get_settings_view_service.py` |
| UC-20 | `SoTasksController.save_members()` -> `services/save_members_service.py` |
| UC-21 | `SoTasksController.save_holidays()` -> `services/save_holidays_service.py` |
| UC-22 | `SoTasksController.add_link()` -> `services/add_link_service.py` |
| UC-23 | `SoTasksController.remove_link()` -> `services/remove_link_service.py` |
| BR-01 | `business/task_rules.py::TitleRule` |
| BR-02 | `business/task_rules.py::CategoryRule` |
| BR-03 | `business/task_rules.py::AssignmentRule` |
| BR-04 | `business/access_business.py::ManagerRule` |
| BR-05 | `business/task_rules.py::WorkingDayRule` |
| BR-06 | `business/task_rules.py::DueAfterPlanRule` |
| BR-07 | `business/access_business.py::ViewTaskRule` |
| BR-08 | `business/access_business.py::EditTaskRule` |
| BR-09 | `business/access_business.py::CancelTaskRule` |
| BR-10 | `business/task_business.py::TaskBusiness` |
| BR-11 | `business/task_business.py::TaskBusiness` |
| BR-12 | `business/calendar_business.py::CalendarBusiness.step` |
| BR-13 | `business/task_rules.py::ReasonRule` |
| BR-14 | `business/task_rules.py::MovableRule` |
| BR-15 | `business/move_business.py::MoveBusiness` |
| BR-16 | `business/move_business.py::UndoRule` |
| BR-17 | `business/project_business.py::ProjectBusiness` |
| BR-18 | `business/project_business.py::ProjectRule` |
| BR-19 | `business/recurring_business.py::RecurringBusiness` |
| BR-20 | `business/overview_business.py::OverviewBusiness` |
| BR-21 | `business/overview_business.py::OverviewBusiness` |
| BR-22 | `business/task_rules.py::HoursRule` |
| BR-23 | `business/week_business.py::WeekBusiness` |
| BR-24 | `business/mail_business.py::MailBusiness` |
| BR-25 | `business/settings_business.py::MemberRule` |
| BR-26 | `business/settings_business.py::MemberLeaveRule` |
| BR-27 | `business/settings_business.py::HolidayRule` |
| BR-28 | `business/link_business.py::LinkRule` |
| BR-29 | `business/access_business.py::LinkAccessRule` |
| Screen 1 | `frontend/features/so_tasks/pages/my_tasks_page.py` |
| Screen 2 | `frontend/features/so_tasks/pages/week_page.py` |
| Screen 3 | `frontend/features/so_tasks/pages/project_page.py` |
| Screen 4 | `frontend/features/so_tasks/pages/recurring_page.py` |
| Screen 5 | `frontend/features/so_tasks/pages/overview_page.py` |
| Screen 6 | `frontend/features/so_tasks/pages/settings_page.py` |
| Screen 7 | `frontend/features/so_tasks/pages/team_page.py` |
| BR-30, BR-32, BR-34 | `business/team_business.py::TeamBusiness` |
| BR-37 | `business/access_business.py::TeamViewRule`, `BoardBusiness.ensure_reader`, `readable_task`; màn hình Cả team, Việc định kỳ, Tổng quan gửi `team_view=True` |
| BR-38 | `business/recurring_business.py::RecurringBusiness.deadlines`, `CalendarBusiness.weekly_deadline` |
| BR-39 | `business/access_business.py::PlanProjectRule`, `leads`; `BoardBusiness.plans_task`, `led`; `task_rules.py::AssignmentRule`; màn hình Dự án gửi `team_view=True` |
| BR-40 | `business/access_business.py::OwnerRule`, `CloseProjectRule`; `ProjectBusiness.ensure_rights`; `business/settings_business.py::OwnerLeaveRule` |
| BR-41 | `models/entities.py::Task.people`, `business/task_rules.py::CoWorkerRule`, `business/task_edit_business.py`; màn hình: `components/task_fields.py`, `components/project_blocks.py` |
| BR-42 | `business/step_business.py::StepBusiness`, `services/update_task_service.py`, `services/change_status_service.py`; màn hình: `components/task_steps.py`, `components/task_card.py` |
| BR-43 | `services/update_task_service.py`, `models/entities.py::TaskNote.is_auto`, `components/task_detail_tabs.py::notes_tab` |
| BR-44 | `models/entities.py::RecurringTask.kind`, `business/recurring_business.py::DueWorkingDayRule`, `RecurringBusiness.deadlines`, `CalendarBusiness.nth_working_day`; màn hình: `components/recurring_dialog.py` |
| BR-31 | `frontend/features/so_tasks/components/task_card.py::NEXT_STEPS` |
| BR-33 | `business/week_business.py::WeekBusiness.month`, `components/month_grid.py` |
| BR-35 | `business/task_business.py::TaskBusiness.ordered`, `components/board.py` |
| BR-36 | `business/project_business.py::ProjectBusiness.timeline`, `components/week_progress.py` |
