# woven_costing - mở rộng 2026-11-30: quy tắc bấm đốt (BR-20)

## Thêm / thay đổi
- BR-20 sửa câu chữ: thời gian bấm đốt = 1 ÷ (tốc độ × số cọc × E ÷ 9.000.000) phút/kg, **không chia hiệu suất**; tốc độ
  và số cọc lấy từ dòng "BẤM ĐỐT - CARBON" của bộ định mức theo ngày tính giá. Trước đây tài liệu ghi "÷ hiệu suất".
- Cách tính trong app **không đổi** (app vốn đã không chia hiệu suất và đã đọc tốc độ / số cọc từ bộ định mức).
- Giả định triển khai cũ (tốc độ 400; 4 file Excel không tính bấm đốt) được thay bằng giả định mới ở mục 10.
- AC mới: AC-101 (định mức Se "75D + CB" theo tốc độ 350 / 300, đúng file EF2551), AC-102 (hồi quy: phiếu ngày cũ dùng bộ
  định mức cũ; 4 costsheet AC-09 không đổi).

## Ảnh hưởng tới cái đang có
- Không đổi UC, màn hình, file, dữ liệu đã lưu. Không cần migration.
- Bài kiểm tra cũ giữ nguyên; thêm bài kiểm tra cho AC-101, AC-102 (khoá lại cách tính đã xác nhận với file Excel).

## Dữ liệu đã lưu
- Không đổi. Phiếu cũ giữ số đã tính; khi Sales mở sửa và lưu thì tính theo bộ định mức của ngày tính giá (BR-62).
- Bộ định mức trên dữ liệu dev (do Phòng SO / người dùng lưu, không phải phần mở rộng này): DM-20260101-01 (400),
  DM-20261130-01 (350, từ 30/11/2026), DM-20261201-01 (300, từ 01/12/2026).

## Câu hỏi đã trả lời ("ok" = toàn bộ đề xuất)
1. Không chia hiệu suất (1a).
2. Tốc độ, số cọc lấy từ dòng BẤM ĐỐT - CARBON của bộ định mức (2a).
3. Phiếu đã lưu giữ nguyên số (đồng ý).
4. Sửa ghi chú giả định cũ (đồng ý).

## Kiểm tra số (file EF2551 TEST ROLL, Mộc, 300 m)
- Tốc độ 350: định mức Se "75D + CB" 21.765,7 đ/kg = file; chi phí Dệt 5.686.990 = file; giá vốn 55.525,2 (file 55.525,1).
- Tốc độ 300: 22.847 đ/kg; giá vốn 55.543,2 đ/m.

## Truy vết (điền khi làm)
| Mục | Code | Test | Trạng thái |
|---|---|---|---|
| BR-20 (câu chữ) | `business/twist_business.py::TwistBusiness.singeing` (không đổi) | `tests/test_singeing_20261130.py` | ✅ |
| AC-101 | như trên | `test_ac101_singeing_follows_the_norm_set_speed` | ✅ |
| AC-102 | `business/costsheet_business.py::norm_set_on` (không đổi) | `test_ac102_older_costing_date_keeps_the_old_norm_set` | ✅ |
| Hồi quy: các bài kiểm tra cũ | - | `scripts/check.py` | ✅ |

Kết quả: ALL CHECKS PASSED (514), Database is up to date, APP IS HEALTHY. Không đổi code tính, màn hình, dữ liệu.
