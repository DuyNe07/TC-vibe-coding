# Công việc phòng SO

| Feature key | `so_tasks` (= folder name in `backend/features/` and `frontend/features/`) |
|---|---|
| Home group (Nhóm trên Trang chủ) | Phòng SO |
| Icon (Biểu tượng) | ✅ |
| Owner (Người phụ trách) | Phòng SO |
| Run mode (Chạy ở đâu) | Server |
| Status (Trạng thái) | Implemented |
| Last updated | 2026-12-28 |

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
| Việc được giao | Việc do người khác tạo cho người làm, gồm việc định kỳ do Quản lý khai báo (sửa 2026-12-27: trước đây là mọi việc định kỳ) |
| Việc tự thêm | Việc do chính người làm tạo, gồm việc sinh ra từ khai báo định kỳ mình tự tạo cho mình (BR-56) (sửa 2026-12-27) |
| Việc đang mở | Việc có trạng thái Chưa làm, Đang làm hoặc Chờ người khác |
| Trễ hạn | Việc đang mở có deadline trước hôm nay (BR-10) |
| Ngày làm việc | Thứ 2 đến thứ 6, trừ ngày nghỉ đã khai báo (BR-05) |
| Phần việc | Một mục nằm trên Lịch: việc chưa xếp ngày cho bước nào là một phần việc; việc có bước đã xếp ngày thì mỗi bước đó là một phần việc (BR-46) (thêm 2026-12-25) |
| Giờ làm việc | 8:00-17:00, nghỉ trưa 12:00-13:00 (BR-45) (thêm 2026-12-25) |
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
| receives_weekly | yes-no | Yes (mặc định no) | Nhận email tổng kết tuần (BR-57) (thêm 2026-12-27) | yes |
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
| start_time | giờ:phút, bước 15 phút | No | Giờ bắt đầu (BR-45) (thêm 2026-12-25; việc đã lưu: trống) | 8:30 |
| end_time | giờ:phút (tính) | - | Giờ kết thúc (BR-45); trống khi thiếu giờ bắt đầu hoặc số giờ (thêm 2026-12-25) | 11:30 |
| due_date | date | Yes | Deadline | 2027-01-05 |
| status | list of values: Chưa làm / Đang làm / Chờ người khác / Hoàn thành / Hủy | Yes (mặc định Chưa làm) | Chuyển được giữa mọi trạng thái, theo quyền ở BR-08, BR-09 | Đang làm |
| waiting_for | text ≤ 200 | No | Đang chờ ai, chờ gì; chỉ dùng khi Chờ người khác, tự xóa khi sang trạng thái khác | Chờ kế toán gửi số |
| priority | list of values: Cao / Trung bình / Thấp | Yes (mặc định Trung bình) | Mức ưu tiên | Cao |
| estimated_hours | decimal > 0 và ≤ 200, 2 số lẻ | No | Số giờ dự kiến | 2.5 |
| completed_date | date (tự ghi) | Khi Hoàn thành | Ngày bấm Hoàn thành; tự xóa khi mở lại | 2027-01-05 |
| is_late | yes-no (tính) | - | Trễ hạn (BR-10) | no |
| plan_after_due | yes-no (tính) | - | Việc đang mở có planned_date > due_date | no |
| move_count | integer (tính) | - | Số lần dời ngày kế hoạch, không tính lần đã hoàn tác (BR-15) | 2 |
| given | danh sách (người, lúc được giao) (tự ghi) | No | Ghi khi người khác giao việc cho một người: tạo việc, đổi người làm, thêm người cùng làm (BR-55) (thêm 2026-12-27; việc đã lưu: trống) | Nguyễn Văn A, 2027-01-04 16:20 |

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
| step | Bước (4.9) | No | Bước bị dời; trống = dời cả việc (thêm 2026-12-25; dòng đã lưu: trống) | Kiểm tra, phân tích |
| old_time, new_time | giờ:phút | No | Giờ bắt đầu cũ và mới (thêm 2026-12-25; dòng đã lưu: trống) | 13:30, 8:30 |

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
| start_time | giờ:phút, bước 15 phút | No | Giờ bắt đầu của việc được tạo; không dùng khi có bước (BR-49) (thêm 2026-12-25; khai báo đã lưu: trống) | 8:30 |
| steps | danh sách tối đa 30 bước; mỗi bước: tên 2-200 ký tự, ngày làm (Hằng tháng và Ngày làm việc trong tháng: ngày làm việc thứ 1-20 của tháng; Hằng tuần: thứ 2 đến thứ 6), giờ bắt đầu (không bắt buộc), số giờ (không bắt buộc) | No | Các bước chép sang mỗi việc được tạo (BR-49) (thêm 2026-12-25; khai báo đã lưu: không có bước) | Kiểm tra, phân tích; ngày làm việc thứ 3; 4 giờ |
| ngày của bước (hằng tháng) | cách tính + số | Khi có bước | "Ngày làm việc thứ N của tháng" (như trước) hoặc "Ngày N của tháng trước" (1-31, BR-58) (thêm 2026-12-27) | Ngày 26 của tháng trước |
| email của bước | Mẫu email (4.11) | No | Bước này là gửi email theo mẫu (BR-59) (thêm 2026-12-27) | Nhắc các Ngành gửi danh sách |
| created_by | text (tự ghi) | Yes | Người tạo khai báo (BR-56) (thêm 2026-12-27; khai báo đã lưu để trống, coi như do Quản lý tạo) | Võ Thị Tú Nhi |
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
| planned_date | date, ngày làm việc | No | Ngày làm bước (BR-46) (thêm 2026-12-25; bước đã lưu: trống) | 2027-01-06 |
| start_time | giờ:phút, bước 15 phút | No | Giờ bắt đầu bước; chỉ khi có ngày làm (thêm 2026-12-25; bước đã lưu: trống) | 8:00 |
| estimated_hours | decimal > 0 và ≤ 200, 2 số lẻ | No | Số giờ của bước (thêm 2026-12-25; bước đã lưu: trống) | 4 |

### 4.10 Tăng ca (Overtime) (thêm 2026-12-27)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| member | Thành viên (4.1) đang làm | Yes | Người tăng ca | Võ Thị Tú Nhi |
| date | date, mỗi người một dòng mỗi ngày | Yes | Ngày tăng ca, kể cả thứ 7, Chủ nhật, ngày nghỉ | 2027-01-09 |
| start_time | giờ:phút, bước 15 phút | Yes | Giờ bắt đầu (BR-53) | 8:00 |
| hours | decimal > 0 và ≤ 16, bước 0,25 | Yes | Thời lượng | 4 |
| note | text ≤ 200 | No | Ghi chú | Kiểm tra số liệu |
| declared_by | text (tự ghi) | Yes | Người khai | Võ Thị Tú Nhi |

### 4.11 Mẫu email (EmailTemplate) (thêm 2026-12-27)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| name | text 3-100, không trùng | Yes | Tên mẫu | Nhắc các Ngành gửi danh sách |
| to | danh sách địa chỉ email | Yes | Người nhận | ketoan.a@congty.vn |
| cc | danh sách địa chỉ email | No | Người nhận bản sao; To và Cc cộng lại tối đa 100 | kehoach@congty.vn |
| subject | text 1-200, có thể có ô tự điền | Yes | Tiêu đề | [SPEED IN ISSUING PERFORMANCE REPORT] |
| parts | danh sách 1-20 phần theo thứ tự: Tiêu đề mục, Đoạn chữ (≤ 4000 ký tự), Bảng (tên cột, tối đa 12 cột), Đường dẫn (tên hiện, địa chỉ có thể để trống) | Yes | Nội dung (BR-60) | Đoạn chữ |
| reply_days | integer 1-20 | Yes (mặc định 1) | Hạn phản hồi = ngày làm việc thứ mấy sau ngày gửi | 1 |
| is_active | yes-no | Yes (mặc định yes) | Còn dùng | yes |
| created_by | text (tự ghi) | Yes | Người tạo | Võ Thị Tú Nhi |

### 4.12 Email của kỳ (PeriodEmail) (thêm 2026-12-27)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| template | Mẫu email (4.11) | Yes | Mẫu gốc | Nhắc các Ngành gửi danh sách |
| step_date | date | Yes | Ngày của bước gửi email; mẫu + ngày xác định một email (BR-61) | 2027-01-26 |
| to, cc, subject, parts | như 4.11 | - | Phần đã sửa cho kỳ này; trống = theo mẫu | - |
| values | số liệu và bảng đã điền | - | Ô số liệu trong ngoặc vuông, các dòng của bảng, địa chỉ đường dẫn | [tổng] = 12,5 tỷ |
| status | list of values: Chưa gửi / Đã gửi / Đã gửi bằng Outlook | Yes (mặc định Chưa gửi) | Trạng thái (BR-62) | Đã gửi |
| sent_by, sent_at | tự ghi | Khi đã gửi | Ai gửi, lúc nào | Võ Thị Tú Nhi, 2027-01-26 09:10 |
| sent_content | tự ghi | Khi Đã gửi | Tiêu đề, người nhận, nội dung đúng như đã gửi | - |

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
- **Output:** (thêm 2026-12-27: màn hình Cả team có danh sách Dự kiến trễ của cả team, BR-51) số việc của mỗi nhóm; danh sách việc từng nhóm; số tóm tắt; Quản lý có thêm tình hình hôm nay của từng người.
- **Errors / alternative flows:** Thành viên đăng nhập chưa có trong danh sách thành viên: hiện "Bạn chưa có trong danh sách thành viên. Hãy nhờ trưởng team thêm ở màn hình Cài đặt." và không hiện danh sách. Quản lý chưa có trong danh sách vẫn xem được việc của cả team.
- **Rules applied:** BR-07, BR-10, BR-11, BR-23, BR-30, BR-32, BR-34, BR-35, BR-37, BR-41, BR-45, BR-46, BR-47, BR-51, BR-54

### UC-02: Thêm việc
- **Actor:** Thành viên, Quản lý
- **Trigger:** bấm "Thêm việc"
- **Input:** tên việc, mô tả, phân loại (Phát sinh / Dự án), dự án, người làm (Quản lý chọn mọi thành viên; Thành viên chọn Thành viên khác trong dự án mình tạo, còn lại luôn là chính mình) (sửa 2026-12-25), ngày kế hoạch (mặc định hôm nay, hoặc ngày làm việc kế tiếp), giờ bắt đầu (không bắt buộc) (thêm 2026-12-25), thời lượng (sửa 2026-12-27: trước đây là số giờ dự kiến), deadline, ưu tiên, các bước (4.9, không bắt buộc, thêm 2026-12-27)
- **Main flow:**
  1. Kiểm tra thông tin.
  2. Lưu việc với trạng thái Chưa làm, cùng các bước (có bước sai thì không lưu gì).
- **Output:** "Đã thêm việc."; việc hiện trong danh sách.
- **Errors / alternative flows:** trùng giờ thì hỏi theo BR-47 trước khi lưu (thêm 2026-12-25); sai quy tắc thì hiện thông báo của quy tắc đó và không lưu.
- **Rules applied:** BR-01, BR-02, BR-03, BR-04, BR-05, BR-06, BR-22, BR-39, BR-41, BR-45, BR-47, BR-50, BR-54, BR-55

### UC-03: Sửa việc
- **Actor:** Thành viên, Quản lý
- **Trigger:** sửa trong ô chi tiết việc rồi bấm "Lưu"; hoặc thêm, sửa, xóa, đổi thứ tự, tick xong một bước ở phần "Các bước" (thêm 2026-12-25)
- **Trigger thêm (2026-12-27):** ở phần "Email" của chi tiết việc: "Lưu nháp", "Lấy lại mẫu gốc", "Gửi thử cho tôi", "Gửi", "Đã gửi bằng Outlook".
- **Input:** các thông tin được phép sửa theo BR-08; lý do (khi cần theo BR-13); các bước (4.9), gồm ngày làm, giờ bắt đầu, số giờ của bước (thêm 2026-12-25)
- **Main flow:**
  1. Kiểm tra quyền và thông tin.
  2. Lưu; nếu đổi ngày kế hoạch hoặc deadline thì ghi vào lịch sử đổi ngày.
- **Output:** "Đã lưu thay đổi."
- **Errors / alternative flows:** đổi ngày, giờ hoặc số giờ mà trùng giờ thì hỏi theo BR-47 trước khi lưu (thêm 2026-12-25); sai quyền hoặc sai quy tắc thì hiện thông báo và không lưu.
- **Rules applied:** BR-01, BR-02, BR-03, BR-05, BR-06, BR-08, BR-13, BR-15, BR-22, BR-39, BR-41, BR-42, BR-43, BR-45, BR-46, BR-47, BR-48, BR-50, BR-54, BR-55, BR-59, BR-60, BR-61, BR-62

### UC-04: Đổi trạng thái
- **Actor:** Thành viên, Quản lý
- **Trigger:** chọn một hoặc nhiều việc, chọn trạng thái mới rồi bấm "Đổi trạng thái"; hoặc bấm nút trạng thái trên thẻ việc theo BR-31 (thêm 2026-12-24)
- **Input:** danh sách việc, trạng thái mới, đang chờ ai (chỉ khi Chờ người khác)
- **Main flow:**
  1. Kiểm tra quyền trên từng việc.
  2. Lưu trạng thái; sang Hoàn thành thì ghi ngày hoàn thành là hôm nay; rời Hoàn thành thì xóa ngày hoàn thành.
- **Output:** "Đã đổi trạng thái <N> việc."
- **Errors / alternative flows:** chuyển sang Hoàn thành khi còn bước chưa xong thì hỏi lại theo BR-42 (thêm 2026-12-25). có một việc không được phép thì không đổi việc nào và hiện thông báo BR-09. Chưa chọn việc: "Hãy chọn ít nhất một việc."
- **Rules applied:** BR-08, BR-09, BR-31, BR-39, BR-41, BR-42, BR-61

### UC-05: Dời ngày kế hoạch
- **Actor:** Thành viên, Quản lý
- **Trigger:** (a) tick một hoặc nhiều việc rồi bấm "Lùi 1 ngày", "Sớm 1 ngày", "Sang tuần sau", hoặc chọn ngày và bấm "Dời"; (b) sửa ngày kế hoạch ngay trong bảng rồi bấm "Lưu"; (c) bấm "−" (Sớm 1 ngày) hoặc "+" (Lùi 1 ngày) trên thẻ việc (thêm 2026-12-24); (d) ở Lịch, kéo một việc từ ngày này thả sang ngày khác (thêm 2026-12-28)
- **Input:** danh sách việc hoặc bước (BR-48), cách dời hoặc ngày mới, giờ mới (không bắt buộc), lý do (khi cần theo BR-13); khi trùng giờ: ngày giờ mới của các phần việc bị ảnh hưởng, hoặc chọn vẫn để trùng (BR-47) (sửa 2026-12-25: trước đây chỉ có ngày của việc)
- **Main flow:**
  1. Tính ngày mới của từng việc theo BR-12.
  2. Kiểm tra quyền, ngày mới, lý do.
  3. Lưu ngày mới và ghi lịch sử, chung một mã lần dời.
- **Output:** "Đã dời <N> việc." (tính cả việc bị trùng được chỉnh theo) và, nếu có, "Có <M> việc nằm sau deadline."
- **Errors / alternative flows:** có một việc sai thì không dời việc nào và hiện thông báo. Chưa chọn việc: "Hãy chọn ít nhất một việc." Lý do nhập một lần dùng cho mọi việc trong lần dời đó. Kéo thả (thêm 2026-12-28): việc giữ nguyên giờ bắt đầu; việc bị trùng giờ tự dời đến chỗ trống app gợi ý ở BR-47, không hỏi, thông báo ghi tên và giờ mới của từng việc, "Hoàn tác" trả lại tất cả; chỉ hiện cửa sổ "Trùng giờ" khi có việc không tự dời được.
- **Rules applied:** BR-05, BR-08, BR-12, BR-13, BR-14, BR-15, BR-45, BR-46, BR-47, BR-48, BR-54, BR-61

### UC-06: Hoàn tác lần dời gần nhất
- **Actor:** Thành viên, Quản lý
- **Trigger:** bấm "Hoàn tác"
- **Main flow:**
  1. Tìm lần dời gần nhất chưa hoàn tác của chính người bấm, trong hôm nay.
  2. Trả ngày và giờ cũ cho mọi việc, mọi bước của lần dời đó, gồm các phần việc được chỉnh theo BR-47 (sửa 2026-12-25: trước đây chỉ ngày của việc), đánh dấu đã hoàn tác.
- **Output:** "Đã trả lại ngày cũ cho <N> việc."
- **Errors / alternative flows:** theo thông báo BR-16.
- **Rules applied:** BR-16, BR-48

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
- **Output:** (thêm 2026-12-27: email của bước, bản xem trước đã điền ngày, email kỳ trước ai gửi lúc nào) toàn bộ thông tin ở mục 4.3, các bước theo thứ tự (thêm 2026-12-25), tiến trình (mới nhất trước), lịch sử đổi ngày (mới nhất trước: lúc đổi, người đổi, loại ngày, ngày cũ, ngày mới, lý do, đã hoàn tác hay chưa).
- **Errors / alternative flows:** không có quyền xem: thông báo BR-07.
- **Rules applied:** BR-07, BR-10, BR-15, BR-37, BR-42, BR-43, BR-45, BR-46, BR-60, BR-61

### UC-09: Xem lịch
(sửa 2026-12-24: trước đây tên là "Xem lịch tuần" và chỉ xem theo tuần)
- **Actor:** Thành viên, Quản lý
- **Trigger:** mở màn hình Lịch, chọn "Tháng" hoặc "Tuần", chuyển tháng hoặc tuần, đổi bộ lọc
- **Trigger thêm (2026-12-27):** bấm "Tăng ca" để xem ai khai tăng ca trong tháng đang xem.
- **Input:** kiểu xem (mặc định Tháng), tháng hoặc tuần (mặc định hiện tại), phân loại, người làm (chỉ Quản lý)
- **Main flow:**
  1. Lấy các việc không bị Hủy có ngày kế hoạch trong tháng hoặc tuần, theo quyền xem.
  2. Kiểu Tuần: xếp theo người làm và ngày; tính tổng số giờ dự kiến của việc đang mở trong từng ô.
  3. Kiểu Tháng: xếp theo ngày, theo BR-33.
- **Output:** (sửa 2026-12-25: hiện theo phần việc, có giờ, xếp theo BR-45, đánh dấu trùng giờ theo BR-47) kiểu Tuần: bảng 5 cột thứ 2 đến thứ 6; Quản lý thấy một dòng cho mỗi thành viên đang làm, Thành viên chỉ thấy dòng của mình. Ngày nghỉ ghi tên ngày nghỉ ở đầu cột. Ô vượt mức BR-23 có dấu "Quá tải". Kiểu Tháng: lưới ngày của BR-33.
- **Rules applied:** BR-07, BR-10, BR-23, BR-33, BR-45, BR-46, BR-47, BR-53, BR-54, BR-61

### UC-10: Xem dự án
- **Actor:** Thành viên, Quản lý (mọi dự án) (sửa 2026-12-25: trước đây Thành viên chỉ thấy dự án mình tham gia)
- **Trigger:** mở màn hình Dự án, chọn một dự án
- **Input:** trạng thái dự án (mặc định Đang làm)
- **Output:** (thêm 2026-12-27: số việc và danh sách Dự kiến trễ của dự án, BR-51) danh sách dự án (tên, người phụ trách, người tạo, ngày bắt đầu, ngày kết thúc, trạng thái, số việc, số việc trễ hạn, % hoàn thành, số việc đã xong và những người có việc trong dự án (2 mục sau thêm 2026-12-24)); với dự án đã chọn: mọi việc của dự án, gồm việc của người khác.
- **Rules applied:** BR-10, BR-17, BR-36, BR-39, BR-40, BR-46, BR-51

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
- **Rules applied:** BR-01, BR-03, BR-05, BR-13, BR-15, BR-22, BR-39, BR-41, BR-46, BR-54, BR-55

### UC-13: Xem việc định kỳ
- **Actor:** Quản lý, Thành viên (chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Trigger:** mở màn hình Việc định kỳ
- **Output:** (thêm 2026-12-27: danh sách mẫu email) danh sách khai báo (người tạo (thêm 2026-12-27), tên việc, người làm, lặp lại hằng tháng, theo ngày làm việc trong tháng (thêm 2026-12-25) hay hằng tuần, ngày hạn hoặc thứ hạn, ưu tiên, số giờ dự kiến, còn áp dụng), hạn kế tiếp của từng khai báo theo BR-19, BR-44 hoặc BR-38.
- **Rules applied:** BR-19, BR-37, BR-38, BR-44, BR-49, BR-56, BR-59

### UC-14: Thêm / sửa việc định kỳ
- **Actor:** Quản lý; Thành viên theo BR-56 (sửa 2026-12-27: trước đây chỉ Quản lý)
- **Trigger:** thêm hoặc sửa khai báo rồi bấm "Lưu"
- **Trigger thêm (2026-12-27):** "Lưu mẫu email" ở cửa sổ "Mẫu email".
- **Input:** (hoặc các thông tin ở mục 4.11) các thông tin ở mục 4.6, gồm giờ bắt đầu và các bước (thêm 2026-12-25)
- **Main flow:**
  1. Kiểm tra và lưu khai báo.
  2. Tạo ngay các việc đã đến lúc hiện của khai báo đó, theo BR-19, BR-44 hoặc BR-38.
- **Output:** "Đã lưu việc định kỳ." và, nếu có, "Đã tạo <N> việc."
- **Errors / alternative flows:** sai quy tắc thì hiện thông báo và không lưu. Thay đổi chỉ áp dụng cho việc sinh ra sau đó; việc đã sinh giữ nguyên.
- **Rules applied:** BR-01, BR-04, BR-19, BR-22, BR-38, BR-44, BR-45, BR-49, BR-50, BR-56, BR-58, BR-59, BR-60

### UC-15: Tạo việc định kỳ
- **Actor:** Ứng dụng (hằng ngày lúc 06:00); Quản lý (bấm "Tạo việc đến hạn ngay")
- **Main flow:** với mỗi khai báo còn áp dụng, tạo việc còn thiếu theo BR-19, BR-44 hoặc BR-38.
- **Output:** "Đã tạo <N> việc định kỳ." hoặc "Chưa có việc định kỳ nào đến lúc tạo."
- **Rules applied:** BR-04 (khi bấm nút), BR-19, BR-38, BR-44, BR-49, BR-56, BR-58, BR-61

### UC-16: Xem tổng quan
- **Actor:** Quản lý, Thành viên (chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Trigger:** mở màn hình Tổng quan, đổi bộ lọc
- **Input:** từ ngày, đến ngày theo deadline (mặc định ngày đầu và ngày cuối của tháng này), người làm, phân loại
- **Output:** (thêm 2026-12-27: giờ tăng ca đã khai của từng người trong khoảng ngày đang lọc) tổng số việc, hoàn thành, đang mở, trễ hạn, tỷ lệ đúng hạn; số việc theo phân loại; số việc theo người và trạng thái; bảng tổng hợp từng người; danh sách việc trễ hạn (người làm, tên việc, deadline, số ngày trễ, trạng thái, đang chờ, số lần dời).
- **Errors / alternative flows:** từ ngày sau đến ngày: "Từ ngày phải trước hoặc bằng Đến ngày."
- **Rules applied:** BR-10, BR-20, BR-21, BR-37, BR-46, BR-53

### UC-17: Xuất Excel
- **Actor:** Quản lý
- **Trigger:** bấm "Xuất Excel" ở màn hình Tổng quan
- **Input:** cùng bộ lọc UC-16
- **Output:** file ở mục 5.
- **Errors / alternative flows:** không có việc nào: "Không có việc nào để xuất. Hãy đổi bộ lọc."
- **Rules applied:** BR-04, BR-20, BR-21, BR-46

### UC-18: Gửi email buổi sáng
- **Actor:** Ứng dụng (07:30 thứ 2 đến thứ 6, trừ ngày nghỉ đã khai báo); gửi bằng hộp thư của ứng dụng
- **Main flow:**
  1. Với mỗi thành viên đang làm, có email và bật nhận nhắc việc: lấy nhóm Trễ hạn và nhóm Hôm nay (BR-11).
  2. Có ít nhất một việc thì gửi email "[Công việc SO] Việc hôm nay <dd/mm/yyyy>": bảng Trễ hạn (tên việc, deadline, số ngày trễ, trạng thái) và bảng Hôm nay (giờ, tên việc kèm tên bước nếu có (thêm 2026-12-25), phân loại, deadline, ưu tiên, số giờ dự kiến).
  2b. (thêm 2026-12-27) Cùng email nhắc việc có thêm, chỉ khi có: Việc mới được giao và Việc đang trùng giờ (BR-55), Việc bị dời quá hạn (BR-52). Người chỉ có các mục này vẫn được gửi.
  3. Với mỗi thành viên đang làm, có email và bật nhận tổng hợp: gửi email "[Công việc SO] Tổng hợp team <dd/mm/yyyy>": bảng mỗi người (số việc hôm nay, số việc trễ hạn, tổng giờ dự kiến của việc hôm nay) và bảng mọi việc trễ hạn.
  4. (thêm 2026-12-27) Ngày làm việc đầu tiên của tuần: gửi email tổng kết tuần theo BR-57.
- **Output:** email đã gửi. Bảng dài hơn 200 dòng thì email ghi số dòng còn lại.
- **Errors / alternative flows:** không có việc trễ hạn và việc hôm nay thì không gửi email nhắc việc cho người đó; email tổng hợp vẫn gửi. Ngày nghỉ thì không gửi gì. Một địa chỉ bị lỗi thì vẫn gửi cho những người còn lại.
- **Rules applied:** BR-05, BR-10, BR-11, BR-24, BR-45, BR-46, BR-52, BR-55, BR-57, BR-62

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
- **Rules applied:** BR-04, BR-25, BR-26, BR-40, BR-57

### UC-21: Lưu ngày nghỉ và tăng ca (sửa 2026-12-27: trước đây chỉ ngày nghỉ)
- **Actor:** Quản lý (ngày nghỉ; tăng ca của mọi người); Thành viên (tăng ca của mình) (sửa 2026-12-27)
- **Trigger:** thêm, sửa, bỏ dòng trong bảng ngày nghỉ rồi bấm "Lưu ngày nghỉ"
- **Trigger thêm (2026-12-27):** khai, sửa hoặc bỏ một ngày tăng ca ở cửa sổ "Tăng ca" của màn hình Lịch.
- **Input:** các thông tin ở mục 4.7; hoặc một dòng tăng ca ở mục 4.10
- **Output:** "Đã lưu ngày nghỉ." Việc đã có ngày kế hoạch hoặc deadline trùng ngày nghỉ mới giữ nguyên ngày.
- **Rules applied:** BR-04, BR-27, BR-53, BR-54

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
| BR-04 | Chỉ Quản lý và Quản trị viên được: lập kế hoạch và sửa dự án của người khác (dự án mình tạo: BR-39) (sửa 2026-12-25), khai báo việc định kỳ cho người khác (của mình: BR-56) (sửa 2026-12-27), xuất Excel, sửa cài đặt (sửa 2026-12-24: xem tổng quan chuyển sang BR-37) | Chỉ sếp hoặc trưởng team được làm việc này. |
| BR-05 | Ngày làm việc là thứ 2 đến thứ 6 và không nằm trong danh sách ngày nghỉ. Ngày kế hoạch mới nhập hoặc mới đổi phải là ngày làm việc, hoặc ngày nghỉ mà mọi người làm phần việc đó đã khai tăng ca (BR-54) (sửa 2026-12-27) | Ngày <dd/mm/yyyy> không phải ngày làm việc. Hãy chọn ngày khác. |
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
| BR-23 | Quá tải khi tổng số giờ của các phần việc chưa xong (BR-46) của một người trong một ngày lớn hơn mức giờ của ngày đó (BR-54; ngày thường không khai tăng ca là 8 giờ) (sửa 2026-12-27: trước đây luôn là 8 giờ) (sửa 2026-12-25: trước đây tính cả số giờ của việc vào ngày kế hoạch) | - |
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
| BR-35 | (thêm 2026-12-24) Mỗi cột thẻ hiện 15 việc đầu, bấm "Xem thêm" thì hiện thêm 15 việc. Số ở đầu cột luôn là tổng số việc. Cột có hơn 2 việc thì cuộn bên trong cột (thêm 2026-12-28). Thứ tự thẻ: deadline tăng dần, rồi ưu tiên Cao, Trung bình, Thấp | - |
| BR-36 | (thêm 2026-12-24) Tiến độ theo tuần của dự án: mỗi việc không bị Hủy một dòng, mỗi cột một tuần (ghi ngày thứ 2), tuần này được đánh dấu. Ô được tô khi tuần đó có ngày nằm từ ngày kế hoạch đến deadline (ngày kế hoạch sau deadline thì chỉ tô tuần của ngày kế hoạch) và ghi trạng thái, trễ hạn thì ghi "Trễ" màu đỏ. Hiện 6 tuần liền nhau, bắt đầu từ tuần trước tuần này; dự án chưa bắt đầu thì từ tuần của ngày bắt đầu, dự án đã qua ngày kết thúc thì 6 tuần cuối; có nút xem các tuần trước và sau. Hiện 15 việc đầu theo ngày kế hoạch, bấm "Xem thêm" thì hiện thêm 15 việc | - |
| BR-37 | (thêm 2026-12-24) Mọi thành viên đang làm xem được, không sửa được: Cả team, danh sách Việc định kỳ, Tổng quan của cả team, và chi tiết mọi việc mở từ các màn hình này. Người chưa có trong danh sách thành viên thì không xem được | Bạn chưa có trong danh sách thành viên. Hãy nhờ trưởng team thêm ở màn hình Cài đặt. |
| BR-38 | (thêm 2026-12-24) Việc định kỳ hằng tuần: hạn gốc = thứ đã chọn của tuần; hạn gốc không phải ngày làm việc thì deadline là ngày làm việc liền trước trong cùng tuần; trước đó trong tuần không còn ngày làm việc thì lấy ngày làm việc đầu tiên sau đó trong tuần; cả tuần nghỉ thì tuần đó không có việc. Việc được tạo khi hôm nay từ (deadline − 6 ngày lịch) đến deadline. Mỗi khai báo chỉ có một việc cho mỗi tuần, kể cả khi việc đó đã Hủy. Tên việc = tên khai báo + " tuần dd/mm/yyyy" (ngày thứ 2 của tuần). Ngày kế hoạch = deadline. Phân loại, người làm, ưu tiên, số giờ như BR-19 | Hãy chọn thứ là hạn mỗi tuần, từ thứ 2 đến thứ 6. |
| BR-39 | (thêm 2026-12-25) Dự án với Thành viên đang làm: xem mọi dự án và mọi việc trong đó; tạo dự án mới; với dự án do chính mình tạo thì sửa tên, mô tả, ngày, lập kế hoạch, giao việc cho mình và cho Thành viên khác (một hoặc nhiều người, BR-41), sửa mọi thông tin, đổi người làm, hủy, mở lại việc trong dự án đó. Không giao việc cho người được đánh dấu Trưởng phòng / Trưởng team và không sửa việc của những người này. Với dự án của người khác: chỉ xem, tự đổi việc của mình theo BR-08 và tự thêm việc cho mình theo BR-03. Quản lý làm được mọi điều trên với mọi dự án | Chỉ người tạo dự án, sếp hoặc trưởng team được làm việc này. / Bạn chỉ giao được việc cho mình và cho nhân viên, trong dự án mình tạo. |
| BR-40 | (thêm 2026-12-25) Người phụ trách dự án: bắt buộc chọn khi tạo hoặc sửa dự án, là thành viên đang làm được đánh dấu Trưởng phòng / Trưởng team; người tạo không tự thành người phụ trách. Chỉ người phụ trách được chuyển dự án sang Hoàn thành, Hủy hoặc mở lại. Chỉ Quản lý được đổi người phụ trách của dự án đã có. Dự án có từ trước chưa có người phụ trách: hiện "Chưa chọn người phụ trách", Quản lý chọn; trong lúc chưa chọn thì Quản lý đóng được. Người đang phụ trách dự án Đang làm thì không bỏ được dấu Trưởng phòng / Trưởng team và không chuyển sang không còn làm | Hãy chọn người phụ trách là trưởng phòng hoặc trưởng team. / Chỉ người phụ trách dự án được đóng hoặc mở lại dự án. / <Họ tên> đang phụ trách <N> dự án. Hãy đổi người phụ trách trước. |
| BR-41 | (thêm 2026-12-25) Giao một việc cho nhiều người: việc loại Dự án có một người làm chính và có thể có nhiều người cùng làm; đây vẫn là một việc, một trạng thái, một ngày kế hoạch, một deadline. Người cùng làm có quyền như người làm được giao việc: đổi trạng thái, ngày kế hoạch, đang chờ ai, viết ghi chú, thêm đường dẫn; ai bấm Hoàn thành thì việc xong cho cả nhóm. Chọn hoặc bớt người cùng làm: Quản lý với mọi thành viên đang làm; người tạo dự án chỉ với Thành viên không được đánh dấu Trưởng phòng / Trưởng team (BR-39). Đổi việc sang loại khác Dự án thì bỏ người cùng làm. Việc tính là của từng người trong nhóm ở: Bảng việc, Lịch, Cả team, email buổi sáng, dự án mình tham gia (BR-07), bảng từng người ở Tổng quan, không còn làm (BR-26). Số giờ dự kiến tính đủ cho từng người. Các số chung (4 số tóm tắt của cả team, dòng Cả team ở Tổng quan, số việc của dự án, email tổng hợp phần việc trễ) chỉ tính việc đó một lần | Người cùng làm phải là thành viên đang làm, không trùng với người làm chính. |
| BR-42 | (thêm 2026-12-25) Chia nhỏ việc: mọi loại việc có thể có tối đa 30 bước; mỗi bước có tên, có thể có người làm (trong nhóm làm việc đó) và hạn. Ai được đổi trạng thái việc theo BR-08, BR-39, BR-41 thì được thêm, sửa, xóa, đổi thứ tự, tick xong và bỏ tick mọi bước của việc. Chỉ khi việc đang mở. Tick một bước khi việc Chưa làm thì việc thành Đang làm. Xong hết các bước không tự kết thúc việc. Chuyển việc sang Hoàn thành khi còn bước chưa xong thì phải xác nhận; các bước đó giữ nguyên là chưa xong. Thẻ việc hiện số bước đã xong và bước chưa xong đầu tiên. Bước không tính vào % dự án và số việc ở Tổng quan; bước có ngày làm hoặc số giờ thì tính vào Lịch và số giờ theo BR-46 (sửa 2026-12-25: trước đây bước không tính vào Lịch và số giờ). Người làm bước không còn trong nhóm thì bước đó hiện là chưa có người | Mỗi bước phải có tên từ 2 đến 200 ký tự, người làm thuộc nhóm làm việc này; mỗi việc tối đa 30 bước. / Việc đã xong hoặc đã hủy. Hãy mở lại việc trước khi sửa các bước. / Việc "<tên>" còn <N> bước chưa xong. |
| BR-43 | (thêm 2026-12-25) Tiến trình của việc gồm ghi chú do mọi người viết và các dòng ứng dụng tự ghi khi tick hoặc bỏ tick một bước: tên người, ngày giờ, tên bước. Không sửa, không xóa. Ghi chú đã có giữ nguyên | - |
| BR-44 | (thêm 2026-12-25) Việc định kỳ theo ngày làm việc trong tháng: deadline của tháng T = ngày làm việc thứ N của tháng T, N = `due_working_day`, đếm từ ngày 1 của tháng, bỏ qua thứ 7, Chủ nhật và ngày nghỉ (4.7). Tháng có ít hơn N ngày làm việc thì lấy ngày làm việc cuối cùng của tháng. Thời điểm tạo (trước deadline 15 ngày lịch), mỗi khai báo một việc cho mỗi tháng kể cả việc đã Hủy, tên việc, ngày kế hoạch: như BR-19. Khai báo đổi từ Hằng tháng sang cách này thì tháng đã có việc không tạo thêm. Ngày nghỉ thêm sau khi việc đã tạo thì hạn của việc đó giữ nguyên | Ngày làm việc thứ mấy của tháng phải từ 1 đến 20. |
| BR-45 | (thêm 2026-12-25) Giờ bắt đầu không bắt buộc, chọn theo bước 15 phút. Giờ kết thúc = giờ bắt đầu + số giờ; phần việc bắt đầu trước 12:00 và kéo qua 12:00 thì cộng thêm 1 giờ nghỉ trưa (8:00, 5 giờ thì kết thúc 14:00). Có giờ bắt đầu thì phải có thời lượng (BR-50) (sửa 2026-12-27: trước đây được để trống số giờ); việc đã lưu còn thiếu thì chỉ hiện giờ bắt đầu. Giờ kết thúc không quá 24:00 cùng ngày. Nằm ngoài 8:00-17:00 vẫn lưu được, có dòng nhắc "Ngoài giờ làm việc 8:00-17:00". Trong một ngày: phần việc có giờ xếp trước theo giờ tăng dần, phần việc không ghi giờ xếp sau theo thứ tự cũ | Giờ làm kéo sang ngày hôm sau. Hãy chọn giờ sớm hơn hoặc giảm số giờ. |
| BR-46 | (thêm 2026-12-25) Bước có ngày làm: việc có ít nhất một bước đã xếp ngày thì ở Lịch, Cả team và email, mỗi bước đã xếp ngày là một phần việc nằm đúng ngày của nó, ghi "<tên việc>: <tên bước>"; bản thân việc không hiện riêng. Ngày làm của bước phải là ngày làm việc (BR-05); sau deadline của việc thì cần lý do như BR-13. Phần việc tính cho người làm bước; bước chưa có người thì tính cho mọi người trong nhóm (BR-41). Ngày kế hoạch của việc = ngày sớm nhất trong các bước chưa xong đã xếp ngày; xong hết thì = ngày muộn nhất; ứng dụng tự cập nhật, không tính là một lần dời, không sửa tay được. Có ít nhất một bước ghi số giờ thì số giờ của việc = tổng số giờ các bước, không sửa tay được; khi các bước không còn số giờ thì lấy lại số đã nhập ở việc. Bước chưa xếp ngày không nằm trên Lịch, chi tiết việc ghi "Còn <N> giờ chưa xếp ngày". Bước đã xong không tính vào tải; trên Lịch hiện gạch ngang. Việc chưa có bước nào xếp ngày: như trước. Tiến độ theo tuần (BR-36) tô từ ngày sớm nhất của mọi bước | Việc này đã xếp ngày cho từng bước. Hãy đổi ngày ở bước. |
| BR-47 | (thêm 2026-12-25) Trùng giờ: hai phần việc chưa xong của cùng một người, cùng ngày, đều có giờ bắt đầu, khoảng giờ chồng lên nhau (kết thúc 10:00 và bắt đầu 10:00 là không trùng; chưa ghi số giờ thì chỉ xét giờ bắt đầu có nằm trong khoảng kia hoặc trùng giờ bắt đầu). Xét khi thêm việc, đổi ngày, đổi giờ, đổi số giờ của việc hoặc bước. Có trùng thì chưa lưu và liệt kê các phần việc bị ảnh hưởng, mỗi dòng có ngày và giờ mới sửa được, điền sẵn chỗ trống sớm nhất đủ số giờ, tính từ lúc phần việc vừa đổi kết thúc, trong 8:00-17:00, không vắt qua giờ nghỉ trừ khi dài hơn 4 giờ; hết chỗ thì sang ngày làm việc kế tiếp, tìm tối đa 10 ngày làm việc, không có thì để trống. Người dùng chọn: "Lưu tất cả" (chỉnh cả phần việc bị ảnh hưởng, kiểm tra trùng lại một lần nữa), "Vẫn để trùng" (chỉ lưu phần vừa đổi) hoặc "Bỏ, không đổi". Phần việc mà người đang sửa không có quyền đổi ngày (BR-08) thì hiện để xem, không sửa được. Phần việc đang trùng có dấu "Trùng giờ" trên Lịch và thẻ việc. Việc định kỳ tự tạo thì không hỏi, chỉ đánh dấu | Trùng giờ với <N> việc. Hãy chỉnh lại giờ hoặc chọn "Vẫn để trùng". |
| BR-48 | (thêm 2026-12-25) Dời lịch đổi được cả ngày và giờ. Dời một bước thì chỉ bước đó đổi. "−", "+" trên thẻ việc và các nút dời ngày ở dạng bảng, với việc đã xếp ngày cho bước, dời bước chưa xong có ngày sớm nhất. Trên lịch Tuần, tick từng phần việc. Lùi hoặc sớm theo ngày thì giữ nguyên giờ bắt đầu. Quyền đổi giờ như quyền đổi ngày kế hoạch (BR-08); quyền đổi ngày, giờ, số giờ của bước như quyền sửa bước (BR-42). Mỗi lần đổi ngày hoặc giờ ghi một dòng lịch sử; chỉ đổi giờ trong cùng ngày thì không tính vào số lần dời ngày. Các phần việc được chỉnh theo ở BR-47 cùng một lần dời, "Hoàn tác" trả lại tất cả | - |
| BR-49 | (thêm 2026-12-25) Việc định kỳ có bước: khai báo có sẵn các bước, mỗi việc được tạo có đủ các bước đó, chưa xong, người làm bước để trống. Ngày làm của bước: ngày làm việc thứ N của tháng, tính như BR-44; hằng tuần: thứ đã chọn, gặp ngày nghỉ thì tính như BR-38. Khai báo theo ngày làm việc trong tháng hoặc hằng tuần thì ngày của bước không được sau hạn; khai báo ngày cố định mà bước rơi sau deadline của tháng đó thì lấy bằng deadline. Mọi bước đều phải có ngày làm; giờ và số giờ không bắt buộc. Việc hằng tháng được tạo từ ngày sớm hơn trong hai ngày: deadline − 15 ngày, và ngày làm của bước đầu tiên − 7 ngày. Sửa các bước ở khai báo chỉ áp dụng cho việc tạo sau đó; sửa bước trong một việc chỉ đổi việc đó | Mỗi bước phải có tên từ 2 đến 200 ký tự và ngày làm không sau hạn của việc. |
| BR-50 | (thêm 2026-12-27) Thời lượng của việc, bước và khai báo định kỳ chọn từ danh sách: 15 phút đến 2 giờ (cách nhau 15 phút), 2 giờ 30 đến 8 giờ (cách nhau 30 phút), hoặc "Khác" để nhập số giờ (tối đa 200). Có giờ bắt đầu thì bắt buộc có thời lượng; không có giờ bắt đầu thì thời lượng để trống được. Việc đã lưu có giờ bắt đầu mà thiếu thời lượng vẫn xem được, khi sửa ngày, giờ hoặc thời lượng thì phải bổ sung. Bảng các bước: ngày gõ theo ngày/tháng/năm, gõ "5/1" thì hiểu là ngày 5/1 gần hôm nay nhất; ô trống hiện trống hoặc "Để trống" | Hãy chọn thời lượng cho việc có giờ bắt đầu. / Ngày "<chữ đã gõ>" không đúng. Hãy nhập theo ngày/tháng/năm. |
| BR-51 | (thêm 2026-12-27) Dự kiến trễ: việc đang mở, chưa quá deadline, có ngày kế hoạch hoặc một bước chưa xong nằm sau deadline. Hiện: tên việc, dự án, người làm, deadline, ngày mới, người dời, lúc dời, lý do (lấy ở lần dời quá hạn gần nhất). Gia hạn, dời lại trong hạn, hoàn thành hoặc hủy thì ra khỏi danh sách; quá deadline thì chuyển sang Trễ hạn. Không cần duyệt | - |
| BR-52 | (thêm 2026-12-27) Báo việc bị dời quá hạn: email 07:30 liệt kê các lần dời sang sau deadline kể từ 07:30 của ngày làm việc trước, nếu lúc gửi việc vẫn đang mở và ngày mới vẫn sau deadline. Người nhận: người phụ trách dự án; việc ngoài dự án hoặc dự án chưa có người phụ trách thì mọi người được đánh dấu Trưởng phòng / Trưởng team. Không gửi cho chính người dời. Theo ô nhận nhắc việc của người nhận (BR-24) | - |
| BR-53 | (thêm 2026-12-27) Khai tăng ca: Thành viên khai, sửa, bỏ cho mình; Quản lý làm được cho mọi thành viên đang làm. Không cần duyệt, không giới hạn tổng số giờ. Mỗi người một dòng mỗi ngày. Ngày làm việc: khoảng tăng ca nằm ngoài 8:00-17:00. Thứ 7, Chủ nhật, ngày nghỉ: giờ nào cũng được. Không kéo sang ngày hôm sau. Mọi thành viên xem được tăng ca của cả team. Không bỏ được tăng ca của ngày nghỉ khi người đó còn phần việc chưa xong ở ngày đó | Tăng ca ngày thường phải nằm ngoài 8:00-17:00. / Bạn chỉ khai được tăng ca cho mình. / Ngày <dd/mm/yyyy> đã khai tăng ca. Hãy sửa dòng đã có. / Ngày <dd/mm/yyyy> còn <N> việc. Hãy dời việc sang ngày khác trước. |
| BR-54 | (thêm 2026-12-27) Mức giờ của một người trong một ngày = 8 giờ nếu là ngày làm việc, 0 giờ nếu là ngày nghỉ, cộng số giờ tăng ca đã khai của ngày đó. Lịch tuần ghi "<giờ việc>/<mức giờ> giờ". Xếp việc hoặc bước vào thứ 7, Chủ nhật, ngày nghỉ được khi mọi người làm phần việc đó đã khai tăng ca ngày đó; đổi người làm cũng xét lại. Lịch chỉ hiện cột thứ 7, Chủ nhật khi tuần đó (hoặc tháng đó) có tăng ca hay có việc ở các ngày này. Giờ nằm trong khoảng tăng ca đã khai thì không nhắc "Ngoài giờ làm việc". "Lùi 1 ngày", "Sớm 1 ngày", hạn việc định kỳ, gợi ý giờ trống (BR-47) và email buổi sáng vẫn chỉ tính ngày làm việc | Ngày <dd/mm/yyyy> không phải ngày làm việc. Hãy chọn ngày khác. (thêm "<Họ tên> chưa khai tăng ca ngày này." khi việc nhiều người mà chỉ một số người đã khai) |
| BR-55 | (thêm 2026-12-27) Email buổi sáng của người làm có thêm: Việc mới được giao (việc đang mở do người khác giao kể từ 07:30 của ngày làm việc trước; không tính việc định kỳ do ứng dụng tạo) gồm tên việc, người giao, ngày làm, deadline; Việc đang trùng giờ (phần việc chưa xong có dấu "Trùng giờ" từ hôm nay đến 7 ngày tới) gồm ngày, giờ, tên việc | - |
| BR-56 | (thêm 2026-12-27) Việc định kỳ với Thành viên đang làm: tạo khai báo mới cho chính mình; khai báo do mình tạo và mình là người làm thì sửa mọi thông tin trừ người làm, ngừng hoặc áp dụng lại. Khai báo do Quản lý tạo mà mình là người làm: chỉ sửa các bước, giờ bắt đầu, thời lượng. Khai báo của người khác: chỉ xem. Quản lý sửa mọi khai báo; Quản lý giao khai báo của Thành viên cho người khác thì người tạo cũ chỉ còn xem. Việc sinh ra từ khai báo tự tạo là việc tự thêm: người làm sửa mọi thông tin trừ người làm, hủy được (BR-08, BR-09); việc sinh ra từ khai báo của Quản lý vẫn là việc được giao. Nút "Tạo việc đến hạn ngay" chỉ Quản lý. Khai báo lưu từ trước coi như do Quản lý tạo | Bạn chỉ tạo và sửa được việc định kỳ của mình. / Việc này do sếp hoặc trưởng team giao: bạn chỉ sửa được các bước, giờ bắt đầu và thời lượng. |
| BR-57 | (thêm 2026-12-27) Email tổng kết tuần: gửi cùng lúc với email buổi sáng (07:30) của ngày làm việc đầu tiên mỗi tuần, cho thành viên đang làm, có email và bật "Nhận tổng kết tuần"; mỗi tuần một lần. Nội dung: (1) Đã xong tuần trước: số việc và số bước xong của từng người, danh sách việc xong (tên việc, người làm, ngày xong); (2) Đang trễ: tên việc, người làm, deadline, số ngày trễ, đang chờ ai; (3) Công việc dự kiến tuần này: từng phần việc theo ngày và người (ngày, giờ, người, tên việc, deadline), tổng số giờ của từng người. Phần trống ghi "Không có việc nào." Cả tuần nghỉ thì không gửi | - |
| BR-58 | (thêm 2026-12-27) Bước của việc định kỳ hằng tháng nằm được ở tháng trước tháng có hạn: "Ngày N của tháng trước", tháng không có ngày đó thì lấy ngày cuối tháng, không phải ngày làm việc thì lấy ngày làm việc liền trước (như BR-19). Việc hiện trước bước đầu tiên 7 ngày như BR-49 | Ngày của tháng trước phải từ 1 đến 31. |
| BR-59 | (thêm 2026-12-27) Mẫu email: Quản lý tạo, sửa mọi mẫu; Thành viên tạo mẫu mới, sửa mẫu mình tạo. Mọi thành viên xem và chọn được mẫu cho bước mình được sửa (BR-56). Mỗi bước tối đa một mẫu, mỗi việc tối đa một bước gửi email. Sửa mẫu chỉ áp dụng cho email chưa gửi và phần chưa sửa riêng. Không xóa mẫu, chỉ ngừng dùng khi không còn khai báo đang áp dụng dùng mẫu đó | Bạn chỉ sửa được mẫu email mình tạo. / Tên mẫu phải có từ 3 đến 100 ký tự và không trùng. / Địa chỉ "<địa chỉ>" không đúng. |
| BR-60 | (thêm 2026-12-27) Ô tự điền viết trong ngoặc vuông ở tiêu đề và đoạn chữ. Ứng dụng tự điền: [ngày gửi] = hôm bấm gửi (bản xem trước: ngày của bước, hoặc hôm nay nếu đã qua); [hạn phản hồi] = ngày làm việc thứ `reply_days` sau ngày gửi; [ngày làm việc đầu tháng sau]; [tháng này], [tháng sau] dạng MM/YYYY theo ngày gửi; [tuần này] = "dd/mm - dd/mm". Chữ khác trong ngoặc vuông là ô số liệu người làm điền mỗi kỳ, kỳ mới luôn trống. Bảng: dán hoặc gõ các dòng, tối đa 200 dòng, kỳ mới luôn trống. Tiêu đề trong ngoặc vuông mà viết hoa toàn bộ, như [SPEED IN ISSUING PERFORMANCE REPORT], là chữ thường của email, không phải ô | - |
| BR-61 | (thêm 2026-12-27) Email dùng chung: các bước cùng mẫu, cùng ngày là một email duy nhất, sửa ở việc nào cũng là sửa một bản. Gửi một lần thì bước gửi email của mọi việc đó (đang mở) cùng xong, Tiến trình mỗi việc có dòng "Đã gửi email <tên mẫu>". Trên Lịch, Cả team và email buổi sáng, với mỗi người chỉ hiện một mục, tên là tên mẫu, số giờ tính một lần. Dời ngày bước này là dời cho mọi việc cùng dùng email đó. Tick tay hoặc bỏ tick bước gửi email không được: bước chỉ xong khi email đã gửi. Việc Hủy thì không tính | Bước này xong khi email đã gửi. Hãy mở phần Email. |
| BR-62 | (thêm 2026-12-27) Gửi: người đổi được trạng thái một trong các việc dùng email đó (BR-08), và Quản lý. Gửi từ hộp thư của người bấm. Chưa điền đủ ô số liệu hoặc bảng thì không gửi; đường dẫn trống hoặc hôm nay khác ngày của bước thì hỏi lại trước khi gửi. Ứng dụng luôn hỏi lại một lần trước khi gửi hoặc đánh dấu đã gửi, vì không lấy lại được. Gửi lỗi thì giữ nguyên là chưa gửi. Đã gửi thì khóa, không gửi lần hai; hai người cùng bấm thì chỉ một email đi. "Đã gửi bằng Outlook": dùng cho email cần định dạng riêng, ghi người bấm và giờ, bước xong, ứng dụng không gửi gì. "Gửi thử cho tôi" chỉ gửi tới email của người bấm, không đổi trạng thái. Từ ngày của bước mà chưa gửi thì email buổi sáng của người làm có mục "Email chưa gửi" | Hãy điền "<ô>" trước khi gửi. / Email này <họ tên> đã gửi lúc <giờ>. / Hãy điền hộp thư của bạn ở "Email của tôi" trước khi gửi. |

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
- **Chốt thêm 2026-12-25 (theo hình vẽ người dùng đã xem):** ô "Giờ bắt đầu" nằm giữa Ngày kế hoạch và Số giờ dự kiến, dưới có dòng "Làm từ 8:30 đến 11:30"; Lịch ghi giờ ở dòng đầu của mỗi mục; cửa sổ "Dời lịch" có Ngày mới, Giờ mới, và khi trùng thì hiện bảng các việc bị trùng để chỉnh ngày giờ cùng 3 nút "Lưu tất cả", "Vẫn để trùng", "Bỏ, không đổi"; các bước hiện thành bảng Tên bước, Ngày làm, Giờ bắt đầu, Số giờ, dòng cuối ghi tổng số giờ.
- **Chốt thêm 2026-12-27 (theo lựa chọn và hình vẽ người dùng đã xem):** ô "Thời lượng" thay ô "Số giờ dự kiến" ở cửa sổ việc, bước, việc định kỳ; "Thêm việc" có phần "Các bước" thu gọn; phần Các bước có bảng nhập hết (Tên bước, Ngày làm, Giờ bắt đầu, Thời lượng) là chính và ô gõ nhanh nhiều tên bước; tăng ca là nút "Tăng ca" trên màn hình Lịch, không thêm mục menu; Dự kiến trễ là một khối ở màn hình Dự án và Cả team.
- **Chốt thêm 2026-12-27 (nhóm C, D, theo hình vẽ người dùng đã xem):** phần "Email" nằm trong cửa sổ chi tiết việc, cạnh "Các bước", chỉ hiện khi việc có bước gửi email; mẫu email khai ở màn hình Việc định kỳ, nút "Mẫu email"; ngày tự điền được tô màu trong bản xem trước.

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
  - Mỗi thẻ: phân loại, "Ưu tiên cao" (chỉ khi Cao và chưa xong), tên việc (bấm để xem chi tiết), dự án, "Đang chờ: ...", hạn ("Trễ <N> ngày" chữ đỏ / "Hạn hôm nay" / "Hạn dd/mm" / "Đã xong"), người làm, "<x>/<y> bước xong" kèm thanh và "Đang ở: <bước>" khi việc có bước (thêm 2026-12-25) (BR-42), "Làm dd/mm" kèm nút "−" và "+" (chỉ việc đang mở), nút trạng thái BR-31.. Thêm 2026-12-25: có giờ thì ghi "Làm dd/mm, 8:30-11:30"; dấu "Trùng giờ" (BR-47); bấm vào ngày để mở cửa sổ "Dời lịch" (BR-48)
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
  - Tháng: "Tháng trước", "Hôm nay", "Tháng sau"; lưới ngày theo BR-33, việc có màu theo phân loại, chữ đỏ khi trễ hạn hoặc sau deadline, gạch ngang khi Hoàn thành; bấm tên việc để xem chi tiết. Khi trống: "Tháng này chưa có việc nào." Thêm 2026-12-25: mỗi mục là một phần việc (BR-46), có giờ thì ghi giờ trước tên, xếp theo BR-45.
  - Tuần: "Tuần trước", "Tuần này", "Tuần sau"; mỗi người một dòng, 5 cột thứ 2 đến thứ 6 có ngày; hôm nay được đánh dấu; mỗi việc ghi tên, trạng thái, deadline, màu theo phân loại, chữ đỏ khi trễ hạn hoặc sau deadline; mỗi ô có tổng giờ dự kiến và dấu "Quá tải" (BR-23). Tick một hoặc nhiều việc để dời ngày hoặc đổi trạng thái. Khi trống: "Tuần này chưa có việc nào." Thêm 2026-12-25: mỗi mục là một phần việc (BR-46), dòng đầu ghi "8:30-11:30", xếp theo BR-45, có dấu "Trùng giờ"; hàng nút dời ngày có thêm ô "Giờ mới" cạnh "Dời đến ngày", chỉ dùng khi tick một mục. Thêm 2026-12-27: mỗi ô ghi "9,5/10 giờ" và "Tăng ca 2 giờ" khi có khai; cột thứ 7, Chủ nhật theo BR-54.
  - Nút "Tăng ca" (thêm 2026-12-27) mở cửa sổ: chọn tháng; tổng giờ đã khai của mình; danh sách Ngày, Người, Bắt đầu, Thời lượng, Ghi chú; ô khai thêm; nút "Sửa", "Bỏ" ở dòng mình được sửa. Khi trống: "Tháng này chưa ai khai tăng ca."
  - Kéo thả (thêm 2026-12-28): ở cả hai kiểu xem, kéo một việc đang mở mà mình được dời sang ngày khác; ở kiểu Tuần chỉ thả được trong dòng của cùng một người. Kiểu Tháng có thêm nút "Hoàn tác".
  - Trình bày (sửa 2026-12-28): hai kiểu xem là lưới có kẻ ô, dòng tiêu đề luôn hiện khi cuộn, hôm nay và ngày nghỉ có nền riêng; mỗi việc là một thẻ gọn có vạch màu theo phân loại, chữ đỏ khi trễ hạn hoặc sau deadline, tên dài hiện 2 dòng; mỗi ô hiện 4 việc đầu, còn lại ở "+<N> việc nữa".
- **Actions:** mở, đổi kiểu xem, đổi tháng, đổi tuần, lọc -> UC-09; các nút dời ngày, kéo thả -> UC-05; "Hoàn tác" -> UC-06; "Đổi trạng thái" -> UC-04; chọn một việc -> UC-08, sửa -> UC-03, "Gửi ghi chú" -> UC-07; "Thêm việc" -> UC-02.

### Screen 3: Dự án
(sửa 2026-12-24: trước đây danh sách dự án là bảng, chưa có tiến độ theo tuần và thẻ việc)
- **Purpose:** lập kế hoạch dự án, phân bổ việc, theo dõi tiến độ.
- **Blocks / widgets:**
  - Bộ lọc: Trạng thái dự án (mặc định Đang làm).
  - Danh sách dự án, mỗi dự án một thẻ: Tên, Người phụ trách (sửa 2026-12-25), Ngày bắt đầu - Ngày kết thúc, Trạng thái, thanh % hoàn thành, "<x>/<y> việc xong", người tham gia, số việc trễ hạn; bấm "Xem" để chọn. Khi trống: "Chưa có dự án nào."
  - Dự kiến trễ (thêm 2026-12-27): thẻ dự án ghi "<N> việc dự kiến trễ" chữ đỏ; trong dự án đã chọn có khối "Dự kiến trễ" theo BR-51, chỉ hiện khi có việc; bấm tên việc để xem chi tiết.
  - Nút "Thêm dự án" cho mọi người (sửa 2026-12-25: trước đây chỉ Quản lý). Cửa sổ có ô Người phụ trách, chọn trong các Trưởng phòng / Trưởng team; chưa đánh dấu ai thì ghi "Chưa có trưởng phòng / trưởng team nào. Hãy nhờ sếp hoặc trưởng team đánh dấu ở màn hình Cài đặt."
  - Dự án đã chọn: người phụ trách, người tạo, mô tả, tiến độ, và 3 phần:
    - Bảng việc: "Tiến độ theo tuần" (BR-36; dưới tên việc ghi người làm, ngày kế hoạch và deadline; bấm tên việc để xem chi tiết) và các thẻ việc theo trạng thái như Screen 1; Quản lý và người tạo dự án có nút "Giao việc trong dự án", chọn Người làm chính và Người cùng làm (BR-41) (sửa 2026-12-25) (cửa sổ Thêm việc, điền sẵn dự án).
    - Kế hoạch (Quản lý và người tạo dự án) (sửa 2026-12-25: trước đây chỉ Quản lý): bảng kế hoạch sửa trong ô như trước (Tên việc, Người làm, Người cùng làm (thêm 2026-12-25), Ngày kế hoạch, Deadline, Trạng thái, Ưu tiên, Số giờ dự kiến).
    - Dời nhiều việc: bảng tick chọn việc và hàng nút dời ngày, đổi trạng thái như trước; Thành viên đổi được việc của mình và việc trong dự án mình tạo. Nút "Sửa dự án": Quản lý và người tạo; ô Trạng thái chỉ người phụ trách đổi được.
- **Actions:** mở, chọn dự án -> UC-10; "Thêm dự án", "Sửa dự án" -> UC-11; "Lưu kế hoạch" -> UC-12; "Giao việc trong dự án" -> UC-02; "−", "+", các nút dời ngày -> UC-05; "Hoàn tác" -> UC-06; nút trạng thái trên thẻ, "Đổi trạng thái" -> UC-04; bấm tên việc -> UC-08, "Gửi ghi chú" -> UC-07.

### Screen 4: Việc định kỳ (Thành viên chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Purpose:** khai báo một lần, mỗi tuần hoặc mỗi tháng tự có việc.
- **Blocks / widgets:** danh sách khai báo, mỗi khai báo một dòng (sửa 2026-12-24: trước đây là bảng): Tên việc, Người làm, Lặp lại ("Ngày 5 hằng tháng", "Ngày làm việc thứ 2 hằng tháng" (thêm 2026-12-25) hoặc "Thứ 6 hằng tuần") (sửa 2026-12-24), Hạn kế tiếp, Ưu tiên, Số giờ dự kiến, "Ngừng áp dụng" khi không còn áp dụng, nút "Sửa"; ô nhập khai báo: chọn Hằng tháng thì nhập ngày 1-31, chọn Ngày làm việc trong tháng thì nhập ngày làm việc thứ mấy 1-20 (thêm 2026-12-25), chọn Hằng tuần thì chọn thứ 2 đến thứ 6. Thành viên có nút "Thêm việc định kỳ" (cho mình), nút "Sửa" ở khai báo của mình và "Sửa bước" ở khai báo được giao; không có "Tạo việc đến hạn ngay" (sửa 2026-12-27: trước đây không có nút nào). Mỗi dòng ghi thêm "Tự tạo" hoặc "Được giao" (BR-56). Khi trống: "Chưa có việc định kỳ nào. Hãy thêm việc đầu tiên." Thêm 2026-12-25: ô "Giờ bắt đầu"; phần "Các bước" là bảng Tên bước, Ngày làm việc thứ (hoặc Thứ), Giờ bắt đầu, Số giờ; có bước thì ô Giờ bắt đầu của việc ẩn, Số giờ dự kiến ghi tổng các bước; dòng khai báo ghi thêm "<N> bước". Sửa 2026-12-27: nút "Sửa" luôn hiện đủ chữ.
  - Nút "Mẫu email" (thêm 2026-12-27) mở cửa sổ: danh sách mẫu (tên, người tạo, số khai báo đang dùng), ô khai mẫu: tên, người nhận, Cc, tiêu đề, các phần nội dung theo thứ tự, danh sách ô tự điền để chép, bản xem trước cho kỳ tới. Bảng các bước có thêm cột "Ngày tháng trước" (điền một trong hai: ngày làm việc thứ mấy của tháng này, hoặc ngày mấy của tháng trước) và "Gửi email".
- **Actions:** mở -> UC-13; "Lưu" -> UC-14; "Tạo việc đến hạn ngay" -> UC-15.

### Screen 5: Tổng quan (Thành viên chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Purpose:** nhìn nhanh tình hình cả team. Thành viên không có nút "Xuất Excel".
- **Blocks / widgets:**
  - Bộ lọc: Từ ngày, Đến ngày (mặc định tháng này), Người làm, Phân loại.
  - Số tổng: Tổng số việc, Hoàn thành, Đang mở, Trễ hạn, Tỷ lệ đúng hạn.
  - Biểu đồ: tỷ trọng theo phân loại; số việc theo người và trạng thái.
  - Bảng tổng hợp từng người (cột như sheet `Tong hop`) và bảng việc trễ hạn (UC-16). Khi trống: "Không có việc nào trong khoảng ngày này." Thêm 2026-12-27: cột "Giờ tăng ca", chỉ trên màn hình, file Excel giữ nguyên.
- **Actions:** mở, lọc -> UC-16; "Xuất Excel" -> UC-17.

### Screen 6: Cài đặt (chỉ Quản lý)
- **Purpose:** quản lý thành viên, người nhận email và ngày nghỉ.
- **Blocks / widgets:** bảng thành viên (các cột mục 4.1, thêm cột "Trưởng phòng / Trưởng team" 2026-12-25); bảng ngày nghỉ (Ngày, Tên ngày nghỉ); dòng ghi chú "Email nhắc việc gửi lúc 07:30, thứ 2 đến thứ 6, trừ ngày nghỉ." (UC-18).
  - Cột "Nhận tổng kết tuần" (thêm 2026-12-27) trong bảng thành viên.
- **Actions:** mở -> UC-19; "Lưu thành viên" -> UC-20; "Lưu ngày nghỉ" -> UC-21.

### Screen 7: Cả team (thêm 2026-12-24) (Thành viên chỉ xem) (sửa 2026-12-24: trước đây chỉ Quản lý)
- **Purpose:** sáng mở ra biết hôm nay ai làm gì, ai quá tải, ai đang trễ.
- **Blocks / widgets:** mỗi thành viên đang làm một dòng, theo thứ tự ở Cài đặt: họ tên; việc hôm nay (bấm tên việc để xem chi tiết, việc trễ hạn chữ đỏ); thanh "<số giờ>/8 giờ" và dấu "Quá tải"; số việc trễ hạn; số việc đang mở (BR-34). Người không có việc: "Hôm nay chưa có việc". Chưa có thành viên: "Chưa có thành viên nào." Thành viên bấm tên việc của người khác thì xem được chi tiết, ghi chú, đường dẫn, lịch sử, không có nút sửa hay ô viết ghi chú. Thêm 2026-12-27: thanh giờ theo mức giờ của ngày (BR-54); dưới cùng có khối "Dự kiến trễ" của cả team (BR-51), chỉ hiện khi có việc.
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

Thêm 2026-12-25 (giờ bắt đầu, xếp ngày cho từng bước, trùng giờ):
- [x] AC-89 (UC-02, UC-09, BR-45): Given thêm việc "Training" ngày 29/12/2026, giờ bắt đầu 8:30, 3 giờ, Then ô nhập ghi "Làm từ 8:30 đến 11:30"; Lịch ngày 29/12 xếp việc này trên việc 13:30 và trên các việc không ghi giờ. Việc 8:00 dài 5 giờ thì ghi 8:00-14:00.
- [x] AC-90 (UC-02, UC-03, BR-45): Given giờ bắt đầu 22:00 và 3 giờ, When lưu, Then báo lỗi BR-45 và không lưu; 17:30 và 1 giờ thì có dòng nhắc ngoài giờ và vẫn lưu được.
- [x] AC-91 (UC-05, BR-47, BR-48): Given An có ngày 29/12 "Training" 13:30-16:30, "Họp" 10:00-11:00, "Báo cáo" 11:00-12:00, When dời Training sang 8:30 cùng ngày, Then chưa lưu, app liệt kê Họp và Báo cáo, gợi ý 13:00 và 14:00; When bấm "Lưu tất cả", Then 3 việc có giờ 8:30, 13:00, 14:00, không còn trùng.
- [x] AC-92 (UC-06, BR-48): Given lần dời ở AC-91, When bấm "Hoàn tác", Then cả 3 việc về giờ cũ; số lần dời ngày của 3 việc không tăng.
- [x] AC-93 (UC-05, BR-47): Given tình huống AC-91, When chọn "Vẫn để trùng", Then chỉ Training đổi giờ, Training, Họp và Báo cáo có dấu "Trùng giờ"; When chọn "Bỏ, không đổi", Then không việc nào đổi.
- [x] AC-94 (UC-02, UC-03, UC-05, BR-47): Given việc 8:30-10:00, When thêm việc 10:00-11:00 cùng người, cùng ngày, Then không báo trùng; When thêm việc 9:00 của người khác hoặc việc đã Hoàn thành, Then không báo trùng; When dời việc từ ngày khác đến mà chồng giờ, Then có báo.
- [x] AC-95 (UC-05, BR-08, BR-47): Given trùng với một phần việc mà người đang sửa không có quyền đổi ngày, Then dòng đó chỉ xem được; "Vẫn để trùng" vẫn dùng được.
- [x] AC-96 (UC-03, UC-09, BR-23, BR-46): Given việc của Nhi hạn 07/01/2027 có 3 bước: 05/01 lúc 8:00 5 giờ, 06/01 4 giờ, 07/01 3 giờ, Then Lịch có 3 mục ở 3 ngày với 5, 4, 3 giờ; số giờ của việc là 12; không ngày nào "Quá tải" vì việc này; ngày kế hoạch của việc là 05/01.
- [x] AC-97 (UC-03, UC-05, BR-46, BR-48): Given việc trên, When dời bước 06/01 sang 07/01, Then hai bước kia giữ nguyên; When dời một bước sang 08/01, Then phải ghi lý do vì sau hạn; When tick xong bước 05/01, Then ngày kế hoạch của việc thành ngày của bước chưa xong sớm nhất.
- [x] AC-98 (UC-03, UC-12, BR-46): Given việc đã xếp ngày cho bước, When sửa ngày kế hoạch ở cửa sổ Thông tin hoặc bảng kế hoạch dự án, Then báo lỗi BR-46 và không lưu; bước có số giờ nhưng chưa có ngày thì chi tiết việc ghi "Còn <N> giờ chưa xếp ngày".
- [x] AC-99 (UC-01, UC-18, BR-34, BR-46): Given hôm nay 06/01/2027 và việc ở AC-96, bước 05/01 đã xong, Then Cả team tính 4 giờ hôm nay cho Nhi; email buổi sáng ghi tên việc kèm tên bước và giờ nếu có.
- [x] AC-100 (UC-14, UC-15, BR-49): Given 01/01/2027 là ngày nghỉ, khai báo hạn ngày làm việc thứ 4 có 3 bước ở ngày làm việc thứ 2, 3, 4, When tạo việc tháng 01/2027, Then việc hạn 07/01/2027 có 3 bước ngày 05, 06, 07/01, đủ giờ và số giờ đã khai; tạo lại lần nữa không thêm việc, không thêm bước.
- [x] AC-101 (UC-14, BR-49): Given khai báo hạn ngày làm việc thứ 4, When thêm bước ở ngày làm việc thứ 5, hoặc bước không có tên hay ngày, Then báo lỗi BR-49 và không lưu; When sửa bước ở khai báo, Then việc đã tạo giữ nguyên.
- [x] AC-102 (UC-15, BR-49): Given khai báo Hằng tháng ngày 28 có bước ở ngày làm việc thứ 2, Then việc được tạo trước ngày của bước đó 7 ngày; khai báo Hằng tuần hạn thứ 6 có bước thứ 2 và thứ 4 thì các bước nằm đúng thứ 2 và thứ 4 của tuần.
- [x] AC-103 (giữ cách cũ; UC-01, UC-05, UC-06, UC-09, UC-15): Given việc, bước, khai báo và lịch sử đã lưu từ trước, Then không có giờ, không báo trùng, nằm đúng ngày kế hoạch với đủ số giờ như trước; dời ngày, hoàn tác, việc định kỳ không có bước chạy như trước.

Thêm 2026-12-27 (nhóm A: thời lượng, chia bước; nhóm B: dự kiến trễ, tăng ca):
- [x] AC-104 (UC-02, BR-50): Given giờ bắt đầu 8:30, When chọn thời lượng 30 phút, Then ghi "Làm từ 8:30 đến 9:00" và lưu 0,5 giờ; When để trống thời lượng, Then báo lỗi BR-50 và không lưu; không có giờ bắt đầu thì để trống thời lượng vẫn lưu được.
- [x] AC-105 (UC-03, BR-50): Given việc đã lưu có giờ bắt đầu, thiếu thời lượng, When chỉ sửa mô tả, Then lưu được; When đổi ngày, Then báo lỗi BR-50. Thời lượng 3 giờ 20 phút đã lưu vẫn hiện đúng ở "Khác".
- [x] AC-106 (UC-02, BR-42, BR-46, BR-50): Given cửa sổ Thêm việc, When nhập 3 bước có ngày, giờ, thời lượng rồi bấm "Lưu", Then việc có 3 bước đúng ngày; có một bước sai thì báo lỗi, không lưu việc và không lưu bước nào.
- [x] AC-107 (UC-03, BR-50): Given bảng các bước, When gõ ngày "5/1" ngày 27/12/2026, Then hiểu là 05/01/2027; When gõ "35/1", Then báo lỗi và không lưu; ô trống không hiện chữ tiếng Anh; ô gõ nhanh nhiều tên bước vẫn dùng được.
- [x] AC-108 (UC-14, BR-50): Given khai báo định kỳ có bước ghi giờ bắt đầu mà thiếu thời lượng, When lưu, Then báo lỗi BR-50 và không lưu.
- [x] AC-109 (UC-05, UC-10, UC-01, BR-51): Given việc của dự án Z hạn 07/01/2027, When Nhi dời sang 08/01 với lý do "Chờ số kế toán", Then dự án Z ghi "1 việc dự kiến trễ", danh sách có tên việc, 07/01, 08/01, Nhi, lý do; Cả team cũng có; When gia hạn đến 08/01, Then việc ra khỏi danh sách; dời một bước quá hạn cũng vào danh sách.
- [x] AC-110 (UC-18, BR-52): Given Nhi dời việc trên lúc 15:00 ngày 05/01, When gửi email sáng 06/01, Then người phụ trách dự án Z nhận mục "Việc bị dời quá hạn"; Nhi không nhận mục này; email sáng 07/01 không lặp lại lần dời đó.
- [x] AC-111 (UC-18, BR-52): Given việc phát sinh bị dời quá hạn, Then mọi trưởng phòng, trưởng team nhận, trừ người dời; dự án chưa có người phụ trách cũng vậy; việc dời xong rồi hoàn thành trước 07:30 thì không báo.
- [x] AC-112 (UC-21, BR-53, BR-54): Given Nhi khai tăng ca 05/01/2027 từ 17:00, 2 giờ, Then mức giờ ngày đó là 10; 9,5 giờ việc không "Quá tải", 10,5 giờ thì có; ngày 06/01 không khai, 9 giờ việc vẫn "Quá tải".
- [x] AC-113 (UC-21, BR-53): Given ngày thường, When khai từ 16:00, Then báo lỗi BR-53; When Nhi khai cho An, Then báo lỗi; When trưởng team khai cho An, Then lưu; khai trùng ngày thì báo lỗi; sửa dòng đã có thì được.
- [x] AC-114 (UC-02, UC-05, UC-09, BR-05, BR-54): Given thứ 7 09/01/2027, When xếp việc cho Nhi mà chưa khai tăng ca, Then báo lỗi BR-05 và có dòng nhắc khai tăng ca; When đã khai 4 giờ, Then lưu được và Lịch tuần có cột thứ 7 ghi "3/4 giờ"; tuần không ai tăng ca thì Lịch chỉ có thứ 2 đến thứ 6.
- [x] AC-115 (UC-03, UC-21, BR-53, BR-54): Given việc nhóm của Nhi và An ở thứ 7, chỉ Nhi khai tăng ca, When lưu, Then báo lỗi có tên An; Given Nhi còn việc ở thứ 7, When bỏ tăng ca ngày đó, Then báo lỗi còn 1 việc.
- [x] AC-116 (UC-16, BR-53): Given Nhi khai 2 và 4 giờ trong tháng 01/2027, When xem Tổng quan tháng đó, Then cột "Giờ tăng ca" của Nhi là 6; file Excel không đổi cột.
- [x] AC-117 (UC-18, BR-55): Given trưởng team giao việc cho An chiều 05/01, When gửi email sáng 06/01, Then An có mục "Việc mới được giao"; việc An tự thêm và việc định kỳ không nằm trong mục này; hai việc trùng giờ ngày 08/01 nằm trong mục "Việc đang trùng giờ".
- [x] AC-118 (giữ cách cũ): Given việc, bước, khai báo đã lưu và chưa ai khai tăng ca, Then Lịch, Quá tải, dời ngày, hoàn tác, việc định kỳ, nội dung email chạy như trước.

Thêm 2026-12-27 (Thành viên tự tạo việc định kỳ):
- [x] AC-119 (UC-14, BR-56): Given Nhi là Thành viên, When Nhi tạo khai báo "Sao lưu file" cho mình, Then lưu được, ghi người tạo Nhi, tạo việc đã tới lúc hiện; When Nhi tạo cho An, Then báo lỗi BR-56 và không lưu.
- [x] AC-120 (UC-14, BR-56): Given khai báo do trưởng team tạo cho Nhi, When Nhi thêm bước, đổi giờ, thời lượng, Then lưu được và tháng sau việc có đủ bước mới; When Nhi đổi tên, hạn, ưu tiên hoặc ngừng áp dụng, Then báo lỗi BR-56 và không lưu gì.
- [x] AC-121 (UC-13, UC-14, BR-37, BR-56): Given khai báo của An, Then Nhi chỉ xem được; khai báo đã lưu từ trước thì người làm chỉ sửa được bước.
- [x] AC-122 (UC-03, UC-04, BR-08, BR-09, BR-56): Given việc sinh ra từ khai báo Nhi tự tạo, Then Nhi đổi được hạn và hủy được; việc sinh ra từ khai báo của trưởng team thì Nhi vẫn không đổi được hạn, không hủy được.
- [x] AC-123 (UC-14, UC-15, BR-56): Given khai báo của Nhi, When trưởng team đổi người làm sang An, Then Nhi chỉ còn xem; Thành viên bấm "Tạo việc đến hạn ngay" thì báo lỗi BR-04.
- [x] AC-124 (giữ cách cũ): Given Quản lý, Then tạo, sửa, ngừng mọi khai báo như trước; việc định kỳ đã tạo từ trước giữ nguyên quyền.

Thêm 2026-12-27 (nhóm C: email tổng kết tuần; nhóm D: quy trình doanh thu, email soạn sẵn):
- [x] AC-125 (UC-18, UC-20, BR-57): Given chỉ sếp bật "Nhận tổng kết tuần", When gửi email sáng thứ 2, 11/01/2027, Then chỉ sếp nhận email tổng kết có việc xong từ 04/01 đến 10/01, việc đang trễ kèm đang chờ ai, và phần việc từ 11/01 đến 17/01; sáng thứ 3 không gửi lại.
- [x] AC-126 (UC-18, BR-57): Given thứ 2 là ngày nghỉ, Then email tổng kết đi sáng thứ 3; tuần nghỉ hết thì không gửi.
- [x] AC-127 (UC-14, UC-15, BR-58): Given khai báo hạn ngày làm việc thứ 2, bước 1 ở ngày 26 của tháng trước, Then việc tháng 02/2027 hạn 02/02/2027 có bước 1 ngày 26/01/2027 và được tạo từ 18/01/2027; ngày 26 rơi vào thứ 7 thì bước 1 là thứ 6 liền trước.
- [x] AC-128 (UC-08, BR-60): Given mẫu "Nhắc các Ngành" và bước ngày 26/01/2027, Then bản xem trước ghi 26/01/2027, 27/01/2027, 01/02/2027, 01/2027; tiêu đề [SPEED IN ISSUING PERFORMANCE REPORT] giữ nguyên.
- [x] AC-129 (UC-03, BR-61, BR-62): Given 6 việc doanh thu cùng dùng mẫu này ngày 26/01/2027, When Nhi bấm "Gửi" ở việc Ngành Đan, Then đúng một email đi từ hộp thư của Nhi, bước 1 của cả 6 việc xong, ghi Nhi và giờ gửi; mở việc Ngành Sợi thì thấy "Đã gửi", không có nút Gửi.
- [x] AC-130 (UC-09, BR-61): Given 6 việc trên, Then Lịch ngày 26/01 có một mục "Nhắc các Ngành gửi danh sách", số giờ tính một lần; When dời sang 25/01, Then bước 1 của cả 6 việc cùng dời.
- [x] AC-131 (UC-03, BR-60, BR-62): Given mẫu có ô [tổng doanh thu] và một bảng, When chưa điền mà bấm "Gửi", Then báo lỗi và không gửi; kỳ sau ô và bảng trống, không có số của kỳ trước.
- [x] AC-132 (UC-03, BR-62): Given gửi lỗi hoặc chưa điền hộp thư, Then báo lỗi, bước vẫn chưa xong; When hai người cùng bấm "Gửi", Then người sau thấy "đã gửi lúc", chỉ một email đi; "Gửi thử cho tôi" không làm bước xong.
- [x] AC-133 (UC-03, BR-61, BR-62): When bấm "Đã gửi bằng Outlook", Then ứng dụng không gửi gì, bước 1 của cả 6 việc xong, ghi người bấm; tick tay bước gửi email thì báo lỗi BR-61.
- [x] AC-134 (UC-03, BR-59, BR-60): Given email chưa gửi, When sửa nội dung kỳ này, Then mẫu gốc không đổi; "Lấy lại mẫu gốc" bỏ phần đã sửa; sửa mẫu sau khi đã gửi thì nội dung đã gửi giữ nguyên.
- [x] AC-135 (UC-14, BR-59): Given mẫu do trưởng team tạo, When Nhi sửa mẫu, Then báo lỗi; Nhi chọn mẫu đó cho bước của mình được; địa chỉ sai dạng thì báo lỗi và không lưu.
- [x] AC-136 (UC-18, BR-62): Given ngày 26/01 chưa gửi, When gửi email sáng 26/01 và 27/01, Then Nhi có mục "Email chưa gửi" một dòng; gửi rồi thì không còn.
- [x] AC-137 (giữ cách cũ): Given khai báo, việc, bước không dùng email, Then tick bước, dời ngày, Lịch, email buổi sáng chạy như trước.

## 10. Open questions (Câu hỏi mở)
Không còn câu hỏi mở. Các giả định đã được người dùng xác nhận ngày 2026-12-24:
- Giả định: "Hôm nay" gồm cả việc đã qua ngày kế hoạch mà chưa xong nhưng chưa quá deadline, để không bị bỏ sót.
- Giả định: Thành viên không hủy được việc được giao; chỉ sếp hoặc trưởng team hủy. Không có nút xóa việc, dùng trạng thái Hủy.
- Giả định: Một người bị báo "Quá tải" khi tổng giờ dự kiến trong ngày lớn hơn 8 giờ. Việc không ghi số giờ không được cộng.
- Giả định: Thành viên thấy mọi dự án (sửa 2026-12-25: trước đây chỉ dự án mình có việc); được tự thêm việc cho mình vào dự án mình có việc.
- Giả định: Dự án còn việc chưa xong thì chưa đóng được.
- Giả định: Người không có việc hôm nay và việc trễ thì không nhận email nhắc việc.
- Giả định: Hai người sửa cùng một việc thì lần lưu sau cùng được giữ.
- Giả định: Việc định kỳ theo tháng và theo tuần, chưa có theo quý (sửa 2026-12-24: trước đây chỉ theo tháng). Kéo thả bổ sung sau (đã có từ 2026-12-28, UC-05).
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
- Giả định (người dùng xác nhận 2026-12-24): Màu sắc và menu theo kiểu chung của các ứng dụng công ty; chưa có kéo thả (đã có từ 2026-12-28, UC-05); tiến độ dự án là bảng theo tuần, bấm được tên việc (người dùng chọn "cách 1").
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
- Mở rộng 2026-12-25 (lần 5): giờ bắt đầu, xếp ngày giờ và số giờ cho từng bước, việc định kỳ có sẵn các bước, báo và chỉnh việc trùng giờ. Chi tiết: `docs/plans/so_tasks-extension-20261225-gio-buoc.md`. Người dùng đồng ý 2026-12-25.
- Người dùng xác nhận 2026-12-25: giờ làm việc 8:00-17:00, nghỉ 12:00-13:00; đổi lịch là đổi cả ngày và giờ; trùng giờ thì báo và cho chỉnh các việc bị ảnh hưởng; hạn của việc định kỳ chỉ là deadline, việc thật chia nhiều bước ở nhiều ngày.
- Giả định (người dùng xác nhận 2026-12-25): Trùng giờ xét cả khi dời sang ngày khác và khi thêm việc mới, không chỉ khi đổi giờ trong ngày; luôn được chọn "Vẫn để trùng".
- Giả định (người dùng xác nhận 2026-12-25): Việc kéo qua trưa thì cộng thêm 1 giờ nghỉ trưa vào giờ kết thúc.
- Giả định (người dùng xác nhận 2026-12-25): Người làm được tự chia bước và ghi số giờ từng bước của việc mình được giao; số giờ của việc khi đó là tổng các bước.
- Giả định (người dùng xác nhận 2026-12-25): Bước của việc định kỳ hằng tháng nằm trong tháng đó, không khai được ngày thuộc tháng trước.
- Giả định (triển khai): Đổi ngày trong bảng kế hoạch dự án mà bị trùng giờ thì không hỏi, chỉ có dấu "Trùng giờ".
- Giả định (triển khai): Sửa việc mà cần lý do thì hỏi trong cửa sổ nhỏ, cùng một cửa sổ với khi dời ngày.
- Giả định (triển khai): Trong bảng các bước, giờ bắt đầu chọn từ danh sách 06:00-21:45, có lựa chọn "Để trống"; giờ khác thì nhập ở nút "Sửa" của bước.
- Giả định (triển khai): Bước của việc định kỳ chỉ có tên, ngày, giờ, số giờ; người làm từng bước thì chọn trong việc đã tạo.
- Mở rộng 2026-12-27 (lần 6, người dùng đồng ý): nhóm A nhập thời lượng và chia bước dễ hơn; nhóm B dự kiến trễ, tăng ca, email buổi sáng có thêm mục. Chi tiết: `docs/plans/so_tasks-extension-20261227.md`. Email tổng kết tuần và email soạn sẵn làm đợt sau.
- Người dùng chọn 2026-12-27: chọn thời lượng từ danh sách; bắt buộc có thời lượng khi có giờ bắt đầu; có cả bảng nhập bước và ô gõ nhanh; chia bước ngay khi tạo việc; dời quá hạn chỉ báo, không duyệt; báo người phụ trách dự án, việc ngoài dự án báo trưởng phòng và trưởng team; tăng ca tự khai, không duyệt, không giới hạn, mọi ngày.
- Giả định (người dùng xác nhận 2026-12-27): Quản lý khai giúp được tăng ca của mọi người; mọi thành viên xem được tăng ca của nhau.
- Giả định (người dùng xác nhận 2026-12-27): Tăng ca ngày thường nằm ngoài 8:00-17:00.
- Giả định (người dùng xác nhận 2026-12-27): Không gửi email buổi sáng vào thứ 7, Chủ nhật, kể cả khi có người tăng ca.
- Giả định (người dùng xác nhận 2026-12-27): Việc mới được giao không gồm việc định kỳ do ứng dụng tạo.
- Giả định (triển khai): Người làm được điền thời lượng cho việc được giao khi việc chưa có thời lượng; đã có rồi thì chỉ người có quyền sửa việc đổi được.
- Giả định (triển khai): Câu báo ngày nghỉ giữ nguyên như trước, dưới câu báo có dòng nhắc khai tăng ca; việc nhiều người mà mới có người khai thì ghi tên người chưa khai.
- Giả định (triển khai): Ngày nghỉ chưa ai khai tăng ca mà còn việc xếp từ trước thì quá tải vẫn tính theo 8 giờ; việc đó vẫn giao lại được cho người khác.
- Giả định (triển khai): Xếp ngày lần đầu cho một bước mà đã sau deadline thì ghi vào lịch sử cùng lý do, không tính là một lần dời và không hoàn tác được.
- Giả định (triển khai): Email buổi sáng chỉ có mục Trễ hạn, Hôm nay trống vẫn được gửi khi có việc mới giao, việc trùng giờ hoặc việc bị dời quá hạn.
- Mở rộng 2026-12-27 (lần 7, người dùng đồng ý): Thành viên tự tạo việc định kỳ cho mình và sửa bước của việc định kỳ được giao. Chi tiết: `docs/plans/so_tasks-extension-20261227-dinhky.md`.
- Giả định (người dùng xác nhận 2026-12-27): Việc sinh ra từ khai báo tự tạo thì người làm đổi được hạn và hủy được, như việc tự thêm.
- Mở rộng 2026-12-27 (lần 8, người dùng đồng ý): nhóm C email tổng kết tuần; nhóm D quy trình doanh thu với email soạn sẵn dùng chung. Chi tiết: `docs/plans/so_tasks-extension-20261227-email.md`.
- Người dùng xác nhận 2026-12-27: gửi email là bước 1 của quy trình xác nhận doanh thu; 6 việc dùng chung một email, gửi một lần thì bước 1 của cả 6 việc xong; gửi từ hộp thư người bấm; sửa được hết trước khi gửi; chưa gửi thì nhắc người làm; người nhận tổng kết tuần chọn trong Cài đặt; nội dung gồm đã xong, đang trễ, công việc dự kiến tuần tới.
- Giả định (người dùng xác nhận 2026-12-27): Email tổng kết tuần đi lúc 07:30 ngày làm việc đầu tuần, thay cho 16:00 thứ 6 đã chọn: ứng dụng chỉ có một lịch gửi email mỗi ngày, thêm lịch riêng cần người phụ trách khung sườn đồng ý.
- Giả định (người dùng xác nhận 2026-12-27): Hạn phản hồi là 1 ngày làm việc sau ngày gửi; ngày gửi bản final là ngày làm việc đầu tiên của tháng sau.
- Giả định (người dùng xác nhận 2026-12-27): Chưa có biểu đồ và tải file Excel trong email; bảng thì dán từ Excel.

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
| BR-45 | `models/clock.py::WorkSpan`, `business/schedule_business.py::DayEndRule`; màn hình: `components/task_fields.py::span_caption` |
| BR-46 | `business/board_business.py::BoardBusiness.parts_of`, `current_part`, `day_views`; `ScheduleBusiness.followed`; `task_rules.py::StepDatesRule`, `StepHoursRule`; màn hình: `components/task_steps.py` |
| BR-47 | `business/schedule_business.py::ScheduleBusiness.clashes`, `settled`; màn hình: `components/schedule_dialogs.py::clash_window`, `components/submit.py` |
| BR-48 | `ScheduleBusiness.moved`, `draft_history`; `business/move_business.py`; màn hình: `components/schedule_dialogs.py::move_window` |
| BR-49 | `business/recurring_business.py::RecurringStepsRule`, `steps_of`; màn hình: `components/recurring_dialog.py` |
| BR-50 | `models/clock.py::DURATIONS`, `parse_day`; `business/task_rules.py::DurationRule`; màn hình: `components/task_fields.py::duration_input`, `components/step_table.py` |
| BR-51 | `business/board_business.py::BoardBusiness.risks`; màn hình: `components/risk_list.py` |
| BR-52, BR-55 | `business/mail_business.py::MailBusiness.pushed_for`, `given_to`, `clashes_of`; `builders/mail_builders.py` |
| BR-53 | `business/overtime_business.py`, `services/save_holidays_service.py`; màn hình: `components/overtime_dialog.py` |
| BR-54 | `BoardBusiness.limit_on`, `day_violation`; `business/week_business.py`; màn hình: `components/week_grid.py`, `components/month_grid.py` |
| BR-56 | `business/recurring_business.py::RecurringOwnerRule`, `RecurringBusiness.access`, `ensure_own`; `access_business.py::self_added`; màn hình: `pages/recurring_page.py`, `components/recurring_dialog.py` |
| BR-57 | `business/weekly_business.py::WeeklyBusiness`, `builders/mail_builders.py::WeeklyMailBuilder`, `services/send_morning_mail_service.py`; màn hình: `pages/settings_page.py` |
| BR-58 | `business/recurring_business.py::PreviousMonthRule`, `RecurringBusiness._step_days`; màn hình: `components/recurring_dialog.py` |
| BR-59 | `business/email_business.py::TemplateOwnerRule`, `TemplateNameRule`, `AddressesRule`, `TemplateInUseRule`; `recurring_business.py::EmailChoiceRule`; `models/emails.py`; màn hình: `components/template_dialog.py`, `components/mail_parts.py` |
| BR-60 | `business/email_business.py::EmailBusiness.auto_values`, `filled`, `fields`, `MailContentRule` |
| BR-61 | `business/board_business.py::BoardBusiness.merged`, `email_steps`; `ScheduleBusiness._shared`; `step_business.py::EmailStepRule`; `EmailBusiness.finished` |
| BR-62 | `business/email_business.py::EmailSentRule`, `EmailFilledRule`, `ensure_confirmed`; `services/update_task_service.py`; `mail_business.py::unsent_for`; màn hình: `components/email_tab.py` |
| BR-31 | `frontend/features/so_tasks/components/task_card.py::NEXT_STEPS` |
| BR-33 | `business/week_business.py::WeekBusiness.month`, `components/month_grid.py` |
| BR-35 | `business/task_business.py::TaskBusiness.ordered`, `components/board.py` |
| BR-36 | `business/project_business.py::ProjectBusiness.timeline`, `components/week_progress.py` |
