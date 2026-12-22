# woven_costing – Mở rộng 2026-12-22 (c): Team Gia công nhuộm lập phiếu gia công nhuộm thay cho FS

## Yêu cầu
- "tôi muốn bạn tạo riêng 1 nhóm cho gia công nhuộm và phân quyền cho họ được vào tab Gia công nhuộm thay vì FS"

## Câu hỏi đã trả lời ("ok" = theo đề xuất)
| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Tên nhóm | 1a: "Team Gia công nhuộm", trên phiếu ghi "GCN" |
| 2 | Nhóm mới lập gì | 2a: chỉ phiếu gia công nhuộm, không costsheet |
| 3 | FS1 / FS2 với tab Gia công nhuộm | 3a: không lập phiếu mới, vẫn xem phiếu cũ |
| 4 | Phiếu gia công FS đã lập | 4a: giữ là của FS, người lập làm nốt phiếu Nháp / Bị trả lại |
| 5 | Ai duyệt phiếu nhóm mới | 5a: Trưởng team + GCN, Trưởng đơn vị, SO |
| 6 | Costsheet "Gia công nhuộm" của FS | 6a: giữ nguyên |

## Thêm / sửa trong tài liệu
- Mới: actor "Team Gia công nhuộm", BR-209 (team GCN), BR-210 (FS không lập phiếu gia công mới), BR-211 (GCN không lập
  costsheet), AC-272..AC-275.
- Sửa: BR-51, BR-52, BR-53, BR-190 (ghi chú), 4.11 team thêm GCN (4.21 dùng chung), UC-40, UC-45, Màn hình 8.
- Không đổi: cách tính, file nhập / xuất, email (chỉ người nhận theo team như cũ), dữ liệu đã lưu – phiếu cũ giữ team cũ,
  không cần bản nâng cấp dữ liệu (team là chữ, thêm giá trị "GCN").

## Ảnh hưởng tới phần đã có
- UC-40, UC-45, UC-97, UC-98 với Sales FS1 / FS2: bị từ chối khi đã có ít nhất 1 tài khoản GCN (BR-210); trước đó
  như cũ. Nhờ vậy các bài kiểm tra cũ (Sales FS lập phiếu gia công, không có tài khoản GCN) vẫn đạt, không sửa.
- Team Dệt (BR-190), SO, Trưởng đơn vị: như cũ.
- Ngành Nhuộm kiểm phần nhuộm của phiếu gia công GCN như mọi phiếu (BR-110).

## Cách làm (dự kiến)
- `models/enums.py`: `RoleCode.GCN`; `models/access.py`: tên "Team Gia công nhuộm", `TEAM_ROLES` thêm GCN.
- `business/access_business.py`: `ensure_job_team` cho GCN / SO, từ chối FS (BR-210), Dệt (BR-190); `ensure_team` cho
  costsheet từ chối GCN (BR-211); quyền sửa / gửi duyệt phiếu cũ FS giữ nguyên.
- `frontend/.../pages/dyeing_job_page.py`: ẩn nút tạo / sao chép / tải file khi người dùng không lập được; câu báo khi không lập được.
- Kiểm tra: tệp mới `test_gcn_team_20261222.py` (AC-272..AC-275).

## Truy vết
| Mục | Code | Kiểm tra |
|---|---|---|
| BR-209, AC-272 | `models/enums.py`, `models/access.py`, `business/access_business.py` (`ensure_job_team`, `can_make_jobs`) | `test_gcn_team_20261222.py::test_ac272_*` |
| BR-210, AC-273 | `business/access_business.py` (`JobTeamRule`, `job_refusal`), `repositories/email_data.py` (`role_in_use`), 4 services tạo / sao chép / tải file, `list_dyeing_jobs` (`can_create`), `pages/dyeing_job_page.py` | `test_gcn_team_20261222.py::test_ac273_*` |
| BR-211, AC-274 | `business/access_business.py` (`JobOnlyTeamRule`, `ensure_team`) | `test_gcn_team_20261222.py::test_ac274_*` |
| AC-275 | (hồi quy) | `test_gcn_team_20261222.py::test_ac275_*` |
