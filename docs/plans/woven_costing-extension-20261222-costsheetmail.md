# woven_costing – Mở rộng 2026-12-22: email costsheet chờ duyệt theo mẫu (chi phí, chi tiết sợi, giá bán, ký tên)

## Yêu cầu
- Người dùng: "dùng mẫu đó đi" – mẫu `bao-cao/Mẫu email costsheet chờ duyệt - 14-12-2026.pdf`.
- Email E-01 (costsheet chờ duyệt) thêm: Số lượng, Doanh thu cả đơn, GP cả đơn; bảng Chi phí từng ngành; bảng Chi tiết
  sợi; bảng Giá bán và lợi nhuận (đ/m, USD/m); ký tên. Cả phần tiếng Anh và tiếng Việt.

## Câu hỏi đã trả lời ("Ok theo đề xuất")
| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Email nào dùng mẫu | 1a: chỉ E-01 chờ duyệt; E-02 đã duyệt / trả lại giữ như cũ |
| 2 | Phiếu không có sợi / dệt | 2a: bỏ dòng và bảng không có theo hình thức bán |
| 3 | Thanh lý B/C, Chi phí phát sinh bằng 0 | 3a: vẫn hiện 0 |
| 4 | Ký tên | 4a: người bấm Gửi duyệt + email đã lưu trong app, như BR-193 |

## Thêm / sửa trong tài liệu
- Mới: BR-205 (nội dung E-01), BR-206 (ký tên E-01), AC-265..AC-268.
- Sửa: BR-151, BR-193 (ghi chú sửa 2026-12-22); UC-20 thêm BR-205, BR-206.
- Không đổi: màn hình, file nhập / xuất, người nhận E-01 (BR-148), dữ liệu đã lưu (không cần bản nâng cấp dữ liệu).
- Giả định: Vải Nhuộm thêm dòng "Mộc mua" (mẫu PDF không có phiếu Vải Nhuộm).

## Ảnh hưởng tới phần đã có
- E-02..E-14 không đổi (AC-268). Email cũ trong Lịch sử email giữ nguyên nội dung.
- Bài kiểm tra email cũ phải vẫn đạt, không sửa.

## Cách làm (dự kiến)
- `business/email_business.py`: `costsheet_waiting(sheet, signer_name="", signer_email="")` thêm facts mới + 3 bảng
  (`extra_tables`), dòng theo hình thức bán; chữ tiếng Anh trong `business/translation_texts.py`.
- `services/submit_costsheet_service.py`: chỉ ghi chú BR-205 (phần ký tên chưa làm).
- Kiểm tra: tệp mới `test_costsheet_mail_20261222.py` (AC-265..AC-268).

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| BR-205 | `business/email_business.py` `costsheet_waiting`, `_waiting_facts`, `costsheet_cost_rows`, `costsheet_yarn_rows`, `costsheet_price_rows`, `bilingual` | `test_costsheet_mail_20261222.py` ac265, ac266 |
| BR-206 | chưa làm: AC-244 (`test_email_table_20261214.py`) yêu cầu E-01 không ký tên; chờ người phụ trách khung sườn | - |
| AC-268 hồi quy | E-02 dùng `_sheet_facts` như cũ | ac268 |
| regression: existing tests | không sửa bài nào | `scripts/check.py` 1009 passed, ALL CHECKS PASSED |
