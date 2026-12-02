# Kế hoạch phân tích nghiệp vụ - Báo cáo sản xuất hằng ngày

| Ngày | 2026-12-01 |
|---|---|
| Nguồn chính | `docs/business/_sources/bao-cao-san-xuat-hang-ngay-discovery.md` (đã xác nhận), mail mẫu `28th NOV DAILY PRODUCTION REPORT.msg`, 4 file Excel và 5 ảnh người dùng gửi trong cuộc trò chuyện |
| Loại việc | Tài liệu MỚI |

> Bản kế hoạch trước (chuyển "Tính giá sợi" sang app mới, 2026-09-29) đã xong; nội dung cũ vẫn xem được trong lịch sử
> lưu trên GitHub.

## 1. Chia chức năng
Một chức năng:

| Mục | Nội dung |
|---|---|
| feature_key | `daily_production_report` |
| Tên hiển thị | Báo cáo sản xuất hằng ngày |
| Nhóm Trang chủ | Production (cùng nhóm với Sewing Performance) |
| Biểu tượng | 🏭 |
| Người phụ trách | PI Team - ESI |
| Mục tiêu | Các ngành tự gửi số sản xuất ngày; app tính %, ghép báo cáo, soạn sẵn mail tiếng Anh; người phụ trách duyệt; Ban giám đốc xem trên app |
| Người dùng | Người nhập số của 8 ngành, người duyệt (người phụ trách + người duyệt thay), người xem (Ban giám đốc, quản lý), quản trị viên |
| Use case dự kiến | nhập/gửi số ngành; xem tình trạng gửi số; xem báo cáo ngày; sửa ghi chú; duyệt; mở lại; chép nội dung mail; xuất Excel; xem báo cáo đã duyệt; cài mục tiêu cố định; nhập mục tiêu tháng Nhuộm; danh sách câu tiếng Anh; ngày nghỉ; tải file mẫu lịch sử; đọc file cũ Dệt kim / Nhuộm / Sợi; lưu lịch sử |
| Dữ liệu lưu lại | số ngành theo ngày (mỗi ngành một bản ghi / ngày), trạng thái gửi + thời gian gửi + người gửi, báo cáo ngày + trạng thái duyệt + người duyệt, mục tiêu cố định (có ngày hiệu lực), mục tiêu tháng Nhuộm, câu tiếng Anh mẫu, ngày nghỉ, nội dung đầu/cuối mail |
| File | xuất: báo cáo ngày .xlsx; file mẫu lịch sử .xlsx; vào: file mẫu lịch sử, file tháng Dệt kim HCM (.xls), file Nhuộm HCM (.xlsx), file Sợi (.xls) |
| Màn hình | 1 Nhập số theo ngành; 2 Theo dõi gửi số; 3 Duyệt và soạn mail; 4 Báo cáo ngày; 5 Cài đặt; 6 Đưa lịch sử cũ vào |

## 2. Bảng nguồn (source inventory)
| S-xx | Nội dung | Nguồn |
|---|---|---|
| S-01 | Mail hằng ngày tiếng Anh, 6 phần, ~40 người nhận, báo số ngày hôm trước | mail mẫu; discovery 1 |
| S-02 | 8 ngành, mỗi ngành 1-2 người gửi | discovery 1, 6 |
| S-03 | Hạn gửi 10:00, theo dõi đã gửi / chưa gửi / trễ | discovery 2, 5 |
| S-04 | Không tự gửi mail; soạn sẵn nội dung, chép dán vào Outlook | discovery 8 |
| S-05 | Duyệt / chốt, ngành không sửa sau khi duyệt; người duyệt thay | discovery 2, 5 |
| S-06 | Ban giám đốc xem báo cáo đã duyệt trên app | discovery 2 |
| S-07 | Xuất Excel báo cáo ngày | discovery 4 |
| S-08 | Ghi chú tiếng Anh: chọn câu có sẵn + viết thêm; người phụ trách sửa | discovery 8 |
| S-09 | Mục tiêu: May theo ngày, Nhuộm HCM theo tháng (ngành nhập), còn lại cố định (người phụ trách sửa) | discovery 5 |
| S-10 | Mục tiêu Dệt kim HCM 32.500 (26.500 / 2.750 / 3.250) | discovery 3, 5 |
| S-11 | Phần Dệt kim HCM: sản lượng 3 loại, máy Single / Double / Yoko | mail mục 1; file Knitting |
| S-12 | Phần Dệt kim ĐN: mét, máy Warp + Circular | mail mục 1; ảnh 28/11 |
| S-13 | Phần Dệt thoi: mét, loại A, máy Loom / Twisting / Sizing | mail mục 2; ảnh 30/11 |
| S-14 | Phần Nhuộm HCM: nhuộm, định hình, căng sấy, nhập kho (đơn bán, gia công), % nhuộm lại, % theo thời gian | mail mục 3; file Dyeing |
| S-15 | Phần May: 5 cột xưởng, MO, giờ, MO 8h, sản lượng, hiệu suất, cắt, % đồng bộ, công nhân | mail mục 4 |
| S-16 | Phần Sợi: Mill 1, Mill 4, máy sợi con + MVS, sản lượng, nhập kho, % | mail mục 5; file SP |
| S-17 | Phần Nhuộm ĐN (yds): nhuộm, kiểm hàng, nhập kho, % nhuộm lại, % lỗi (mục tiêu 1%) | mail mục 6; ảnh 30/11 |
| S-18 | Chủ nhật / lễ = Nghỉ; thứ Hai báo thứ Bảy | discovery 5 |
| S-19 | May đợt đầu điền trên màn hình theo 5 xưởng; tải file Shopfloor để sau | discovery 8, 10 |
| S-20 | Lưu số mọi ngày; đưa lịch sử cũ (kèm ghi chú) bằng cách kết hợp | discovery 7 |
| S-21 | Gửi mail tự động / dịch tự động / đọc ảnh / nối Shopfloor: ngoài phạm vi | discovery 10 |
| S-22 | Ghi chú mỗi phần trong mail, mặc định "The control number of ... is normal." | mail mẫu |

## 3. Cách tính đọc được từ mail mẫu (cần người dùng xác nhận)
- Dệt kim, Dệt thoi, Nhuộm ĐN, May (hiệu suất, cắt): % = thực tế ÷ mục tiêu (ví dụ 23.722 ÷ 26.500 = 89,5%).
- May: MO 8h = MO cả ngày × 8 ÷ giờ làm (46,29 × 8 ÷ 8,79 ≈ 42,13); % MO = MO 8h ÷ mục tiêu MO 8h (42,15 ÷ 46,09 = 91%).
- Nhuộm HCM: nhập kho % = (đơn bán + gia công) ÷ mục tiêu nhập kho ((21.535 + 6.750) ÷ 34.863 = 81%).
- Sợi: % đạt = nhập kho thực tế ÷ mục tiêu nhập kho (302 ÷ 500 = 60%; 36.753 ÷ 21.700 = 169,4%).

## 4. Câu hỏi (vòng 1)
1. Chạy ở đâu (máy của bạn / server công ty).
2. Lịch sử cũ đưa vào từ ngày nào.
3. Ngành May: ai điền, ô nào ngành điền, ô nào app tự tính.
4. Nhuộm HCM: mục tiêu ngày nhập thế nào; xác nhận cách tính nhập kho.
5. Sợi: xác nhận các cột; mục tiêu nhập kho cố định hay theo tháng.
6. Thiếu ngành khi duyệt: chặn hay ghi "Not submitted".
7. Trả lại số cho ngành sửa; ngành sửa sau khi gửi.
8. Ngày lễ: ai đánh dấu; có ngày Chủ nhật đi làm không.
9. Ghi chú: một ô cho mỗi ngành; ghép thế nào vào phần mail.
10. Đầu / cuối mail và tiêu đề cố định.

### Trả lời vòng 1 (2026-12-01)
1. Run mode = Server.
2. Lịch sử từ 01/01/2026, ngành nào có dữ liệu thì đưa từ ngày đó.
3. May: mỗi xưởng tự điền phần mình; ngành điền 9 ô, app tính MO 8h, % MO, hiệu suất, % cắt; cắt XM1 VL là số chung.
   Ngành May được chọn điền trên màn hình HOẶC tải file (làm cả 2 cách).
4. Nhuộm HCM: (b) ngành nhập tổng tháng + số ngày làm việc, app chia.
5. Sợi: mục tiêu nhập kho cố định, người phụ trách sửa.
6. Còn ngành chưa gửi -> không cho duyệt.
7. Ngành sửa được trước khi duyệt (ghi giờ sửa cuối); có "Trả lại" kèm lý do; có "Mở lại" sau khi duyệt.
8. Chủ nhật tự "Nghỉ", lễ do người phụ trách đánh dấu; Sợi có thể gửi số Chủ nhật: lưu, không đưa vào báo cáo.
9. Ghi chú mỗi ngành 1 ô, ghép theo phần, trống -> câu "normal". THÊM: người phụ trách cài ngưỡng, số dưới ngưỡng thì
   ngành bắt buộc ghi chú.
10. Tiêu đề tự theo ngày; lời chào, chữ ký sửa trong Cài đặt; chữ ký luôn là tên người phụ trách.

## 5. Câu hỏi (vòng 2)
1. File May: mẫu do app tạo (mỗi dòng một xưởng, 9 cột) hay đọc file xuất từ Shopfloor (chưa có mẫu).
2. Ngưỡng bắt buộc ghi chú: chỉ số nào cho mỗi ngành, ngưỡng thấp và/hoặc cao.
3. Ngày một ngành không sản xuất (đóng máy, nghỉ riêng): ngành bấm "Không sản xuất" thay cho gửi số?
4. Hạn 10:00: tính theo ngày làm việc kế tiếp (thứ Bảy -> 10:00 thứ Hai).
5. Đọc file cũ Dệt kim HCM: ghép dòng file vào 3 loại của mail.
6. Nhuộm HCM: số ngày làm việc có số lẻ (21,5) không.
7. Ai được xem màn hình Báo cáo ngày: chỉ báo cáo đã duyệt.

### Trả lời vòng 2 (2026-12-01)
1. May: làm (a) file mẫu do app tạo; Shopfloor để sau.
2. Ngưỡng bắt buộc ghi chú (người phụ trách sửa được): Dệt kim HCM % tổng < 70%; Dệt kim ĐN % < 90% hoặc máy chạy
   < 5; Dệt thoi % đạt < 80% (không xét loại A); Nhuộm HCM % nhuộm < 90%, % nhập kho < 90%, (định hình + căng sấy)
   < 200% (cần làm rõ), % nhuộm lại > 8,5%; May hiệu suất < 100%, MO HCM < $40, MO VL chuyền cũ < $32, chuyền mới
   < $20, giờ làm < 8,5 giờ; Sợi 1 máy đóng > 2, Sợi 4 máy đóng > 3, Sợi 4 % nhập kho < 90%; Nhuộm ĐN "dưới 30%"
   (cần làm rõ), % nhuộm lại > 10%.
3-7. Đồng ý tất cả đề xuất (Không sản xuất hôm nay; hạn 10:00 ngày làm việc kế tiếp, trễ vẫn nhận; ghép file Dệt kim;
   số ngày làm việc có số lẻ; người xem chỉ thấy báo cáo đã duyệt).

### Trả lời vòng 3 (2026-12-01)
- Ngưỡng MO May xét trên MO 8h; máy đóng Sợi chỉ đếm máy sợi con; Nhuộm ĐN "dưới 30% capacity" (% nhuộm).
- Chưa trả lời: ý nghĩa ngưỡng tenter Nhuộm HCM, ngưỡng % lỗi Nhuộm ĐN -> ghi Giả định trong mục 10 của tài liệu,
  đưa người dùng xác nhận khi chốt.

## 6. Bảng đối chiếu nguồn
| S-xx | Nội dung | Covered by |
|---|---|---|
| S-01 | Mail tiếng Anh 6 phần | BR-55..BR-58, UC-13, 5.7, Screen 3 |
| S-02 | 8 ngành (11 đơn vị) | mục 3, 4.1, UC-20 |
| S-03 | Hạn 10:00, theo dõi gửi số | BR-03, BR-19, UC-07, Screen 2 |
| S-04 | Không tự gửi mail, chép dán | UC-13, BR-54, mục 10 |
| S-05 | Duyệt / chốt / trả lại / mở lại / người duyệt thay | UC-09, UC-11, UC-12, BR-50..BR-52, vai trò APPROVER |
| S-06 | Ban giám đốc xem | UC-08, BR-53, Screen 4 |
| S-07 | Xuất Excel | UC-14, 5.6 |
| S-08 | Ghi chú tiếng Anh, câu mẫu | BR-12, 4.8, UC-17, BR-55 |
| S-09 | Mục tiêu theo ngày / tháng / cố định | 4.4, 4.5, UC-06, UC-15, BR-21, BR-61 |
| S-10 | Mục tiêu Dệt kim HCM 32.500 | 4.4 |
| S-11..S-17 | Số từng ngành | 4.2a, 4.2b, BR-20..BR-28, Screen 1, Screen 3 |
| S-18 | Chủ nhật / lễ / thứ Hai | BR-01..BR-03, BR-05, 4.9, UC-18 |
| S-19 | May điền + file mẫu | 5.1, UC-04, UC-05, BR-71, BR-72 |
| S-20 | Lịch sử từ 01/01/2026 kèm ghi chú | 5.2..5.5, UC-21..UC-23, BR-73..BR-75 |
| S-21 | Ngoài phạm vi | mục 10 |
| S-22 | Câu "normal" mặc định | BR-55 |
| Vòng 1-3 | Ngưỡng bắt ghi chú | 4.6, BR-30..BR-46, UC-16 |
| Vòng 1 | Ngày Chủ nhật Sợi gửi số: lưu, không báo cáo | BR-02 |
| Vòng 2 | Không sản xuất hôm nay | UC-03, BR-11 |

Rà soát: mọi BR được UC dùng; mọi UC có nút ở màn hình; mọi UC có ít nhất một AC (UC-04/UC-05: AC-14; UC-21..UC-23:
AC-34..AC-39; UC-24: AC-40).
