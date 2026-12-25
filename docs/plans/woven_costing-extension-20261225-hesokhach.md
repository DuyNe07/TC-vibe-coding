# woven_costing – Mở rộng 2026-12-25: hệ số theo khách hàng

## Yêu cầu
Sales cần thêm chi phí cho hàng nhận gia công dệt của khách Caimei theo bảng hệ số (Mắc, Mắc Hồ, Dệt, Kiểm hàng).

## Câu hỏi đã chốt
- Theo khách hàng (không nhập từng mã). Chỉ hình thức bán Gia công dệt.
- Hóa chất hồ × 1,5 chỉ khi hồ Cotton/OE, PE, VISCO và tổng canh < 5.000, riêng Caimei.
- Ưu tiên hệ số khách, khoản nào khách không có mới dùng hệ số theo mã hàng.

## Thêm / sửa trong tài liệu
- Mới: 4.7a, UC-111, BR-224, BR-225, AC-298..AC-304. Sửa: BR-24, Màn hình 2, Màn hình 5.

## Ảnh hưởng tới cái đang có
- Khách không có bảng hệ số: không đổi số. Phiếu đã duyệt: giữ nguyên.

## Dữ liệu
- Thêm 1 bảng dữ liệu mới, trống lúc đầu; không đổi dữ liệu cũ. SO tự nhập bảng Caimei (tên khách phải có ở Màn hình 7).

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| 4.7a, UC-111, BR-225 | `models/master.py`, migration 0011, `business/customer_factor_business.py`, 2 services, controller | `tests/test_customer_factors_20261225.py` test_ac298_* |
| BR-224, BR-24 | `business/customer_factor_business.py`, `weaving_business.py::_factor` | `tests/test_customer_factors_20261225.py` test_ac299_*..test_ac303_* |
| Màn hình 2, 5 | `components/customer_factors.py`, `norm_parameter_page.py`, `costsheet_weaving.py` | xem trên màn hình thử, tiếng Việt + tiếng Anh |
| hồi quy: các test cũ | - | test_ac304_* và toàn bộ test cũ, không sửa test nào |
