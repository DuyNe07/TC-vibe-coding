# Ghi chép tìm hiểu nghiệp vụ: Quản lý công việc phòng SO

| Ngày | 2026-12-24 |
|---|---|
| Người trao đổi | Phòng SO |
| Trạng thái | Đã xác nhận với người dùng |

## 1. Công việc hiện tại
- Phòng SO có 5 người, 1 team. Làm việc thứ 2 đến thứ 6, không làm thứ 7.
- Hiện chưa có file hay công cụ nào để theo dõi công việc.

## 2. Mong muốn (kết quả cuối cùng)
- Sếp / trưởng team nhìn thấy danh sách việc hằng ngày của từng người.
- Mỗi việc có: phân loại (phát sinh, định kỳ, dự án), ngày kế hoạch làm, deadline, trạng thái.
- Sếp / trưởng team lập và quản lý kế hoạch theo dự án, phân bổ việc cho từng người.
- Các màn hình đều cho điều chỉnh ngày kế hoạch dễ dàng (yêu cầu gốc: kéo thả).

## 3. Dữ liệu vào (file mẫu đã xem: tên file, sheet, các cột)
- Nhập tay trên màn hình. Không có file mẫu.

## 4. Dữ liệu ra (file/báo cáo, người nhận)
- Các màn hình ở mục 7; xuất Excel từ màn hình tổng quan.
- Email buổi sáng nhắc việc hôm nay và việc trễ.

## 5. Quy tắc và cách tính đã biết
Người dùng đã đồng ý:
- Quyền xem: thành viên xem việc của mình; trưởng team xem team mình; sếp xem tất cả.
- Thành viên tự đổi ngày kế hoạch; deadline của việc được giao chỉ sếp / trưởng team đổi.
- Dời ngày quá deadline: vẫn cho dời, báo đỏ.
- Trạng thái: Chưa làm, Đang làm, Chờ người khác, Hoàn thành, Hủy. "Trễ hạn" tự hiện khi quá deadline mà chưa xong.
- Thành viên tự bấm Hoàn thành, sếp không cần xác nhận.
- Có thêm: mức ưu tiên, số giờ dự kiến, ghi chú trong từng việc, lịch sử dời ngày (ai, mấy lần, lý do).
- Dời ngày bằng nút: tick một hoặc nhiều việc rồi dời 1 ngày, sang tuần sau, hoặc chọn ngày; có hoàn tác; hoặc sửa
  ngày trong bảng rồi Lưu. Đã xem hình minh họa lịch tuần (mỗi người một dòng, mỗi ngày một cột) và chọn cách này.
- Việc định kỳ hầu như theo tháng. Ví dụ: báo cáo doanh thu ngày 5 hằng tháng; báo cáo pre/post ngày 12 hằng tháng.

Người dùng đã xác nhận thêm (2026-12-24):
- Ngày định kỳ rơi vào thứ 7 / Chủ nhật: đưa lên thứ 6 liền trước.
- Ngày khai báo của việc định kỳ là deadline; ngày kế hoạch ban đầu bằng deadline, người làm tự dời sớm hơn.

## 6. Quy mô, tần suất, người dùng
- 5 người dùng, mở hằng ngày.

## 7. Chia thành chức năng (tên, mục tiêu 1 câu, thứ tự làm)
Một ứng dụng: **Công việc phòng SO** - lập kế hoạch, giao và theo dõi việc của từng người. Các màn hình:
1. Việc của tôi: việc hôm nay, tuần này, việc trễ; thêm việc, đổi trạng thái, dời ngày.
2. Lịch tuần của team: thứ 2 đến thứ 6.
3. Dự án: lập kế hoạch, chia việc, % hoàn thành.
4. Việc định kỳ: khai báo một lần, mỗi tháng có việc mới.
5. Tổng quan cho sếp: việc trễ, tỷ lệ đúng hạn, tỷ trọng theo loại, xuất Excel.

## 8. Khả năng đã kiểm tra (Excel / Word / PDF / web / lưu dữ liệu / biểu đồ) - làm được gì, không làm được gì
- Làm được: lưu dữ liệu và lịch sử, phân quyền theo vai trò, bảng sửa trực tiếp, biểu đồ, xuất Excel.
- Chỉ khi ứng dụng chạy trên máy chủ công ty: email tự gửi buổi sáng, tự tạo việc định kỳ đúng ngày.
- Chưa có sẵn: kéo thả (đã kiểm tra bộ công cụ hiện tại). Cần người phụ trách khung sườn bổ sung.

## 9. Chưa rõ - cần hỏi tiếp ở bước sau
- 5 người đã gồm sếp / trưởng team chưa; ai giữ vai trò nào.
- Danh sách đầy đủ việc định kỳ và người phụ trách từng việc.
- Giờ gửi email nhắc việc; trưởng team có nhận bản tổng hợp cả team không.
- Ngày lễ có cần tránh như cuối tuần không.
- Thành viên có tự tạo việc trong dự án không; ai đổi deadline của việc thành viên tự tạo.

## 10. Ngoài phạm vi (đã thống nhất là không làm)
- Kéo thả trong bản đầu (bổ sung sau).
