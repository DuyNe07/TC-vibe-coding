# woven_costing - mở rộng 2026-12-02: Báo cáo doanh thu ngành (Nhuộm HCM, Nhuộm TCDN, Dệt HCM)

## Thêm / thay đổi
- Vai trò mới `NGANH_DET_HCM` (Ngành Dệt HCM). Màn hình 11 "Báo cáo doanh thu" trong nhóm "Ngành".
- Dữ liệu mới 4.30 (báo cáo tháng + các dòng). File F-13 (sản lượng tháng, có file mẫu), F-14 (báo cáo Excel 2 sheet).
- UC-65..UC-68; BR-119..BR-124; AC-124..AC-130.

## Ảnh hưởng tới cái đang có
- Không đổi cách tính giá, duyệt, duyệt giá ngành. Chỉ đọc kết quả tính đã lưu của phiếu.

## Dữ liệu đã lưu
- 1 bảng mới (migration 0004). Không đổi bảng cũ.

## Câu hỏi đã trả lời
Mẫu: BCDT NN TCDN - Tháng 10_2026, BCDT Ngành Nhuộm HCM (THANG 10 2026) (phần vải dệt), BCDT Ngành Dệt HCM -T.10.2026.
1a sản lượng do ngành tải; 2a đơn giá theo phiếu Sales đã duyệt; 3a loại hàng tự suy ra (OC không có phiếu theo file);
4a USD theo tỷ giá tháng; 5b làm cả 3 ngành; 6a có chốt tháng.

## Truy vết (điền khi làm)
| Mục | Code | Test | Trạng thái |
|---|---|---|---|
| 4.30, F-13, F-14 | `models/revenue_report.py`, migration 0004, `repositories/revenue_report_repository.py`, `builders/file_readers.py`, `builders/revenue_builders.py` | `test_ac124_*`, `test_ac125_*`, `test_ac129_*` | ✅ |
| BR-119, BR-120, UC-65 | `business/revenue_report_business.py`, services preview / save | `test_ac124_*`, `test_ac125_*`, `test_ac127_*`, `test_ac130_*` | ✅ |
| BR-121, BR-122, BR-123 | `business/revenue_report_business.py` (kind, lines, totals), `services/get_revenue_report_service.py` | `test_ac126_*`, `test_ac128_*` | ✅ |
| BR-124, UC-66..UC-68 | services get / lock / export / download_volume_template | `test_ac129_*` | ✅ |
| Màn hình 11 | `pages/revenue_report_page.py`, `manifest.py` | trình duyệt + test_pages_render | ✅ |
| AC-130 hồi quy | - | `test_ac130_*`, toàn bộ bài kiểm tra | ✅ |

Kết quả 2026-12-02: ALL CHECKS PASSED (808), migration 0004 đã chạy (1 bảng mới), APP IS HEALTHY. Trình duyệt (xuanttt, SO):
menu "Báo cáo doanh thu" hiện 3 ngành; Nhuộm TCDN tháng 11/2026 "Kiểm tra" file thử 3 OC -> "Đọc được 3 OC: ghép được 2, 1 OC
chưa có đơn giá", tổng doanh thu 15.459.942 (1.000 m × 8.925 đ/m của CS-ABLE-2026-00008 + 531 m HT theo đơn giá trong file);
không lưu báo cáo nào khi thử.
