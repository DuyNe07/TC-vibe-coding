# Mở rộng 2026-12-03 – Email

## Thêm / thay đổi
- Email gửi khi có việc (UC-92, BR-148..BR-152): 11 loại E-01..E-11 – costsheet / phiếu gia công chờ duyệt, đã duyệt / trả
  lại; ngành từ chối, yêu cầu Sales; yêu cầu báo giá mới / có kết quả; báo giá chờ duyệt / đã duyệt / trả lại; bảng đơn giá
  hóa chất mới.
- Email báo cáo doanh thu ngành khi "Lưu báo cáo" (E-12, BR-155), kèm F-14; lưu lại = "cập nhật lần n".
- Email "Việc chờ tôi" 7:30 thứ Hai..thứ Sáu, trừ ngày lễ (E-13, UC-93, BR-154) – chỉ trên máy chủ, quản trị viên bật.
- Nút "Gửi email" bằng tay cho F-18 (Màn hình 13) và F-09 (Màn hình 8) (E-14, UC-94, BR-156).
- Danh sách email người nhận (4.36, UC-90, Màn hình 16), loại email nhận của từng người (4.37, UC-91, khung ở Màn hình 3),
  lịch sử email + gửi lại (4.38, UC-95, UC-96, Màn hình 17).
- Gửi từ hộp thư chung của ứng dụng; chưa có thì hộp thư riêng của người bấm (BR-150).

## Ảnh hưởng tới phần đang có
- Không đổi cách tính, trạng thái hay thông báo của việc cũ; chỉ thêm dòng "Đã gửi email cho <n> người." hoặc thông báo vàng
  khi email không gửi được (việc chính vẫn lưu).
- BR-115 sửa: yêu cầu Sales nay có email E-06 (vẫn báo trong app + F-12 như trước).
- Cần phần gửi email / tự chạy theo lịch mới của khung sườn (đã có trên bản chung của nhóm): lúc làm phải đưa bản chung mới
  nhất vào nhánh của chức năng trước.
- AC mới AC-162..AC-173; AC-173 = hồi quy (mọi AC cũ vẫn đạt).

## Dữ liệu đã lưu
- 3 bảng mới (email người nhận, loại email đã tắt, lịch sử email); bảng cũ không đổi, không cần chuyển đổi.
- Ban đầu chưa ai có email -> chưa ai nhận cho tới khi SO / từng người điền. Xoá email = cờ xoá.

## Câu hỏi đã trả lời
- Vòng 1: dùng toàn bộ đề xuất (5 loại email khi có việc, email buổi sáng + báo cáo doanh thu, trang email người nhận, hộp thư
  chung, nội dung ngắn có đường dẫn, nút gửi bằng tay, mỗi người tự tắt).
- Vòng 2: báo cáo doanh thu không gửi theo lịch – gửi khi ngành tải file sản lượng, kiểm tra rồi lưu báo cáo; email buổi sáng
  thứ Hai..thứ Sáu; còn lại theo đề xuất (người duyệt theo quy định hiện nay, gửi bằng tay chọn người + gõ thêm địa chỉ,
  email lỗi không chặn việc chính, lịch sử email + gửi lại, người chưa có email bỏ qua và được liệt kê).
- Người dùng sẽ xin IT hộp thư riêng cho ứng dụng.

## Kết quả triển khai (2026-12-04)
### Truy vết AC -> test
| AC | Test (`backend/features/woven_costing/tests/test_email_20261203.py`) |
|---|---|
| AC-162..AC-172 | mỗi AC một test, dùng hộp thư giả (không gửi thật) |
| AC-173 (hồi quy) | toàn bộ test cũ của chức năng và của khung chạy lại |

### Hồi quy
- Kiểm tra toàn bộ: ALL CHECKS PASSED (899 test đạt); kiểm tra sức khoẻ ứng dụng: xem báo cáo cuối.
- Kiểm bằng trình duyệt: Màn hình 3 có khung "Email của tôi"; Màn hình 16, 17 mở được, đúng ô số / bộ lọc; cửa sổ "Gửi
  email" ở Màn hình 8 mở được, bấm gửi khi chưa chọn người nhận báo "Vui lòng chọn ít nhất 1 người nhận.".

### Sửa trong lúc làm
- AC-172: kiểm quyền màn hình (UC-91) trước, rồi mới kiểm "chỉ sửa email của mình" (BR-158) để đúng thông báo.
- Bảng dùng chung không tô màu cả dòng: dòng chưa gửi được dùng dấu 🔴 + dải đỏ phía trên bảng.
- Thứ tự nhập trong `manifest.py` sắp lại cho đúng kiểm tra kiểu viết.
