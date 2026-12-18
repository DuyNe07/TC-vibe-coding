# woven_costing – Mở rộng 2026-12-14 (b): email phiếu gia công chờ duyệt có bảng giá từng mã hàng và ký tên

## Yêu cầu
- Email E-03 (phiếu gia công chờ duyệt) thêm bảng "Bảng giá chi tiết từng mã hàng" ở cả phần tiếng Anh và tiếng Việt.
- Email E-03 thêm phần ký tên ở cuối.
- Mẫu người dùng đã duyệt: `bao-cao/Mẫu email phiếu gia công chờ duyệt - 14-12-2026.pdf`. Người dùng trả lời "như hiện
  tại được rồi", tức là giữ cột Giá vốn và chỉ đổi E-03.

## Câu hỏi đã trả lời
| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Ký tên lấy ai | 1a: người bấm gửi duyệt, kèm email của họ đã lưu trong app (4.36); chưa có email thì chỉ ghi tên |
| 2 | Email nào được ký tên | 2a: chỉ E-03 |
| 3 | Phiếu nhiều dòng | 3a: tối đa 200 dòng như BR-151, rồi ghi "còn <n> dòng, xem trong app" |

## Thêm / sửa trong tài liệu
- Mới:
  - BR-192: bảng giá từng mã hàng, gồm 9 cột, dòng Tổng, tên tiếng Anh, giới hạn 200 dòng.
  - BR-193: phần ký tên.
  - AC-242..AC-245.
- Sửa:
  - BR-151: ghi chú "sửa 2026-12-14".
  - UC-92: thêm BR-192 và BR-193 vào danh sách quy định áp dụng.
- Không đổi:
  - màn hình;
  - file nhập / xuất;
  - dữ liệu đã lưu, nên không cần bản nâng cấp dữ liệu.
- Lịch sử email (4.38) vẫn lưu nguyên nội dung email như trước. Email gửi lại (BR-157) giữ bảng và phần ký tên của lần
  gửi đầu.

## Ảnh hưởng tới phần đã có
- E-01, E-02, E-04..E-14: không đổi (AC-244).
- Các bài kiểm tra email cũ (`test_email_20261203.py`, `test_language_20261209.py`, `test_team_det_20261214.py`) phải
  vẫn đạt, không được sửa.

## Cách làm (dự kiến)
- `business/email_business.py`:
  - `job_waiting(job, signer_name, signer_email)` dựng bảng (`table_title` + `table`) từ `job.lines` và
    `job.result.lines`, và thêm dòng Tổng;
  - phần ký tên lưu trong `MailNotice` bằng một trường mới có mặc định rỗng, để các email khác giữ nguyên.
- `models/email.py`:
  - `MailNotice.signature: tuple[str, ...] = ()`;
  - `fill()` / `mail_content()` thêm các dòng ký tên một lần ở cuối, sau phần tiếng Việt.
- Giới hạn 200 dòng: dùng `capped()`; dòng Tổng thêm sau dòng "còn <n> dòng".
- Bản dịch tiếng Anh:
  - `business/translation_texts.py` thêm "Bảng giá chi tiết từng mã hàng", "STT", "Giá gia công (đ/m)", "Giá vốn (đ/m)",
    "Thành tiền (đ)", "Tổng" nếu còn thiếu;
  - số viết theo từng phần như `bilingual` đang làm.
- `services/submit_dyeing_job_service.py`:
  - lấy tên người gửi (`access.display_name(user)`);
  - lấy email người gửi từ danh bạ email của app (4.36, qua `address_book`);
  - truyền cả hai vào `job_waiting`.
- Kiểm tra: tệp mới `backend/features/woven_costing/tests/test_email_table_20261214.py` cho AC-242..AC-245.
- Đã làm (2026-12-14): `EmailBusiness.job_price_rows` + `job_waiting(job, signer_name, signer_email)`;
  `MailNotice.signature`; `email_data.saved_address` (đọc email đã lưu 4.36, lỗi thì bỏ trống, không chặn gửi duyệt);
  3 chữ dịch mới ("Bảng giá chi tiết từng mã hàng", "Giá gia công (đ/m)", "STT").

## Truy vết
| Mục | Nơi làm | Kiểm tra |
|---|---|---|
| BR-192 bảng + Tổng + tiếng Anh | `business/email_business.py`, `models/email.py`, `business/translation_texts.py` | AC-242 |
| BR-193 ký tên | `models/email.py`, `business/email_business.py`, `services/submit_dyeing_job_service.py` | AC-243 |
| Giữ như cũ E-01 / E-04 | không đổi | AC-244 |
| BR-151 giới hạn 200 dòng | `business/email_business.py` (`capped`) | AC-245 |
| regression: existing tests | toàn bộ | `scripts/check.py` |
