# woven_costing – Mở rộng 2026-12-22 (b): email – phần tiếng Anh ghi USD, số canh phải, đơn giá USD ở E-02

## Yêu cầu
- "phần hiển thị số đang canh trái, chưa có hợp lý, bạn canh bên cho phù hợp với từng cột thông tin hiển thị đi"
- "chỗ giá theo phiên bản tiếng Anh, tôi nghĩ nên để USD (kèm tỷ giá) thay vì VND, trong khi bản tiếng Việt thì giữ nguyên"
- Lỗi đã nêu: email E-02 (đã duyệt / bị trả lại) ghi đơn giá nhập USD bị làm tròn ("2 USD" thay vì "2,26 USD").

## Câu hỏi đã trả lời ("1a, 2a, 3b, 4a")
| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Canh số sang phải ở email nào | 1a: tất cả email của app |
| 2 | Phần tiếng Anh đổi USD ở đâu | 2a: toàn bộ email costsheet chờ duyệt (bảng thông tin + dòng tỷ giá, chi phí, sợi, giá bán) |
| 3 | Số lẻ USD | 3b: tất cả 2 số lẻ |
| 4 | Sửa "2 USD" ở E-02 | 4a: sửa, ghi "2,26 USD" |

## Thêm / sửa trong tài liệu
- Mới: BR-207 (tiếng Anh E-01 ghi USD), BR-208 (số canh phải trong mọi email), AC-269..AC-271.
- Sửa: BR-151 (đơn giá USD 2 số lẻ ở mọi email), BR-205 (ghi chú phần tiếng Anh theo BR-207), UC-20 thêm BR-207, BR-208.
- Không đổi: màn hình, file nhập / xuất, người nhận, dữ liệu đã lưu (không cần bản nâng cấp dữ liệu), phần tiếng Việt
  của E-01.

## Ảnh hưởng tới phần đã có
- AC-265, AC-266, AC-268 vẫn đúng (phần tiếng Việt không đổi; tiêu đề bảng tiếng Anh không đổi).
- Email cũ đã lưu khi "Gửi lại" giữ nội dung lần đầu (BR-157), chỉ cách canh số mới.
- Bài kiểm tra cũ giữ nguyên, không sửa; thêm tệp kiểm tra mới.

## Cách làm (dự kiến)
- `business/email_business.py`: `costsheet_waiting` dựng phần tiếng Anh riêng cho các ô tiền (USD = đồng / tỷ giá,
  2 số lẻ), thêm dòng Exchange rate; `_sheet_facts` ghi đơn giá USD 2 số lẻ (E-02).
- BR-208 (canh phải): không làm được trong app – bảng email do khung sườn chung vẽ; ghi ở mục 10 của tài liệu.
- `business/translation_texts.py`: chữ tiếng Anh mới (Order revenue (USD), Whole order (USD), Price (USD/kg), ...).
- Kiểm tra: tệp mới `tests/test_email_usd_20261222.py` (AC-269..AC-271).

## Truy vết
| Mục | Code | Kiểm tra |
|---|---|---|
| BR-207, AC-269 | `business/email_business.py` (`in_usd`, `_waiting_facts`, `_waiting_tables`, các hàm bảng với `usd`, `bilingual(english_source)`), `business/translation_texts.py` | `test_email_usd_20261222.py::test_ac269_*` |
| BR-208, AC-270 | chưa làm: cách vẽ bảng email thuộc khung sườn chung, chờ người phụ trách khung sườn | - |
| BR-151, AC-271 | `business/email_business.py` (`_sheet_facts`) | `test_email_usd_20261222.py::test_ac271_*` |
