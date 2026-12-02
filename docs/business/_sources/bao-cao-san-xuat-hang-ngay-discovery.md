# Ghi chép tìm hiểu nghiệp vụ: Báo cáo sản xuất hằng ngày (Daily Production Report)
| Ngày | 2026-12-01 |
|---|---|
| Người trao đổi | Nguyen Hoang Anh Thy - Productivity Innovation (PI) Team - ESI |
| Trạng thái | Đã xác nhận với người dùng |

> Ghi chép này đi cùng dự án lên git nên chỉ chép vài con số minh hoạ cách trình bày, không chép dữ liệu thật hàng loạt.
> File mẫu gốc nằm ở `C:\Users\DELL\Downloads\` (xem mục 3).

## 1. Công việc hiện tại
- Mỗi ngày người phụ trách (PI Team) gửi mail tiếng Anh "[<ngày>] DAILY PRODUCTION REPORT" cho Ban giám đốc và các
  quản lý (khoảng 40 người nhận), báo số sản xuất của ngày hôm trước. Sáng thứ Hai báo số thứ Bảy; Chủ nhật, ngày lễ
  không báo (ghi "Nghỉ").
- Số liệu gom từ 8 ngành, mỗi ngành 1-2 người gửi (đa số 1), qua nhiều đường: mail (Excel theo mẫu riêng của ngành),
  Zalo (Excel + ảnh chụp), hệ thống Shopfloor. Người phụ trách gom, tự tính %, gõ lại vào mail, viết ghi chú lý do.
- Hạn ngành gửi số: trước 10:00 sáng.
- Yêu cầu của cấp trên (COO, mail 26/11/2026): tự động hoá báo cáo, báo cáo phải luôn có kể cả khi người phụ trách
  nghỉ, để người phụ trách dành thời gian cho việc đo năng suất và cải tiến.

## 2. Mong muốn (kết quả cuối cùng)
- Ngành tự vào app điền số trong ngày + ghi chú; app tự tính %, tự ghép báo cáo và soạn sẵn nội dung mail tiếng Anh
  đúng mẫu hiện nay (lời chào "Dear Mr. Song, Mr. Brian", 6 phần, ghi chú, chữ ký).
- Người phụ trách (hoặc người duyệt thay khi vắng) xem lại, sửa ghi chú, bấm "Duyệt" (chốt số, ngành không sửa được
  nữa), rồi "Chép nội dung" dán vào Outlook gửi đi, hoặc "Tải Excel".
- Ban giám đốc mở app xem báo cáo ngày đã duyệt (ngày bất kỳ).
- Màn hình theo dõi: ngành nào đã gửi / chưa gửi / gửi trễ sau 10:00.
- Lưu số liệu mọi ngày; đưa lịch sử cũ vào app (kèm ghi chú).

## 3. Dữ liệu vào (file mẫu đã xem)
Mẫu mail: `28th NOV DAILY PRODUCTION REPORT.msg` - 6 phần, mỗi phần một bảng + "*Note":
1. **Knitting HCM:** sản lượng kg theo loại: Inside - Sale order (mục tiêu 26.500), Inside - Processing order (2.750),
   Outside - Outsourcing (3.250), Total (32.500) - mục tiêu / thực tế / %. Máy chạy: Single (103 máy), Double (86),
   Total Knitting (189), Yoko (85) - số máy / máy chạy / %.
   **Knitting ĐN:** sản lượng mét (mục tiêu 4.612) / thực tế / %; máy Warp Knit + Circular Knit (23 máy) / chạy / %.
2. **Weaving HCM:** mục tiêu mét (41.500) / sản lượng / % đạt / hàng loại A / % loại A; máy Loom (137), Twisting (39),
   Sizing (1) - số máy / chạy / %.
3. **Dyeing HCM:** Dyeing production, Pre-setting Tenter, Finish Tenter, Inbound warehouse (Sales order, Processing
   order) - công suất hoặc mục tiêu (kg) / thực tế / %; Re-dye ratio %; Dyeing workshop (by time) %.
4. **Sewing:** theo xưởng XM2, XM3, XM5, XM1 (VL) 29 chuyền cũ, XM1 (VL) 3 chuyền mới: Actual MO full day ($),
   Working hours, Target MO 8h, MO 8h, % ; Output target by SMV (pcs), Output (pcs), Efficiency %; Target cutting,
   Actual cutting, % cutting; % Matching style; Direct sewers (người).
5. **Spinning:** Mill 1, Mill 4 - máy Spinning và MVS: tổng máy / máy đóng / máy chạy; sản lượng ngày (kg) mục tiêu /
   thực tế; nhập kho; % đạt.
6. **TCDN Dyeing (yds):** Dyeing output (công suất 74.000), Production inspection (60.000), Inbound warehouse (60.000)
   - công suất / thực tế / %; Re-dye %; Defect % (mục tiêu 1%).

File ngành gửi (đã xem):
- `KNITTING - MONTHLY REPORT PRODUCTION- NOVEMBER 2026.xls`: 12 sheet (JANUARY..DECEMBER), mỗi ngày một cột
  (Nov.01...). Dòng: Inside Target Fabric/Yoko; Actual Sale/Processing/Yoko; Performance %; M/C active Single/Double/
  Yoko; Outside Actual Sale/Processing/Yoko; Total; Inbound; Outbound.
- `DYEING - DAILY PRODUCTION REPORT 2026 - T09.xlsx`: sheet `Daily report` mỗi ngày một cột, Plan/Actual kg cho
  Greige input, Dyeing production, Pre-setting tenter, Finishing tenter, GC, Inbound warehouse (Total/TC/GC),
  Operation % (by kg, by time), Redye (% và kg); sheet `sl`, `KH`, `KHTT`: kế hoạch tháng.
- `SP DAYLY REPORT 27-29.11.2026- TỔNG HỢP.xls`: sheet `bao cao sl ngay` mỗi ngày một dòng cả năm, Sợi 1 và Sợi 4:
  tổng máy / máy đóng / máy huy động, lý do đóng máy, sản lượng máy sợi con, máy MVS, mục tiêu, nhập kho, % đạt;
  có dòng "NGHỈ LỄ", "ĐÓNG MÁY", "OF". Sheet `T11`: kế hoạch tháng theo máy MVS / RING.
- `Copy of VL +M1 + M3 + XM5 Biểu mẫu nhập Excel (CT ERP mới-WFX) 30.11 (002).xlsx`: mẫu nhập WFX theo chuyền / mã
  hàng (Factory, Customer, Style, PO#, Date, Line, Inline Qty, Product, Price, Turnover, Hours, Operator, Productivity
  M/O) - dữ liệu năm 2025, chưa có số cắt, % đồng bộ, số công nhân.
- Ảnh Dệt kim ĐN (28/11): theo mã vải TCFNO - số máy, roll, kg, mét, loại máy, ghi chú; dòng tổng (13 máy, 5.219 m).
- Ảnh Nhuộm ĐN (30/11): actual yds + % cho 3 dòng, % nhuộm lại, % lỗi.
- Ảnh Dệt thoi (30/11): máy chạy + %, kiểm hàng (số lượng, %, % loại A), máy hồ 1/1, máy se 38/39.

## 4. Dữ liệu ra
- Nội dung mail tiếng Anh soạn sẵn đúng mẫu (nút "Chép nội dung"), người phụ trách tự dán vào Outlook và gửi.
- File Excel báo cáo ngày (trình bày giống mail).
- Màn hình báo cáo ngày cho Ban giám đốc.
- Người nhận: Ban giám đốc và quản lý các ngành (danh sách hiện có trong mail mẫu).

## 5. Quy tắc và cách tính đã biết
- % = thực tế ÷ mục tiêu (hoặc công suất); % máy = máy chạy ÷ tổng máy; % loại A = hàng loại A ÷ sản lượng.
- Mục tiêu: May đổi mỗi ngày (ngành May điền); Nhuộm HCM đổi mỗi tháng theo kế hoạch đơn hàng (ngành Nhuộm nhập);
  các ngành còn lại cố định, chỉ người phụ trách được sửa. Mục tiêu Dệt kim HCM = 32.500 kg (số trong mail).
- Ngày báo cáo = ngày hôm trước; thứ Hai báo thứ Bảy; Chủ nhật, lễ = "Nghỉ".
- Hạn gửi 10:00; sau 10:00 là "gửi trễ".
- Sau khi duyệt, số liệu bị chốt, ngành không sửa được.
- Mail và ghi chú hoàn toàn bằng tiếng Anh; người phụ trách đọc lại ghi chú trước khi gửi.

## 6. Quy mô, tần suất, người dùng
- 1 báo cáo mỗi ngày làm việc; 8 ngành nhập (Dệt kim HCM, Dệt kim ĐN, Dệt thoi, Nhuộm HCM, May, Sợi 1, Sợi 4,
  Nhuộm ĐN), mỗi ngành 1-2 người; 1 người duyệt chính + người duyệt thay; Ban giám đốc và quản lý xem (khoảng 40 người).
- Dữ liệu nhỏ: vài chục số mỗi ngành mỗi ngày.

## 7. Chia thành chức năng
Một app: **Báo cáo sản xuất hằng ngày** (Daily Production Report) - các ngành tự gửi số, app soạn báo cáo và mail
tiếng Anh, người phụ trách duyệt, Ban giám đốc xem.
Màn hình:
1. Nhập số theo ngành (mỗi người chỉ thấy ngành mình): điền số, chọn câu ghi chú tiếng Anh có sẵn hoặc viết thêm, "Gửi".
2. Theo dõi gửi số: đã gửi / chưa gửi / gửi trễ.
3. Duyệt và soạn mail: xem báo cáo, sửa ghi chú, "Duyệt", "Chép nội dung", "Tải Excel".
4. Báo cáo ngày (Ban giám đốc): xem báo cáo đã duyệt của ngày bất kỳ.
5. Cài đặt: mục tiêu / công suất cố định, danh sách câu tiếng Anh hay dùng.
6. Đưa lịch sử cũ vào (kết hợp): đọc file sẵn có của Dệt kim HCM, Nhuộm HCM, Sợi; file Excel mẫu (mỗi dòng một ngày,
   có cột ghi chú) cho Dệt thoi, Dệt kim ĐN, Nhuộm ĐN, May và cho ghi chú của mọi ngành.

## 8. Khả năng đã kiểm tra
- Làm được: màn hình nhập số, ô ghi chú, tự tính %, theo dõi gửi số, duyệt / chốt, soạn sẵn nội dung mail, xuất Excel,
  lưu dữ liệu mọi ngày, Ban giám đốc xem trên app (cần tài khoản do quản trị viên tạo), đọc file Excel cũ của ngành,
  file Excel mẫu để đưa lịch sử.
- Làm được theo cách khác (người dùng đã đồng ý):
  - Tự dịch ghi chú tiếng Việt sang tiếng Anh: không có; thay bằng danh sách câu tiếng Anh có sẵn để chọn + ngành viết
    thêm tiếng Anh, người phụ trách sửa khi duyệt.
  - Nối thẳng Shopfloor: không có; ngành xuất Excel từ Shopfloor rồi tải lên / điền.
  - May tải file: đợt đầu May điền số theo 5 xưởng trên màn hình; thêm tải file khi có file Shopfloor tháng 11/2026.
  - Tải file mail cũ (.msg): không đọc được; thay bằng file Excel ngành + file Excel mẫu.
- Không làm được: gửi mail (cả mail báo cáo lẫn mail nhắc), gửi theo giờ cố định, đọc số trong ảnh chụp. Việc gửi mail
  tự động cần người phụ trách chung của hệ thống app bổ sung (và có thể IT cấp hộp mail) - ghi là mong muốn chờ bổ sung.
- Mở app từ ngoài công ty: tuỳ mạng công ty, người dùng hỏi bộ phận IT.

## 9. Chưa rõ - cần hỏi tiếp ở bước sau
- Đưa lịch sử cũ từ ngày nào (ví dụ 01/01/2026 hay từ tháng 11/2026).
- Số liệu ngành May đến từ đâu cụ thể (mục tiêu trên hệ thống + mail ngành gửi theo ngày); cách tính MO, MO 8h,
  hiệu suất, % đồng bộ nếu app tự tính hay ngành điền sẵn.
- Danh sách câu tiếng Anh ghi chú ban đầu.
- Ai là người duyệt thay khi người phụ trách vắng.
- Ô nào của Nhuộm HCM là "Capacity" và ô nào là "Target" (mail có cả hai, file ngành chỉ có Plan/Actual).
- Sợi: các ô "Inbound Output Warehouse" và mục tiêu lấy theo tháng hay theo ngày.

## 10. Ngoài phạm vi (đã thống nhất là không làm ở đợt này)
- Gửi mail tự động / nhắc ngành bằng mail (chờ hệ thống bổ sung).
- Đọc ảnh chụp, nối thẳng Shopfloor.
- Ngành May tải file Shopfloor (đợt sau, khi có file mẫu tháng 11/2026).
- Biểu đồ xu hướng theo tháng (đợt sau; dữ liệu đã được lưu sẵn).
