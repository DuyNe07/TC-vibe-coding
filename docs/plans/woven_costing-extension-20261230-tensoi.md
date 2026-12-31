# woven_costing – Mở rộng 2026-12-30 (b): tên sợi tương đương

## Yêu cầu
Hai nguồn và file Sales ghi cùng một sợi bằng tên khác nhau (WHITE C / WHITE CACBON). Ghép trong app, Sales không phải sửa Excel.
Gặp thật ở mã EM33720025 (file IMA-HC…8936.xlsm): file theo sợi Peace, chỉ lệch tên sợi carbon, app báo 4 lỗi theo WFX.

## Câu hỏi đã chốt
- 1a: chỉ Phòng SO được ghép; Sales gặp cặp mới thì gửi SO xác nhận.
- 2a: ghép xong áp dụng cho mọi mã vải.

## Thêm / sửa trong tài liệu
- Mới: 4.43, UC-115..UC-117, BR-235..BR-238, AC-325..AC-335.
- Sửa: BR-129, BR-232, BR-234, UC-30, Màn hình 1, 3, 4.

## Ảnh hưởng tới cái đang có
- File trước đây bị từ chối chỉ vì cách ghi tên nay tạo được phiếu. File đang tạo được vẫn ra phiếu như cũ.
- Lỗi sợi ghi theo nguồn khớp nhiều nhất, có nêu tên nguồn (trước đây theo nguồn để sẵn).
- Phiếu đã có không đổi.

## Dữ liệu
- Revision mới (số trống kế tiếp của dev): bảng mới, để trống. Không đổi bảng đang có.

## Thứ tự làm
1. models + migration. 2. business: so tên (dùng chung cho Excel và đổi nguồn), gợi ý cặp, quyền. 3. repositories, dto, services,
controller. 4. Màn hình 1, 3, 4, chữ tiếng Anh. 5. Kiểm tra: AC-325..AC-334, toàn bộ test cũ, thử trên màn hình.

## Phần (c) làm chung: nguồn chuẩn, phiếu nháp cần điều chỉnh, trạng thái tải nhiều file
- Đã chốt với người dùng: SO / PD chốt nguồn ở màn hình mã vải; giống nhau tự điền WFX; mã chưa chốt vẫn gửi duyệt, có cảnh báo;
  mã đã chốt chỉ SO / PD đổi; file sai vẫn tạo nháp.
- Mới: 4.44, 4.45, UC-118, UC-119, BR-239..BR-245, AC-336..AC-347.
- Dữ liệu: thêm bảng nguồn chuẩn (chung revision với 4.43); mục cần điều chỉnh là trường mới của phiếu, mặc định trống, phiếu cũ không đổi.
- Quy tắc cũ bị thay: BR-129 "có lỗi thì không tạo phiếu". Không sửa test cũ nào: màn hình gửi thêm yêu cầu tạo nháp, cách gọi cũ vẫn như trước.
- Thứ tự: 1. nguồn chuẩn (so định mức, chốt, Màn hình 4). 2. tên sợi. 3. phiếu nháp + mục cần điều chỉnh. 4. tải nhiều file. 5. kiểm tra toàn bộ.

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| BR-235 | models/yarn_names.py, costsheet_import_business.match_yarns | AC-325, AC-326, AC-332, AC-334: test_adjust_draft_20261230, test_standard_source_20261230 |
| UC-115, BR-236 | suggestions, save_yarn_names_service | AC-327, AC-333: test_adjust_draft_20261230, test_standard_source_20261230 |
| UC-116, UC-117, BR-237 | standard_business, decide_yarn_name_service | AC-328, AC-329, AC-330: test_standard_source_20261230 |
| BR-234 | source_for | AC-331: test_adjust_draft_20261230 |
| BR-238 | yarns_differ, export_fabric_differences_service | AC-335: test_standard_source_20261230 |
| hồi quy: các test cũ | - | toàn bộ test cũ |
| UC-118, BR-239, BR-240 | models/standard_source.py, save_standard_sources_service | AC-336, AC-337, AC-338: test_standard_source_20261230 |
| BR-241 | fabric_source_business, get_source_status_service | AC-339, AC-340, AC-341: test_adjust_draft_20261230, test_standard_source_20261230 |
| BR-242, BR-243, UC-119 | costsheet_import_business, adjustment_business, resolve_adjustment_service | AC-342, AC-343, AC-344: test_adjust_draft_20261230 |
| BR-244 | costsheet_batch_business, check_costsheet_files_service | AC-345, AC-346: test_adjust_draft_20261230 |
| BR-245 (gia công dệt, mẫu tính giá chung) | with_choices | AC-347: test_adjust_draft_20261230 |
