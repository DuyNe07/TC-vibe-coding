# Chấm công

| Feature key | `attendance` (= folder name in `backend/features/` and `frontend/features/`) |
|---|---|
| Home group (Nhóm trên Trang chủ) | Nhân sự |
| Icon (Biểu tượng) | 🧵 |
| Owner (Người phụ trách) | AI Team |
| Status (Trạng thái) | Implemented |
| Last updated | 2026-12-31 |

## 1. Goal (Mục tiêu)
Mỗi kỳ lương HR gửi hai file: giờ bấm vân tay và bảng chấm công tổng hợp. Ứng dụng gộp hai file, lưu lại theo từng
người từng ngày, để nhân viên tự thấy ngày nào thiếu vân tay, thiếu phép hoặc hụt giờ trước khi HR chốt lương; HR và
quản lý xem được tổng ngày công theo nhóm và theo người.

## 2. Actors (Người dùng)
| Actor | Description |
|---|---|
| Nhân viên | Xem chấm công của chính mình |
| Quản lý / HR xem dữ liệu | Xem dữ liệu của tất cả, lọc theo nhóm và người, xuất Excel |
| HR nhập dữ liệu | Tải hai file lên mỗi kỳ, tải lại sau khi điều chỉnh phép |

Quyền mở từng màn hình do quản trị viên đặt ở `/admin`. Ứng dụng đặt là công khai với hai màn hình "Chấm công
của tôi" và "Dữ liệu chấm công"; "Nhập dữ liệu" luôn riêng tư, chỉ dành cho quản trị viên (chủ app chốt 31/12/2026).

## 3. Glossary (Thuật ngữ)
| Term | Meaning |
|---|---|
| Ngày chốt | Ngày HR chốt số liệu của một file; file chốt sau thay file chốt trước |
| Ngày công | Đủ giờ của ca = 1. Phép đủ 8 giờ = 1. Nghỉ lễ = 1 |
| Công HR | "Công hưởng lương" in trong file của HR, quy đổi 8 giờ = 1 công (một ngày văn phòng 9 giờ = 1,125) |
| Bù phép | Lần trước để trống, lần sau có phép |
| Hụt phép | Có phép nhưng không đủ giờ của ngày |

## 4. Data (Dữ liệu)
### 4.1 Bảng công một người trong một kỳ (`Timesheet`)
Mã nhân viên, kỳ lương, họ tên, đường dẫn đơn vị (khối > phòng > nhóm > tổ), từng ngày (ca, giờ ca, giờ vào, giờ ra, giờ
máy tính, mã công của HR, ngày chốt của từng nguồn), các lần thay đổi, tổng công HR in trong file.
### 4.2 Lần tải lên (`ImportBatch`)
Tên file, loại, ngày chốt, từ ngày – đến ngày, số nhân viên, số ngày mới / điều chỉnh / giữ bản mới hơn, ai tải, lúc nào.
### 4.3 Hồ sơ nhân viên của tài khoản (khung sườn, `core__employee_profile`)
Tài khoản, mã nhân viên, email. Dùng chung cho mọi ứng dụng; quản trị viên sửa ở `/admin`, thẻ Tài khoản.

## 5. Input / output files (File nhập / xuất)
| File | Direction (in/out) | Format | Columns / placeholders |
|---|---|---|---|
| Chi tiết vào ra (IN_OUT) | in | .xls, .xlsx | MA NV, HỌ TÊN, NGÀY, CA, BP, GIỜ VÀO, GIỜ RA (giờ ca), GIỜ BẤM VÀO, GIỜ BẤM RA, TỔNG GIỜ THỰC TẾ |
| Bảng chấm công (CHAM CONG) | in | .xlsx, .xls | Dòng "Từ ngày ... Đến ngày ..."; STT, Mã NV, Họ tên, mỗi ngày một cột `dd/mm`; dòng tên đơn vị thụt lề theo cấp; các cột tổng công |
| Báo cáo kỳ lương | out | .xlsx | Sheet "Tổng hợp" (mỗi người một dòng), "Chi tiết từng ngày" |

Mã trong bảng chấm công: `X_HC`, `X`, `X_SX`, `X_BX`, `XN` đi làm; `CT` công tác; `Cth` giờ con nhỏ; `CT7` công sáng thứ 7;
`OT15` / `OT20` / `OT30` (thêm `N` = đêm) tăng ca; `F` phép; `R` việc riêng có lương; `L` lễ; `Ô`, `CÔ`, `HS`, `DS`, `DSTS`,
`KT` hưởng BHXH; `Ro`, `NK` không lương. Mã chưa biết vẫn hiện nguyên mã.

## 6. Use cases (Nghiệp vụ)
### UC-01: Kiểm tra file trước khi lưu
HR kéo một hoặc nhiều file vào hai ô. Ứng dụng tự nhận loại file theo nội dung, cho biết kỳ lương, số nhân viên, số ngày
mới, số ngày thay đổi so với lần trước và danh sách ngày thay đổi. Chưa lưu gì. File lỗi được nêu tên. Rules: BR-01, BR-02.
### UC-02: Lưu file chấm công
Lưu tất cả file hoặc không file nào. Mã, họ tên và đơn vị của nhân viên trong file được đưa vào danh bạ nhân sự dùng
chung, nhờ đó tài khoản đã đăng ký được xác định ngay. Rules: BR-01, BR-02.
### UC-03: Lịch sử tải lên
### UC-04: Kiểm tra tài khoản đã có mã nhân viên và email chưa
### UC-05: Lưu mã nhân viên và email của tôi
Chỉ hỏi khi tài khoản chưa có (người tự đăng ký đã nhập sẵn). Mã chưa được đối chiếu với dữ liệu, ví dụ gõ nhầm lúc đăng
ký, thì người dùng tự sửa được. Mã chưa có trong dữ liệu thì hỏi lại một lần rồi mới lưu. Rules: BR-09, BR-10.
### UC-06: Xem chấm công của tôi
Mã nhân viên lấy từ tài khoản đang đăng nhập, không nhập được mã của người khác. Rules: BR-03 đến BR-08.
### UC-07: Xem dữ liệu chấm công theo kỳ và nhóm
### UC-08: Xem chấm công của một nhân viên
### UC-09: Tải báo cáo Excel
### UC-10: Xem Wrapped đi làm của tôi
Mở lại bản đã khởi tạo; chỉ xem được bản của chính mình. HR có số liệu mới hơn thì hiện nút khởi tạo lại. Rules: BR-11 đến BR-13.
### UC-11: Khởi tạo Wrapped đi làm của tôi
Người dùng bấm nút và chờ. So một người với cả công ty thì phải tính cả công ty, nên người bấm đầu tiên tính luôn cho mọi
người; những người bấm sau chỉ mở bản của mình. Rules: BR-11, BR-12, BR-13.

## 7. Business rules (Quy tắc nghiệp vụ)
| ID | Rule | Error message shown to user (VI) |
|---|---|---|
| BR-01 | Đến hết 15/12/2026: kỳ lương từ ngày 16 tháng trước đến ngày 15. Từ 01/01/2027: từ ngày 1 đến ngày cuối tháng. Các ngày 16/12 – 31/12/2026 là kỳ riêng "Chuyển kỳ cuối 2026". Kỳ được tính từ từng ngày, không theo tên file | |
| BR-02 | Hai file nói khác nhau về một ngày: dùng file có ngày chốt sau; cùng ngày chốt thì dùng file tải lên sau. Ô trống trong file sau cũng thay ô có dữ liệu trong file trước. File cũ tải lên muộn không ghi đè và màn hình báo có bao nhiêu ngày không được áp dụng. Hai file cùng loại, cùng ngày cuối, tải cùng lúc mà ghi khác nhau thì được cảnh báo. Mỗi lần thay đổi giữ lại nội dung trước và sau, ghi chú "Bù phép", "Rút phép" hoặc "Điều chỉnh" | |
| BR-03 | Đủ công = đủ giờ của ca: hành chánh 9 giờ, kho / bốc xếp 8,5 giờ, ca sản xuất 8 giờ. Hụt dưới 1 phút không tính; thiếu dưới 30 phút thì không cần xác nhận; từ 30 phút trở lên thì cần xác nhận. Cả hai đều hiện "Thiếu giờ", màu vàng | |
| BR-04 | Ngày chỉ nghỉ phép: đủ khi có 8 giờ. Ngày vừa làm vừa phép: cộng lại phải đủ giờ của ca. Thiếu thì hiện "Thiếu giờ", ghi chú "Hụt phép" | |
| BR-05 | Không có vân tay nhưng HR ghi đủ công: "HR bổ sung", màu xanh lá, không cần xác nhận (chủ app chốt 31/12/2026). Chỉ có một lần bấm (hoặc hai lần cách nhau dưới 5 phút) và chưa có công: "Thiếu vân tay", giờ còn thiếu hiện `--:--`. Không có vân tay, không có phép: cũng là "Thiếu vân tay". Ngày chưa có file chi tiết vào ra thì không kết luận gì về vân tay: HR để trống thì hiện "Chưa có công" | |
| BR-06 | Thứ 7, Chủ nhật để trống không tính là thiếu. Người làm ca 12 giờ (`S_MT`, `D_MT`, `T7CN*`) nghỉ luân phiên: ngày để trống là ngày nghỉ, ngày có bấm vân tay hoặc có công vẫn kiểm tra như thường | |
| BR-07 | Khi chưa có bảng chấm công của HR: tạm tính theo giờ của máy và báo là đang tạm tính | |
| BR-08 | Từ 5 ngày làm việc trống liên tục trước ngày đầu tiên hoặc sau ngày cuối cùng có chấm công: không tính là thiếu (mới vào, đã nghỉ) | |
| BR-09 | Một mã nhân viên gắn với một tài khoản. Người dùng tự nhập một lần (hoặc lúc đăng ký tài khoản). Mã chưa đối chiếu được với dữ liệu thì họ tự sửa được; đã đối chiếu rồi thì chỉ quản trị viên sửa | Mã nhân viên ... đã gắn với một tài khoản khác. |
| BR-10 | Họ tên của tài khoản phải gồm đúng các chữ trong họ tên nhân viên, không thừa không thiếu (không phân biệt dấu và thứ tự; bỏ qua phần ghi chú sau dấu ngoặc hoặc " - "; tài khoản chỉ ghi hai chữ thì so họ và tên gọi). Tài khoản chưa có họ tên phải nhờ quản trị viên gắn mã. Mã nhập khi chưa có dữ liệu được kiểm tra lại lúc xem. Quản trị viên không bị kiểm tra | Mã này thuộc về một nhân viên khác tên với tài khoản của bạn. Hãy kiểm tra lại mã, hoặc nhờ quản trị viên gắn mã giúp. |
| BR-11 | Wrapped, phần cá nhân: chỉ tính các ngày trong năm 2026 có đủ hai lần bấm. Giờ thường đến / về là trung vị của ca làm nhiều nhất. Sớm quá 4 giờ trước ca hoặc trễ quá 8 giờ sau ca thì bỏ. Chuỗi chuyên cần: các ngày làm đủ 8 giờ liên tiếp, bỏ qua thứ 7, Chủ nhật, lễ; ngày phép làm đứt chuỗi. Kỳ nghỉ dài nhất chỉ tính phép `F`, không tính ốm, thai sản. Suýt trễ: vào trước giờ ca từ 1 giây đến 10 phút. Ngày ở công ty lâu nhất: ngày có lần bấm vào và bấm ra xa nhau nhất. Hôm vắng nhất: ngày ít người nhất mà người đó vẫn đi làm, chỉ hiện khi số người không quá 60% ngày thường. Ngày đầu tiên xuất hiện sau ngày đầu của dữ liệu hơn 14 ngày: coi là vào giữa năm | Mã ... chưa có đủ giờ vào ra trong năm 2026 để làm Wrapped. |
| BR-12 | Wrapped, so với người khác: đến sớm / về trễ tính theo số phút trước giờ vào ca / sau giờ tan ca (công bằng giữa các ca). Chỉ xếp hạng người có từ 20 ngày bấm đủ và còn đi làm trong 45 ngày cuối. Người hay chấm công cùng lúc: trung bình và trung vị giờ vào, giờ ra gần nhau nhất, lệch không quá 5 phút. Nhân vật: thói quen khác mọi người nhất trong 17 loại, có từ 3 ngày trở lên (Gà sớm từ 15 phút, Cú về sau từ 30 phút, Đồng Hồ lệch dưới 5 phút, Thỏ còn 3 đến 7 phút, Báo còn 0 đến 2 phút, Rùa trễ 1 đến 15 phút, Ong có tăng ca, Lạc Đà tăng ca từ 2 giờ, Mèo đủ công và về trong 10 phút, Kiến đủ công, Gấu nghỉ phép, Sói cuối tuần, Cá Heo vào và ra lệch không quá 10 phút, Tắc Kè đổi ca, Sư Tử trong 5% đến đầu tiên, Dơi trong 5% về cuối, Cánh Cụt vào cùng đồng đội trong 2 phút). Ngày đầu tiên và cột mốc giờ làm (100, 500, 1.000, 1.500, 2.000 giờ, gồm tăng ca): thứ hạng cho phép đồng hạng | |
| BR-13 | Wrapped, team = đơn vị nhỏ nhất có từ 3 người, nhỏ hơn thì gộp lên đơn vị trên. Chuyên cần nhất = nhiều ngày đủ công nhất; siêng năng nhất = nhiều giờ làm nhất. Không nêu tên ai lười (chủ khung sườn chốt 31/12/2026). Buổi sáng của team không hiện khi người đầu và người cuối cách nhau quá 4 giờ; cặp bài trùng lệch không quá 5 phút | |
| BR-14 | Wrapped, phần riêng của từng người: mỗi số liệu so với cả công ty thành "top x%", càng nhỏ càng hiếm. Các trang cá nhân kể từ thường đến hiếm, và chỉ giữ ba trong số các trang phụ hiếm nhất. Điều được trân trọng nhất = điều hiếm nhất (chỉ xét khi trong nửa trên công ty); không có thì là số ngày có mặt. Lá thư chỉ có lời chúc, hai lời đầu chọn theo hai điều hiếm nhất, không nhắc con số. Câu so sánh với người khác chỉ hiện khi người đó ở nửa trên công ty. 12 huy hiệu; dưới 3 huy hiệu thì không hiện trang | |

## 8. Screens (Màn hình)
### Giao diện đã chốt (UI concept)
Mỗi ngày là một ô tô màu: xanh lá = đủ công, vàng = thiếu giờ, đỏ = thiếu vân tay, xanh lam nhạt = nghỉ phép, tím nhạt =
nghỉ lễ, xám = ngày nghỉ. Trong ô chỉ có ngày, giờ vào – ra và tên trạng thái khi cần; không có câu giải thích. Phía trên lịch
là chú thích màu kèm số ngày. Tuần xếp bảy cột như thẻ chấm công, giờ vào và giờ ra cỡ lớn. Góc trên bên phải ghi ngày cập
nhật dữ liệu lần cuối = ngày HR chốt số liệu mới nhất đã lưu (không phải ngày tải file lên), chung cho mọi người. Cột ghi chú chỉ có vài từ ("Bù phép", "Rút phép", "Hụt phép"); nội dung trước và
sau của một lần điều chỉnh nằm ở thẻ Điều chỉnh của màn hình Dữ liệu chấm công.

### Screen 1: Chấm công của tôi (landing page)
- Hộp nhập mã nhân viên + email, tự mở khi tài khoản chưa có; lưu xong báo thành công.
- Chọn kỳ lương; câu kết luận ("Còn 3 ngày cần xác nhận với HR"); ngày công, ngày phép, giờ thiếu, tăng ca.
- Thẻ Lịch chấm công (cả kỳ / từng tuần), Báo cáo (nhận xét, giờ công mỗi ngày, đến sớm hay trễ, so với kỳ trước), Từng ngày.
### Screen 1b: Wrapped đi làm 2026 (ngay dưới Chấm công của tôi)
- Thẻ có nút Khởi tạo Wrapped của tôi, khung dệt trong lúc chờ, rồi nút Mở Wrapped của tôi.
- Wrapped phủ kín màn hình, ba phần (bạn, team, công ty) có lời dẫn và câu đố, khoảng 50 trang, bấm / vuốt / phím mũi tên để qua trang; trang nào thiếu dữ liệu thì tự ẩn.
- Chỉ lưu ảnh ở trang cuối: từng ảnh hoặc tất cả; lời dẫn và câu đố không nằm trong bộ ảnh. Người đã xem rồi có nút vào thẳng bộ ảnh. Vẽ bằng HTML + CSS + JavaScript (chủ khung sườn yêu cầu 31/12/2026).
### Screen 2: Dữ liệu chấm công
- Lọc kỳ, nhóm, người. Danh sách (tick một dòng để mở lịch của người đó, xuất Excel), Biểu đồ, Điều chỉnh.
### Screen 3: Nhập dữ liệu
- Hai ô tải file, ngày chốt (có thể để trống), Kiểm tra file, Lưu vào hệ thống, danh sách đã tải lên.

## 9. Acceptance criteria (Tiêu chí nghiệm thu)
- [x] AC-01: Tải cặp file tháng 10 và tháng 12/2026, mỗi ngày đúng giờ và mã công của file.
- [x] AC-02: Tải lại cùng file: không ngày nào thay đổi.
- [x] AC-03: File lần 2 có phép ở ngày lần 1 để trống: ngày đó thành nghỉ phép và có ghi chú "Bù phép".
- [x] AC-04: Ngày 16/12 – 31/12/2026 và ngày 01/01/2027 nằm ở đúng kỳ.
- [x] AC-05: Tài khoản đã có mã và email không bị hỏi lại; không xem được dữ liệu của mã khác.

## 10. Open questions (Câu hỏi mở)
- Giả định (triển khai): file của HR chạy từ ngày 16 đến ngày 15, nên kỳ 2026 dùng 16 → 15 (không phải 15 → 15).
- Giả định (triển khai): kỳ từ 2027 đến hết ngày cuối tháng (28 đến 31), không dừng ở ngày 30.
- Giả định (triển khai): 16/12 – 31/12/2026 là kỳ riêng; HR quyết định trả lương phần này vào tháng nào.
- Giả định (triển khai): ngày không có vân tay mà HR ghi `9,X_HC` là công được bổ sung, không phải phép (phép có mã `F`, 8 giờ).
- Giả định (triển khai): thứ 7 để trống của ca sản xuất không báo thiếu, vì file không nói thứ 7 nào phải đi làm.
- Chưa làm: email tự động nhắc thiếu vân tay. Email của từng người đã được lưu sẵn cho việc này.

## 11. Implementation map (filled by the AI)
| Spec item | Code |
|---|---|
| UC-01 | `AttendanceController.preview_import()` -> `services/preview_import_service.py` |
| UC-02 | `commit_import()` -> `services/commit_import_service.py` |
| UC-03 | `list_imports()` -> `services/list_imports_service.py` |
| UC-04, UC-05 | `get_my_profile()`, `save_my_profile()` -> `services/*_my_profile_service.py`, `backend/core/profile/` |
| UC-06 | `get_my_timesheet()` -> `services/get_my_timesheet_service.py` |
| UC-07 | `get_overview()` -> `services/get_overview_service.py` |
| UC-08 | `get_person_timesheet()` -> `services/get_person_timesheet_service.py` |
| UC-09 | `export_overview()` -> `services/export_overview_service.py` |
| UC-10, UC-11 | `get_my_wrapped()`, `create_my_wrapped()` -> `services/get_my_wrapped_service.py`, `create_my_wrapped_service.py` |
| BR-01 | `business/pay_period_business.py` |
| BR-02 | `business/merge_business.py` |
| BR-03 – BR-07 | `business/day_business.py` |
| BR-08 | `business/period_business.py` |
| BR-09 | `backend/core/profile/employee_profile.py` |
| BR-10 | `business/profile_rules.py::OwnCodeRule` |
| BR-11 | `business/wrapped_person_business.py` |
| BR-12, BR-13 | `business/wrapped_company_business.py` |
| BR-14 | `business/wrapped_company_business.py` (top x%, huy hiệu, cột mốc); `components/wrapped/letter.js`, `story.js` (chọn và xếp trang) |
| Screen 1b | `frontend/features/attendance/pages/wrapped_page.py`, `components/wrapped_view.py`, `components/wrapped/` (xem thử: `preview.html`) |
| Đọc file | `builders/file_builder.py`, `punch_file_builder.py`, `summary_file_builder.py` |
| Screen 1, 2, 3 | `frontend/features/attendance/pages/my_page.py`, `data_page.py`, `import_page.py` |
| Lịch tô màu | `frontend/core/components/day_calendar.py`, `frontend/features/attendance/components/day_marks.py` |
