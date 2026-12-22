# woven_costing – Mở rộng 2026-12-21: báo cáo doanh thu ngành – đợt 1 Nhuộm TCDN

## Yêu cầu
Người dùng: "Phần báo cáo doanh thu từng ngành ... hiện tại đang chưa ổn", làm lần lượt từng ngành theo file mẫu trong
`Format/` (`BCDT NN TCDN - Tháng 10_2026.xlsx`, `BCDT Ngành Nhuộm HCM ( THANG 10 2026).xlsx`,
`BCDT Ngành Dệt HCM -T.10.2026.xlsx`). Đợt này: Nhuộm TCDN.

Bối cảnh người dùng cho: báo cáo doanh thu ngành = định mức chi phí của ngành theo từng OC mà Sales tính trên phiếu
(costsheet FS, GC Dệt, GC nhuộm) đã được duyệt; ngành chỉ nhập OC, sản lượng nhập kho và điều kiện để app tự kiểm.
Cột Nhuộm (X) dùng để kiểm tổng quát quy trình có đi qua nhuộm không.

## So file mẫu Nhuộm TCDN T10/2026 với app
- 429 OC: FS1 309.859 m, FS2-FOB 501.428 m, FS2-GC 112.117 m (DT 1,00 tỷ, chênh lệch 452 triệu), HT 73.420 m (OC SHT10-…).
- App (đơn giá từ file) coi mọi dòng là hàng công ty -> DT nhận gia công = 0, chênh lệch = 0.
- Mẫu có cột Nhuộm? (X khi quy trình có High Pressure Dyeing / Kuster / Rapid – khớp 429/429 dòng), GC? (full / công
  đoạn), GC ngoài tách 2 dòng; tỷ giá cố định 24.200; Tổng USD có cộng chênh lệch còn Tổng VND thì không; tiêu đề 2 dòng,
  tiêu đề cột 2 tầng, công thức.

## Câu hỏi đã chốt
Vòng 1: 1a, 2c + cột trạng thái và ngành duyệt ngay trên màn hình báo cáo, 3b, 4a, 5a, 6a, 7 tỷ giá báo cáo chốt theo
năm (định mức lấy VND, USD theo tỷ giá riêng báo cáo ngành 24.200), 8a.
Vòng 2: 1a, 2a, 3a, 4a, 5a, 6a.
1. OC không có phiếu -> không có đơn giá (gửi Sales); đơn giá trong file chỉ dùng cho hàng HT (3b, vòng 2 5a: theo cột
   Loại hàng = "HT").
2. Phiếu được lấy giữ như hiện nay (Đã chốt đơn, Đã duyệt, Chờ duyệt) + cột Trạng thái phiếu, Ngành kiểm; ngành duyệt /
   từ chối trên báo cáo (như Màn hình 9, cùng một kết quả); số tiền không đổi khi duyệt.
3. Chỗ lệch: so Quy trình / Nguyên liệu / Cấp màu của file với phiếu như BR-112, lọc "Chỉ dòng lệch".
4. Nhuộm? tự ghi; GC? full = thuê ngoài cả quy trình, công đoạn = một phần.
5. Tỷ giá báo cáo ngành theo năm, SO nhập ở Màn hình 6, 2026 = 24.200.
6. Tổng doanh thu = DT công ty + DT nhận gia công + Chênh lệch (VND và USD).
7. File Excel đúng bố cục mẫu.
8. Báo cáo đã chốt giữ nguyên; báo cáo Nháp tính theo cách mới khi "Tính lại".

Vòng 3 (gửi Sales, kế hoạch, so sánh): người dùng muốn ngành gửi đồng loạt cho Sales các OC chưa có costsheet ngay từ
file kế hoạch sản xuất, và lưu các bản báo cáo theo thời điểm để so thực tế với dự kiến. "ok" cho 7 câu: (1a) mỗi tháng
1 Thực tế + nhiều bản Kế hoạch, mỗi lần lưu kế hoạch là bản mới; (2a) so 2 bản bất kỳ, mặc định Kế hoạch lần 1 với Thực
tế; (3a) so tổng + chi tiết theo OC + ô lọc; (4a) bản kế hoạch giữ đơn giá lúc lưu; (5a) xuất Excel so sánh; (6a) lưu kế
hoạch không gửi email báo cáo; (7a) cùng mẫu file sản lượng. Câu trước: gợi ý phiếu chưa ghi OC (2a), dải nhắc tính lại
(3a). Thêm: "làm 1 bảng phía dưới tổng hợp các OC rồi ngành có chỗ chọn tên Sales xong bấm nút gửi yêu cầu để hệ thống
gửi email cho sales" -> BR-202.

## Thêm / sửa trong tài liệu (bổ sung vòng 3)
- Mới: UC-107 (lưu kế hoạch), UC-108 (so sánh), BR-202 (bảng gửi Sales dưới bảng chi tiết, loại "Nhập OC cho phiếu"),
  BR-203 (báo cáo kế hoạch), BR-204 (so sánh), F-22 (Excel so sánh), AC-260..AC-264; 4.30 thêm report_type, plan_no,
  saved_by / saved_at; 4.28 oc_no ghi cả với "Nhập OC cho phiếu".
- Dữ liệu: báo cáo lưu dạng một hồ sơ mỗi dòng nên các trường mới có giá trị mặc định (báo cáo cũ = Thực tế), không cần
  đổi dữ liệu cũ; chỉ bảng 4.41 cần thêm bảng mới.

## Thêm / sửa trong tài liệu
- Mới: 4.41 (tỷ giá báo cáo theo năm), UC-105 (duyệt trên báo cáo), UC-106 (nhập tỷ giá năm), BR-195..BR-201,
  AC-252..AC-259.
- Sửa: 4.30 (exchange_rate), 4.30a (cột mới), F-13, F-14, BR-120, BR-122, BR-123, UC-65, UC-66, UC-68, Màn hình 6, 11,
  Giao diện đã chốt.

## Ảnh hưởng tới cái đang có
- Báo cáo Đã chốt: giữ nguyên số, tỷ giá (BR-124); cột mới để trống.
- Báo cáo Nháp: số cũ giữ tới khi bấm "Tính lại báo cáo" / tải lại file; khi đó OC không phải HT bỏ đơn giá file, USD theo
  24.200, Tổng cộng thêm chênh lệch.
- Duyệt giá ngành (Màn hình 9 / 10), phiếu, tính giá costsheet, tỷ giá tháng: không đổi.
- Nhuộm HCM, Dệt HCM: phần chung áp luôn (cùng màn hình); so với file mẫu riêng ở đợt sau.

## Dữ liệu
- Bảng mới 4.41 (migration 0010), điền sẵn năm 2026 = 24.200.
- Dòng báo cáo (lưu cùng báo cáo) thêm trường có giá trị mặc định trống: không cần đổi dữ liệu cũ.
- Kết quả duyệt trên báo cáo ghi vào bảng kết quả kiểm của ngành đã có (4.27).

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| BR-195, BR-196 | `business/revenue_report_business.py` (`lines`, `is_ht`, `HT_NO_PRICE`, `FILE_PRICE_UNUSED`) | `tests/test_revenue_bcdt_20261221.py` ac252, ac253 |
| BR-197, UC-105 | `business/revenue_report_business.py` (`statuses`, `review_rows`), `services/review_revenue_lines_service.py`, `pages/revenue_report_page.py` (`_review_table`) | `tests/test_revenue_bcdt_20261221.py` ac254 |
| BR-198 | `business/revenue_report_business.py` (`_flags` -> DepartmentReviewBusiness.gaps) | `tests/test_revenue_bcdt_20261221.py` ac255 |
| BR-199 | `business/revenue_report_business.py` (`dyed_flag`, `outsource_scope`, `DYE_STAGES`) | `tests/test_revenue_bcdt_20261221.py` ac256 |
| BR-200, UC-106, 4.41 | `models/master.py`, migration 0010, `repositories/master_repository.py`, `repositories/revenue_data.py`, `services/save_report_rate_service.py`, `pages/exchange_rate_page.py` | `tests/test_revenue_bcdt_20261221.py` ac257 |
| BR-201 | `builders/revenue_builders.py` (`RevenueExcelBuilder`) | `tests/test_revenue_bcdt_20261221.py` ac258 |
| BR-202 | `business/revenue_report_business.py` (`suggestions`), `builders/revenue_builders.py`, `services/create_sales_requests_service.py`, page `_missing` | `tests/test_revenue_bcdt_20261221.py` ac260 |
| BR-203, UC-107 | `repositories/revenue_report_repository.py`, `services/save_revenue_plan_service.py`, `business/revenue_report_business.py` (`next_plan_no`) | `tests/test_revenue_bcdt_20261221.py` ac261, ac264 |
| BR-204, UC-108, F-22 | `business/revenue_report_business.py` (`CompareRule`), `builders/revenue_builders.py` (Compare builders), `services/compare_revenue_reports_service.py`, `services/export_revenue_compare_service.py` | `tests/test_revenue_bcdt_20261221.py` ac262_ac263, ac262 đổi đơn giá |
| hồi quy: các test cũ | – | `scripts/check.py`: ALL CHECKS PASSED (test cũ không sửa) |
