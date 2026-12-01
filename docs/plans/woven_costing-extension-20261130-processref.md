# woven_costing - mở rộng 2026-11-30: Process reference (quy trình ngành theo mã hàng / OC)

## Thêm / thay đổi
- Dữ liệu mới: 4.25 Quy trình ngành theo mã hàng / OC, 4.26 Lần tải quy trình ngành. File nhập F-10 (mẫu:
  `KHĂN -VẢI-GC 2026.xlsx`, 2 sheet, ~2.740 dòng, 283 mã hàng).
- UC-52 Kiểm tra file quy trình ngành (chưa lưu), UC-53 Lưu (SO), UC-54 Xem Process reference, UC-55 Lấy công đoạn từ
  Process reference.
- BR-106 đọc file, BR-107 tìm theo mã vải (nguyên mã hoặc 10 ký tự đầu) / mã hàng, ưu tiên Số OC; BR-108 bảng đổi tên
  công đoạn (sheet "Tên Công Đoạn" file TCDN + các tên viết khác); BR-109 nút lấy công đoạn ngoài quy trình.
- Màn hình 5: mục "Quy trình ngành". Màn hình 2 (thẻ Nhuộm) và Màn hình 8 (Chi tiết dòng): dòng "Process reference" + nút.
- AC-110..AC-115.

## Ảnh hưởng tới cái đang có
- Không đổi cách tính, quyền, trạng thái, nút cũ. Nút mới chỉ điền bảng, không tự lưu.
- Dòng "Quy trình chuẩn" (BR-105) giữ nguyên; Process reference ở ngay dưới.

## Dữ liệu đã lưu
- Thêm 2 bảng mới (4.25, 4.26); bảng cũ và phiếu cũ không đổi. Chưa tải file thì app hiện "Chưa có quy trình của ngành cho
  mã này."

## Câu hỏi đã trả lời
1a SO tải ở Định mức và tham số (sau này ngành Nhuộm TCDN); 2 ok (mã vải nguyên mã / 10 ký tự đầu; phiếu gia công theo
Mã hàng); 3c ưu tiên OC, không có OC thì các quy trình khác nhau; 4 ok dòng "Process reference" dưới Quy trình chuẩn; 5b
nút lấy công đoạn; 6 theo sheet Tên Công Đoạn, Wicking = tính năng, Laminating = gia công ngoài; 7 phần duyệt giá ngành
làm sau.

## Truy vết (điền khi làm)
| Mục | Code | Test | Trạng thái |
|---|---|---|---|
| 4.25, 4.26, F-10, BR-106, UC-52, UC-53 | `models/process_reference.py`, `builders/file_readers.py`, `builders/process_ref_builders.py`, `repositories/process_ref_repository.py`, migration 0002, services preview / save / list | `test_ac110_*` | ✅ |
| BR-107, UC-54 | `business/process_ref_business.py` (find), `services/get_process_ref_service.py` | `test_ac111_*`, `test_ac112_*` | ✅ |
| BR-108, BR-109, UC-55 | `business/process_ref_business.py` (map_stage, suggest), `constants.py`, `services/suggest_process_stages_service.py` | `test_ac113_*`, `test_ac114_*` | ✅ |
| Màn hình 5, 2, 8 | `pages/norm_parameter_page.py`, `components/process_reference.py`, `components/costsheet_dyeing.py`, `pages/costsheet_page.py`, `pages/dyeing_job_page.py` | trình duyệt | ✅ |
| AC-115 hồi quy: test cũ | - | `test_ac115_*`, toàn bộ bài kiểm tra | ✅ |

Kết quả 2026-12-01: ALL CHECKS PASSED (528). Thử trên file thật KHĂN -VẢI-GC 2026.xlsx: 2 sheet, 2.740 dòng, 0 dòng bỏ
qua, mọi tên công đoạn ghép được; EF33290225 / EF34330025 / SQ00010024SQ21S tìm đúng; phiếu Poly thêm Setting, Coating, Cire.
Sau khi máy chủ dữ liệu chạy lại (2026-12-01): migration 0002 đã chạy, doctor APP IS HEALTHY. Trình duyệt (xuanttt):
Màn hình 5 tải + lưu file (2.740 dòng, 283 mã hàng, 2.492 OC, 0 bỏ qua); Màn hình 2 costsheet TCDN EF33290225 Poly hiện
Process reference (OC KDV20-SX-LO-0326-2338.3) và nút thêm Soaping, Setting, Setting, Xếp vải; Màn hình 8 phiếu
GC-SONE-2026-00001 dòng 1 hiện Process reference, nút báo "Không có công đoạn nào cần thêm." (đã có Coating, Cire), không
lưu phiếu. Ghi chú: bấm "Tạo costsheet" khi thử đã tạo phiếu nháp CS-ASTY-2026-00012 (người dùng tự Hủy nếu không cần).
Status -> Implemented.

## Sửa 2026-12-01: Tenter = Dry
- Người dùng: "Tenter = Dry ở quy trình chuẩn". BR-108: Tenter -> Dry (trước đây -> Setting); Pre-Setting vẫn -> Setting.
- BR-109: bước của Quy trình chuẩn lặp lại mà không có định mức riêng (Drying + Tenter = Dry hai lần) -> bỏ qua, không báo.
- AC-113 sửa: Poly "… Drying - Tenter - Coating - Cire …" -> thêm Coating, Cire (2 công đoạn).
- Ví dụ EF33290225 (Poly): trước thêm Soaping, Setting, Setting, Xếp vải -> sau sửa thêm Soaping, Setting, Xếp vải.
- Dữ liệu đã lưu không đổi; phiếu nào đã bấm nút trước đây giữ nguyên các dòng (Sales tự xoá dòng Setting thừa nếu có).
- Kết quả: ALL CHECKS PASSED (529, thêm `test_ac113_tenter_is_the_standard_dry_20261201`), APP IS HEALTHY; trên app CS-ASTY-2026-00012 (Poly) bấm nút -> "Đã thêm 3 công đoạn từ Process reference: Soaping, Setting, Xếp vải." (chưa lưu). Status -> Implemented.
