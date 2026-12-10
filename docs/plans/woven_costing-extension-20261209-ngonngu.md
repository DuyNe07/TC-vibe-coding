# Extension 2026-12-09 (b) - woven_costing: nút chọn Tiếng Việt / English

## Thêm / thay đổi
- UC-102 (mới): mỗi người tự chọn "Tiếng Việt" / "English" trên app vải; lựa chọn lưu theo tài khoản (4.40, bảng mới),
  chưa chọn = Tiếng Việt.
- BR-177 (mới): English đổi chữ trên cả 17 màn hình (tiêu đề, khối, thẻ, ô, cột, nút, hướng dẫn, giá trị danh sách hiện
  ra, mọi câu báo kể cả lỗi khi tải file). Không đổi: dữ liệu người dùng nhập / lưu, mã, số phiếu, OC, giá trị lưu trong
  dữ liệu, phần chung của hệ thống (đăng nhập, khung trái, trang quản trị), nhãn F-07, file tải lên và file mẫu.
- BR-178 (mới): English hiện số kiểu 25,860.50 và 18.46%; Tiếng Việt giữ 25.860,50; ngày giữ 09/12/2026; "đ" -> "VND".
- BR-179 (mới) + mục 5 "Ngôn ngữ của file": file Excel xuất ra theo ngôn ngữ người bấm; file đính kèm email tự động giữ
  tiếng Việt.
- BR-180 (mới): email E-01..E-05 (duyệt / trả lại / không duyệt / ngành từ chối, costsheet và phiếu gia công) gửi một
  email hai thứ tiếng: tiếng Anh trên, đường kẻ, tiếng Việt dưới; tiêu đề "<EN> / <VI>". E-06..E-14 giữ tiếng Việt.
- BR-181 (mới): menu bên trái của app vải ghi hai thứ tiếng "<VI> · <EN>", như nhau với mọi người.
- BR-182 (mới): chữ tiếng Anh lấy từ file từ điển người dùng đã duyệt; chữ thiếu bản Anh hiện tiếng Việt.
- Màn hình 1..17: thêm nút chọn ngôn ngữ (chỗ đặt chốt ở vòng hỏi giao diện).

## Ảnh hưởng tới phần đã có
- Không UC / BR / AC nào đổi ý nghĩa. Người dùng chưa chọn (tức mọi người hiện nay) thấy app y như trước: AC-226 hồi quy.
- Câu báo của các BR hiện có giữ nguyên chữ tiếng Việt; bản tiếng Anh là thêm, chỉ hiện cho người chọn English.
- Email E-01..E-05 thêm phần tiếng Anh ở trên; phần tiếng Việt, người nhận, thời điểm gửi, lịch sử email (4.38) giữ như cũ
  (tiêu đề lưu là tiêu đề hai thứ tiếng).
- File tải lên (F-01..F-06, F-13, F-15, F-20) và file mẫu không đổi; đọc file không phụ thuộc ngôn ngữ.
- Tên mục menu đổi sang dạng hai thứ tiếng: đường dẫn của từng trang giữ nguyên (link cũ vẫn mở đúng trang).

## Dữ liệu đã lưu
- Bảng mới 4.40 (username, language, updated_at), mặc định Tiếng Việt khi chưa có dòng; không đụng dữ liệu cũ, không
  chuyển đổi dòng nào. Cần 1 revision tạo bảng nếu bảng lưu theo cột.
- Không đổi giá trị đã lưu nào: trạng thái, hình thức bán, ngành… vẫn lưu tiếng Việt như cũ, chỉ chữ hiện ra đổi.

## Từ điển
- Gom toàn bộ chữ tiếng Việt cố định của app vải (2.692 câu chữ khác nhau, đã bỏ dữ liệu mẫu bộ định mức / báo giá),
  dịch nháp theo bảng thuật ngữ, ghi ra `bao-cao/Từ điển Việt - Anh app Tính giá vải dệt.xlsx`, chia sheet theo màn hình.
- Người dùng / Sales sửa cột "English (dùng)" rồi trả lời "đồng ý". Dòng loại "Không dịch" (tiêu đề file tải lên, dữ
  liệu danh mục, chữ chỉ ghi vào nhật ký) giữ tiếng Việt.

## Câu hỏi đã trả lời (2026-12-09)
- Vòng 1: 1a cả 17 màn hình; 2a câu báo đổi theo nút chọn; 3a Excel theo người bấm; 4: email duyệt gửi 2 thứ tiếng
  (tiếng Anh trên, tiếng Việt dưới), 4b-a chỉ email về duyệt costsheet / phiếu gia công; 5a nhãn in giữ tiếng Việt; 6b menu
  hai thứ tiếng; 7a làm file từ điển để người dùng sửa trước.
- Vòng 2: 1b số kiểu tiếng Anh khi English; 2a ngày giữ 09/12/2026; 3a gửi tài liệu và từ điển cùng lúc, "đồng ý" một lần.
- Mặc định đề xuất (người dùng không phản đối): lần đầu là Tiếng Việt; app nhớ lựa chọn theo tài khoản.
