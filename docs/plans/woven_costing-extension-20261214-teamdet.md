# woven_costing – Mở rộng 2026-12-14: Team Dệt

## Yêu cầu
Ngành Dệt tự lập costsheet (trước hết là Gia công dệt): chị Hải (hai.pt) lập, chị Thơ (tho.tt) là trưởng team duyệt.
Trước đây chỉ có team FS1 / FS2 nên ngành Dệt không lập / duyệt được.

## Câu hỏi đã chốt (người dùng trả lời 2026-12-14)
Vòng 1: 1c, 2a, 3a, 4a + "kèm mail của member gửi duyệt", 5a, 6a. Vòng 2: "ok" (1a, 2a, 3a).
1. Team Dệt lập được mọi hình thức bán như Sales (1c).
2. Costsheet team Dệt không cần ngành Dệt kiểm giá: trưởng team Dệt duyệt là đủ (2a).
3. Người duyệt phiếu team Dệt: Trưởng team + Team Dệt, Trưởng đơn vị, SO – như các team khác (3a).
4. Email chờ duyệt (E-01) phiếu team Dệt: trưởng team Dệt + Trưởng đơn vị (4a); **người gửi duyệt cũng nhận một bản – áp
   dụng mọi team** (vòng 2 câu 1a), cả E-01 và E-03.
5. Sales FS1 / FS2 không thấy phiếu team Dệt và ngược lại (5a).
6. Team Dệt không lập phiếu gia công nhuộm (6a).
7. Phiếu team Dệt có phần nhuộm vẫn qua ngành Nhuộm HCM / TCDN kiểm như cũ (vòng 2 câu 2a).
8. Báo cáo doanh thu ngành Nhuộm, cột Loại hàng: "DET", "DET-GC" khi gia công (vòng 2 câu 3a). Báo cáo ngành Dệt
   giữ "Hàng CTY" / "Hàng GC".

## Thêm / sửa trong tài liệu
- Mới: BR-188 (Team Dệt), BR-189 (team Dệt không qua ngành Dệt), BR-190 (team Dệt không lập phiếu gia công nhuộm),
  BR-191 (người gửi duyệt nhận bản sao E-01 / E-03); AC-235..AC-241.
- Sửa: BR-51 (team FS1 / FS2 / Dệt, câu báo), BR-52, BR-53 (team Dệt như các team), BR-121 (Loại hàng DET),
  BR-125 (bỏ phiếu team Dệt), BR-148 (E-01 / E-03 thêm người gửi duyệt), BR-149 (ngoại lệ BR-191), mục 2, 4.10, 4.11
  (team thêm "DET"), Màn hình 1 (lọc Team có "Dệt"), Màn hình 2 (trạng thái ngành Dệt), Màn hình 9.
- Không có UC mới: các UC cũ (UC-15..UC-26, UC-40, UC-56.., UC-92) áp thêm quy tắc mới.

## Ảnh hưởng tới cái đang có
- Phiếu đã lưu giữ nguyên team FS1 / FS2 / SO; không đổi dữ liệu, không cần sửa bảng (team là chữ, thêm giá trị "DET").
- Người chỉ có FS1 hoặc FS2 làm việc như cũ (AC-240). Người có từ 2 team (ví dụ FS1 + Dệt) không lập được phiếu, như
  người có FS1 + FS2 hiện nay.
- Email: từ nay người gửi duyệt (mọi team) nhận thêm 1 bản E-01 / E-03; còn lại như cũ.
- Quản trị viên phải cấp: chị Hải = Sales + Team Dệt (giữ Ngành Dệt HCM); chị Thơ = Trưởng team + Team Dệt; mở thêm
  trang Costsheet / Danh sách costsheet nếu chưa có (nhóm Ngành Dệt đã có).

## Dữ liệu
Không thêm cột, không cần migration: `team` của costsheet / phiếu gia công là chữ; vai trò mới `DET` chỉ là một mục
trong danh sách vai trò của ứng dụng (trang quản trị).

## Thay đổi khi làm (2026-12-14)
- Bản sao email cho người gửi duyệt (BR-191): người dùng chọn "Mỗi người tự bật" - ô tick "Nhận bản sao khi tôi gửi duyệt" trong "Email của tôi", mặc định không tick; Sales FS1 / FS2 giữ như cũ.
