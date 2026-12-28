# so_tasks - Mở rộng 2026-12-27 (lần 8): email tổng kết tuần, quy trình doanh thu với email soạn sẵn

## Yêu cầu
- "viết mô tả nhóm C và D luôn đi"; "6 việc chung bước 1, chỉ cùng 1 email"; "email là bước đầu tiên trong quy trình xác nhận doanh thu các ngành, khi gửi email đi thì bước 1 hoàn thành".
- Không làm: đọc email trả lời, trả lời tiếp chuỗi email cũ, High importance, chữ đậm / màu / gạch đầu dòng, biểu đồ, tải file, bảng tải 2-4 tuần.

## Thêm / đổi
| Mục | Nội dung |
|---|---|
| 4.11 EmailTemplate, 4.12 PeriodEmail | 2 bảng mới: `xuan2894__so_tasks__email_template`, `xuan2894__so_tasks__period_email` |
| 4.1 `receives_weekly`; bước khai báo: tháng trước, mẫu email | Mặc định: no; tháng này; không có email |
| BR-57..BR-62 | Mới |
| UC-03, 04, 05, 08, 09, 13, 14, 15, 18, 20 sửa | Không có nghiệp vụ mới: gửi email là hoàn thành một bước (UC-03); lưu mẫu là một phần của khai báo (UC-14); tổng kết tuần là một phần của email buổi sáng (UC-18) |
| Screen 4, 6, cửa sổ chi tiết | Mẫu email, cột mới, phần Email |
| AC-125..AC-137 | Mới; AC-137 giữ cách cũ |

## Giới hạn
- Kiểm tra hiện có chốt đúng 23 nghiệp vụ và mỗi nghiệp vụ chỉ có một lịch chạy, nên không thêm được lịch 16:00 thứ 6 mà không sửa kiểm tra cũ. Vì vậy tổng kết tuần đi cùng email buổi sáng đầu tuần.

## Dữ liệu đã lưu
- Không chuyển đổi, không xóa. IT tạo trước 4 bảng: `task_step`, `overtime`, `email_template`, `period_email` (tiền tố `xuan2894__so_tasks__`).
- Email và địa chỉ người nhận lưu trong bảng của ứng dụng; mật khẩu hộp thư không lưu ở đây.

## Kiểm tra
- Không gửi email thật khi kiểm tra: dùng hộp thư giả.

## Truy vết
| Mục | Kiểm tra |
|---|---|
| BR-57, AC-125, AC-126 | `test_emails_20261227.py` |
| BR-58, AC-127 | `test_emails_20261227.py`, bấm thử |
| BR-59..BR-62, AC-128..AC-136 | `test_emails_20261227.py`, bấm thử |
| AC-137, các kiểm tra cũ vẫn đạt, không sửa | toàn bộ kiểm tra cũ |

## Ghi chú khi làm
- Bảng các bước dùng hai cột rõ nghĩa ("Ngày làm việc thứ", "Ngày tháng trước") thay cho cột "Tháng" trong mô tả đầu.
- Luôn hỏi lại một lần trước khi gửi email.
- Bước gửi email mang mã chung (`email_id`), nên dời ngày không làm mất phần đã điền.
- Cuối mỗi email có dòng "Email tự động từ app" do phần khung thêm, không bỏ được.
