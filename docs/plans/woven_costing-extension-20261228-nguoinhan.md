# woven_costing – Mở rộng 2026-12-28: người nhận báo cáo doanh thu theo ngành

## Yêu cầu
Có một chỗ cài địa chỉ email nhận báo cáo doanh thu cho từng ngành, cài mặc định 1 lần. Khi ngành bấm lưu báo cáo thì xem
lại danh sách người nhận và bớt được (bản nháp có thể chỉ gửi cho chính mình). Hiện nay bản nháp gửi cho tất cả.

## Câu hỏi đã chốt
- 1a: "Chốt tháng" cũng hiện danh sách người nhận và gửi email bản chính thức.
- 2a: lúc lưu nháp tick sẵn cả danh sách mặc định, ngành tự bớt.
- 3a: ngành chỉ bớt, không thêm người ngoài danh sách (trừ chính mình).

## Thêm / sửa trong tài liệu
- Mới: 4.42, UC-112, UC-113, BR-226..BR-229, AC-305..AC-313.
- Sửa: BR-149, BR-155, BR-157, UC-65, UC-67, UC-92, UC-101, Màn hình 11, Màn hình 16.

## Ảnh hưởng tới cái đang có
- Ngành chưa cài danh sách: người nhận theo vai trò như trước, chỉ thêm bước xem lại trước khi gửi.
- Chốt tháng: trước không gửi email, nay gửi bản chính thức (chọn không gửi được).
- Lưu kế hoạch, các nhóm email khác, số liệu báo cáo: không đổi.

## Dữ liệu
- Thêm 1 bảng mới, trống lúc đầu (revision 0012). Không đổi dữ liệu cũ. Lịch sử email cũ giữ nguyên.

## Thứ tự làm
1. models: `RevenueRecipients`; migration 0012.
2. business: danh sách mặc định, dòng của cửa sổ, kiểm tra BR-226..BR-228, tiêu đề BR-229, gửi lại đúng người.
3. repositories, dto (lựa chọn người nhận đi kèm yêu cầu lưu / tính lại / chốt), services, controller.
4. Màn hình 11 (cửa sổ người nhận), Màn hình 16 (khung cài danh sách), chữ tiếng Anh.
5. Kiểm tra: test mới cho AC-305..AC-313, toàn bộ test cũ không sửa, thử trên màn hình với bản tắt gửi mail.

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| 4.42, UC-112, BR-226, BR-228 | `models/email.py`, migration 0012, `business/revenue_recipient_business.py`, 3 services | test_ac305_*, test_ac306_*, test_ac311_* |
| UC-113, BR-227 | `get_report_recipients_service.py`, `RevenueRecipientBusiness.lines / chosen` | test_ac307_*, test_ac308_*, test_ac309_* |
| BR-229, BR-155 | `RevenueRecipientBusiness.draft / official`, 3 services lưu / tính lại / chốt | test_ac310_* |
| BR-157 | `EmailBusiness.resend` | test_ac312_* |
| Màn hình 11, 16 | `components/report_recipients.py` và 2 trang | bấm thử với dữ liệu giả, tiếng Việt + tiếng Anh |
| hồi quy: các test cũ | - | test_ac313_* và toàn bộ test cũ, không sửa test nào |

## Ghi chú khi làm
- Revision 0012 tạo thêm bảng `customer_factor` nếu chưa có: revision 0011 ghi lệch tên bảng (phần hệ số khách hàng vẫn chạy vì
  bảng tự được tạo ở lần dùng đầu). Không đổi dữ liệu.
