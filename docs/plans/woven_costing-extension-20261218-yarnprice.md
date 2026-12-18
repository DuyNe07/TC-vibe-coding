# woven_costing – Mở rộng 2026-12-18: giá sợi theo hình thức bán

## Yêu cầu
- Người dùng tải file costsheet Vải Nhuộm `EF32690124TLNRX400-BLUEJAY-8956.2.3.4.xlsm` (mẫu TCDN, 300 m, giá mộc
  25.235 đ/m). App báo 2 lỗi "Ô E21 / Ô E30: sợi "NYLON FDY 20D/1 RECYCLE FD" chưa có giá." nên không tạo được phiếu.
- Vải Nhuộm là hàng Sales mua mộc về nhuộm rồi bán, nên không có giá sợi.
- Người dùng muốn kiểm cả các hình thức bán khác.

## Kiểm tra trước khi sửa
| Hình thức bán | Tính giá có dùng giá sợi | Tải file (BR-129) | Gửi duyệt (BR-42) |
|---|---|---|---|
| Mộc | Có | bắt giá | bắt giá |
| Vải Thành Phẩm | Có | bắt giá | bắt giá |
| Vải Nhuộm | Không (giá mộc mua ngoài + nhuộm) | bắt giá (sai) | bắt giá (sai; màn hình lại ẩn thẻ Sợi) |
| Gia công dệt | Không (khách giao sợi) | bắt giá (sai, trái BR-42 / BR-89) | không bắt |
| Gia công nhuộm | Không (khách giao mộc) | bắt giá (sai, trái BR-42 / BR-90) | không bắt |

## Câu hỏi đã trả lời
| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Vải Nhuộm / Gia công nhuộm khi tải file | 1a: bỏ qua bảng sợi của file (không kiểm tên, không bắt giá) |
| 2 | Gia công dệt khi tải file | 2a: vẫn kiểm tên sợi khớp mã vải, không bắt giá |
| 3 | Vải Nhuộm khi gửi duyệt | 3a: không bắt giá sợi, vẫn bắt giá mộc mua ngoài |
| 4 | Phiếu Vải Nhuộm đã lưu | 4a: giữ nguyên. Người dùng hỏi lại vì sao Vải Nhuộm có giá sợi: chỉ có khi Sales chọn Vải Thành Phẩm, nhập giá sợi rồi đổi sang Vải Nhuộm, hoặc khi phải điền giá giả để tải file. Máy này không có phiếu Vải Nhuộm nào |

## Thêm / sửa trong tài liệu
- Mới: BR-194; AC-246..AC-250.
- Sửa: BR-42, BR-129 (ghi "sửa 2026-12-18"); UC-20, UC-69 thêm BR-194.
- Không đổi: màn hình, file mẫu, dữ liệu đã lưu (không cần bản nâng cấp dữ liệu).

## Ảnh hưởng
- Mộc, Vải Thành Phẩm: giữ như cũ (AC-250).
- Tải một file (UC-69 / UC-70) và tải nhiều file (UC-103 / UC-104) dùng chung một bước kiểm, nên cùng đổi.
- Các bài kiểm tra cũ phải vẫn đạt, không được sửa.

## Cách làm (dự kiến)
- `business/costsheet_import_business.py`, `read()` / `_check_yarns()`:
  - theo hình thức bán của file:
    - Vải Nhuộm / Gia công nhuộm: bỏ qua bước kiểm bảng sợi;
    - Gia công dệt: kiểm tên, không bắt giá;
    - còn lại: như cũ.
- `business/submission_business.py` (BR-42): Vải Nhuộm không vào danh sách thiếu giá sợi.
- Kiểm tra: tệp mới `backend/features/woven_costing/tests/test_yarn_price_20261218.py` cho AC-246..AC-250.
  - AC-246 dùng bản sao của file người dùng nếu đọc được trong bài kiểm tra; nếu không, dựng file Vải Nhuộm tương tự.

## Truy vết
| Mục | Nơi làm | Kiểm tra |
|---|---|---|
| BR-194 (c) tải file Vải Nhuộm / Gia công nhuộm | `business/costsheet_import_business.py` | AC-246, AC-247 |
| BR-194 (b) tải file Gia công dệt | `business/costsheet_import_business.py` | AC-248 |
| BR-194 / BR-42 gửi duyệt Vải Nhuộm | `business/submission_business.py` | AC-249 |
| Giữ như cũ Mộc / Vải Thành Phẩm | không đổi | AC-250 |
| regression: existing tests | toàn bộ | `scripts/check.py` |

## Đã làm (2026-12-18)
- Làm đúng như dự kiến; thêm: Vải Nhuộm cũng không kiểm hạn giá sợi (BR-44), đã ghi vào BR-194.
- File của người dùng (BLUEJAY): kiểm tra không còn lỗi, tạo được phiếu nháp, gửi duyệt không còn thiếu mục nào.
- `scripts/check.py`: 989 passed, ALL CHECKS PASSED; `migrate.py status`: up to date; `doctor.py`: APP IS HEALTHY.
- Người dùng "Sửa luôn": Vải Nhuộm gửi duyệt không đòi dòng Se / nguyên liệu hồ / Mắc phân băng nữa (BR-194 d, AC-251).
