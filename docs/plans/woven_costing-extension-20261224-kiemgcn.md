# woven_costing – Mở rộng 2026-12-24 (b): Kiêm gia công nhuộm

## Yêu cầu
Một số tài khoản cần làm cả 2 việc: lập costsheet bán vải (FS1 / FS2) và lập phiếu gia công nhuộm.

## Câu hỏi đã chốt
1a chỉ FS1 / FS2 được dùng. 2a thấy mọi phiếu gia công team GCN. 3a duyệt như hiện nay (Trưởng team GCN, Trưởng đơn vị,
SO). 4a Trưởng team FS có ô này lập được phiếu gia công nhưng chỉ duyệt phiếu team FS mình.

## Thêm / sửa trong tài liệu
- Mới: BR-222, BR-223, AC-293..AC-297. Sửa: BR-51, BR-52, BR-210, Màn hình 8.

## Ảnh hưởng tới cái đang có
- Người không có ô "Kiêm gia công nhuộm": không đổi quyền gì.
- AC-275 giữ nguyên: 2 team cùng lúc vẫn bị chặn, vì ô kiêm là vai trò thêm, không phải team thứ hai.
- Câu báo 2 team vẫn chứa trọn câu cũ của BR-51.

## Dữ liệu
- Không thêm trường, không chuyển đổi. Phiếu đã lập giữ nguyên team.

## Truy vết (điền khi làm)
| Mục | Code | Test |
|---|---|---|
| BR-222 | `models/enums.py`, `models/access.py` (`KIEM_GCN`), `access_business.py` (`makes_jobs_too`, `job_team`, `job_refusal`, `ensure_job_team`, `can_view`) | ac293, ac294, ac295, ac297 |
| BR-223 | `access_business.py` (`TeamRule.describe_violation`, `_team_check`), `translation_texts.py` | ac296 |
| hồi quy: các test cũ | – | ac297, `scripts/check.py` |
