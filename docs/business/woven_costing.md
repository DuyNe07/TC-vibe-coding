# Tính giá vải dệt

| Feature key | `woven_costing` (= folder name in `backend/features/` and `frontend/features/`) |
|---|---|
| Home group (Nhóm trên Trang chủ) | Kinh doanh Woven |
| Icon (Biểu tượng) | 🧵 |
| Owner (Người phụ trách) | Phòng SO (sửa 2026-11-25: trước đây ghi Sales Woven (team FS)) |
| Status (Trạng thái) | Implemented |
| Run mode (Chạy ở đâu) | Server |
| Last updated | 2026-12-30 |

> Phạm vi tài liệu này: **đợt 1** của ứng dụng "Tính giá vải dệt" (dữ liệu gốc + costsheet sales HCM / TCDN + duyệt +
> danh sách tổng hợp + in nhãn). Đợt 2 (báo giá ngành Nhuộm TCDN), đợt 3 (NGC), đợt 4 (ngành xác nhận chi phí theo OC)
> sẽ được thêm vào chính chức năng này bằng Prompt 05. Nguồn: `docs/business/_sources/woven-costing-discovery.md`.
> (sửa 2026-12-03: đợt 3, đợt 4 đã thêm; **đợt 2 – báo giá ngành Nhuộm TCDN** thêm ngày 2026-12-03: bảng đơn giá hóa chất,
> báo giá hóa chất Coating / Santa / Bonding / Tính năng đặc biệt, báo giá từng mặt hàng, yêu cầu báo giá, nối giá vào
> costsheet và phiếu gia công nhuộm – mục 4.32..4.35, F-16..F-19, UC-72..UC-89, BR-132..BR-146, Màn hình 12..15.)
> (thêm 2026-12-03, **email**: app gửi email khi có việc, email "Việc chờ tôi" buổi sáng, email báo cáo doanh thu ngành
> khi lưu báo cáo, nút "Gửi email" bằng tay – mục 4.36..4.38, UC-90..UC-96, BR-148..BR-158, Màn hình 16, 17.)
>
> File Excel gốc dùng để đối chiếu công thức (máy người dùng):
> - `D:\Vibe Coding\Woven-fabric\Format\Tinh Gia Det - HCM (Official) 2026 07 01.xlsm` (sheet CostSheet).
> - `D:\Vibe Coding\Woven-fabric\Format\Tinh Gia Det - TCDN (Official) 2026 07 01 .xlsm` (sheet CostSheet).
> - Dữ liệu gốc: `D:\Vibe Coding\Woven-fabric\Format\Master vai\` (Raw data - Peace, Raw data - WFX).
> - 4 costsheet thật để kiểm tra kết quả: `D:\Vibe Coding\Woven-fabric\Format\File kết quả\`.
>
> Ký hiệu trong công thức: `[x]` là trường dữ liệu ở mục 4; mọi tiền là VND trừ khi ghi USD; "/m" = trên 1 mét thành
> phẩm đặt hàng.

## 1. Goal (Mục tiêu)
Sales Woven (team FS1, FS2) hiện tính giá từng đơn bằng 2 file Excel có macro (nhuộm tại HCM hoặc TCDN). Mỗi đơn là
một file rời, nên không có danh sách tổng hợp, không có lịch sử phiên bản, việc duyệt làm qua email. Mỗi tháng hơn 200
đơn, hay sai ở chỗ tick sợi se / sợi hồ và ở thông số vải mới. Dữ liệu gốc thì SO phải ghép tay qua một file trung gian.

Ứng dụng thay cả 2 file. SO tải dữ liệu vải từ Peace / WFX lên và quản lý định mức, tham số có ngày hiệu lực. Sales lập
costsheet với kết quả tính đúng như Excel, được gợi ý tick Se / Hồ và cảnh báo độ co, GP%, OP%. Sau đó sales gửi trưởng
team hoặc trưởng đơn vị duyệt, gắn OC khi chốt đơn và in nhãn thông số vải. Mọi costsheet được lưu cùng phiên bản và
xem được trong một danh sách chung.

## 2. Actors (Người dùng)
| Actor | Description |
|---|---|
| Sales | Lập, lưu, sao chép costsheet; gửi duyệt; tạo phiên bản mới; nhập OC và chốt đơn; hủy; in nhãn; thêm khách hàng. Thuộc 1 team (FS1 hoặc FS2). Xem costsheet của cả team, chỉ sửa costsheet của mình |
| Trưởng team | Duyệt / trả lại costsheet của team mình; xem mọi costsheet của team. Cũng có thể lập costsheet như sales |
| Trưởng đơn vị | Duyệt / trả lại costsheet của cả 2 team; xem tất cả |
| SO (phòng SO) | Tải dữ liệu vải Peace / WFX; nhập nhanh, sửa mã vải; cập nhật tỷ giá, bộ định mức, tham số chung, hệ số theo mã hàng, ngày lễ; quản lý khách hàng. Toàn quyền trên mọi costsheet: lập (thường để thử tính năng), sửa, duyệt, mọi thao tác (sửa 2026-11-23: trước đây chỉ xem, không sửa) |
| PD | Nhập nhanh / sửa mã vải gấp (vải mới, vải thí nghiệm) |
| Team Dệt (thêm 2026-12-14) | Người của ngành Dệt lập costsheet như Sales, thuộc team "Dệt" (vai trò `DET`, BR-188): Sales + Team Dệt lập phiếu; Trưởng team + Team Dệt duyệt phiếu team Dệt. Phiếu team Dệt không qua ngành Dệt kiểm (BR-189); không lập phiếu gia công nhuộm (BR-190) |
| Team Gia công nhuộm (thêm 2026-12-22) | Người lập phiếu gia công nhuộm, thuộc team "Gia công nhuộm" (vai trò `GCN`, hiện trên phiếu là "GCN", BR-209): Sales + Team Gia công nhuộm lập, sao chép, tải từ file, gửi duyệt phiếu gia công nhuộm; Trưởng team + Team Gia công nhuộm duyệt phiếu team mình. Không lập costsheet (BR-211). Từ 2026-12-22 team FS1 / FS2 không lập phiếu gia công nhuộm mới (BR-210) |
| Người kiêm gia công nhuộm (thêm 2026-12-24 (b)) | Sales / Trưởng team thuộc Team FS1 hoặc FS2 được tick thêm "Kiêm gia công nhuộm" (vai trò `KIEM_GCN`, BR-222): lập costsheet cho team FS của mình và lập phiếu gia công nhuộm cho team Gia công nhuộm (GCN) trên cùng một tài khoản |
| Quản trị viên | Tạo tài khoản đăng nhập (tên hiển thị = họ tên), cấp quyền màn hình và **vai trò** của ứng dụng trên trang `/admin`, giống ứng dụng Tính giá sợi. Vai trò: `SALES`, `TRUONG_TEAM`, `TRUONG_DON_VI`, `SO`, `PD`, `NGANH_NHUOM_HCM`, `NGANH_NHUOM_TCDN` (thêm 2026-12-02, BR-110), `NGANH_DET_HCM` (thêm 2026-12-02, BR-119), và team `FS1`, `FS2` (BR-51) |
| Ngành Nhuộm HCM / Ngành Nhuộm TCDN (thêm 2026-12-02) | Kiểm giá Sales đã tính cho phần nhuộm của ngành mình: xem phiếu, so với quy trình thật của OC, Duyệt / Từ chối, yêu cầu Sales tính giá hoặc nhập OC, tải file OC (UC-56..UC-64). Ngành Dệt: đợt sau |
| Ngành Dệt HCM (thêm 2026-12-02) | Lập báo cáo doanh thu ngành Dệt HCM hằng tháng (UC-65..UC-68). Duyệt giá ngành Dệt: đợt sau |
| Người báo giá hóa chất TCDN (thêm 2026-12-03) | Vai trò `TCDN_BAO_GIA_HC` (2 người). Lập, sửa, gửi duyệt báo giá hóa chất Coating / Santa / Bonding / Tính năng đặc biệt; trả lời yêu cầu báo giá loại "Hóa chất"; lập phiếu "Báo giá cho Sales" (UC-75..UC-81, UC-88) |
| Người báo giá quy trình TCDN (thêm 2026-12-03) | Vai trò `TCDN_BAO_GIA_QT` (2 người). Lập, tính, gửi duyệt báo giá từng mặt hàng (cả quy trình nhuộm); trả lời yêu cầu báo giá loại "Quy trình" (UC-82..UC-84, UC-88, UC-89) |
| Trưởng ngành TCDN (thêm 2026-12-03) | Vai trò `TRUONG_NGANH_TCDN`. Duyệt / trả lại / ngưng dùng báo giá hóa chất và báo giá từng mặt hàng (UC-78); xem mọi yêu cầu báo giá |
| Mọi người dùng của ứng dụng (thêm 2026-12-03, email) | Nhận email theo BR-148; tự điền / sửa email của mình và bật / tắt từng loại email (UC-91); xem email gửi cho mình (UC-95) |
| SO (thêm 2026-12-03, email) | Quản lý danh sách email người nhận (UC-90); xem mọi email đã gửi và gửi lại (UC-95, UC-96) |
| Quản trị viên (thêm 2026-12-03, email) | Điền một lần hộp thư chung của ứng dụng (địa chỉ email công ty IT cấp cho app) trên trang quản trị, thẻ "Email ứng dụng"; bật một lần việc tự gửi email "Việc chờ tôi" buổi sáng ở thẻ "Tác vụ tự động" (BR-150, BR-154) |
| SO (thêm 2026-12-03) | Thêm: tải bảng đơn giá hóa chất (UC-72, UC-73) và bảng đơn giá theo phút công đoạn nhuộm TCDN trong bộ định mức (4.5.14); làm thay được mọi việc của 3 vai trò trên |

## 3. Glossary (Thuật ngữ)
| Term | Meaning |
|---|---|
| Costsheet | Phiếu tính giá 1 mã vải cho 1 đơn hàng / báo giá, gồm chi phí sợi, ngành Dệt, ngành Nhuộm, giá bán và lợi nhuận |
| Số costsheet | Mã định danh phiếu, dạng `CS-YYYY-NNNNN`; các phiên bản cùng số costsheet |
| Phiên bản | Lần sửa của một costsheet đã duyệt; v1, v2, … |
| TCFNO / mã vải | Mã vải 10 ký tự (ví dụ EM35790026) |
| Tên hàng SY | Phần đuôi sau 10 ký tự của mã trong Peace (ví dụ SN04 trong EF29500023SN04); dùng cho đợt 2 |
| Peace / WFX | 2 hệ thống quản lý thông số vải của công ty. Peace được ưu tiên |
| Mộc / Thành phẩm (TP) | Vải sau dệt chưa nhuộm / vải sau nhuộm hoàn tất |
| Hình thức bán | Mộc (bán vải mộc) / Vải Thành Phẩm (dệt + nhuộm) / Vải Nhuộm (mua mộc ngoài về nhuộm) / Gia công dệt (khách giao sợi, mình dệt ra mộc) / Gia công nhuộm (khách giao mộc, mình nhuộm) (sửa 2026-11-25: thêm 2 loại gia công) |
| Nhà máy nhuộm | HCM hoặc TCDN; quyết định cách tính chi phí nhuộm |
| Mật độ dọc / ngang | Số sợi dọc / ngang trên 10 cm (Density Warp / Density Weft) |
| Độ co | Độ co vải khi nhuộm = (mật độ ngang TP − mật độ ngang mộc) ÷ mật độ ngang TP |
| Độ co mắc | Tỷ lệ hao sợi dọc khi mắc, theo từng mã vải, mặc định 10% |
| Se | Xe sợi (sợi có độ săn T/M) |
| Hồ | Hồ sợi dọc trước khi dệt |
| T/M | Độ săn, số vòng xoắn trên 1 mét sợi |
| Spun / Filament | Sợi xơ ngắn / sợi xơ dài |
| SIM / NIM / HIM | Các loại sợi filament có nối (intermingle). SIM, NIM phải hồ; HIM không cần hồ |
| Sợi cặn | Phần sợi thừa, được thanh lý theo giá thanh lý sợi cặn |
| % B/C | Tỷ lệ hàng loại B, C (mộc và thành phẩm), được thanh lý theo giá thanh lý TP B, C |
| Hệ số số lượng | Hệ số nhân chi phí ngành Dệt theo số mét mộc |
| Định mức | Bảng chi phí chuẩn của từng công đoạn theo khoản mục, có ngày hiệu lực |
| Khoản mục | Nhân công, Khấu hao, Điện, Vật tư, Nhiên liệu, Hóa chất, CPQL (chi phí quản lý) |
| Bộ định mức | Một lần SO tải lên toàn bộ các bảng định mức, có ngày hiệu lực |
| Bộ tham số chung | Các con số cố định (S&A %, VAT %, tiêu hao…), có ngày hiệu lực |
| Ngày tính giá | Ngày sales chọn trên costsheet; quyết định tỷ giá, bộ định mức và bộ tham số được dùng |
| Main OC | Phần số OC trước dấu chấm (ví dụ KDV10-SX-LO-0726-6564) |
| Summary OC | Số OC có dấu chấm (ví dụ KDV10-SX-LO-0726-6564.1), tách theo màu / quy trình / tính năng / cấp màu |
| Loại giá | Điều kiện giao hàng: FOB, CIF, EXW, CPT, CIP, FCA |
| F&I | Chi phí vận chuyển và bảo hiểm (Freight & Insurance) |
| GP / GP% | Lãi gộp = giá bán − giá vốn; GP% = GP ÷ giá bán |
| S&A | Chi phí bán hàng và quản lý = giá vốn × tỷ lệ S&A |
| OP / OP% | Lãi hoạt động = GP − S&A − Commission − F&I − Lãi vay; OP% = OP ÷ giá bán |
| Ngày làm việc | Thứ 2 đến thứ 6, trừ ngày lễ do SO nhập |
| Blended | Cấp màu pha: chi phí = tổng (tỷ trọng × chi phí từng cấp màu), tổng tỷ trọng = 100% |
| Liên hệ TCDN | Công đoạn / tính năng cần TCDN báo giá hóa chất; khi chưa có giá thì tính 0 và cảnh báo |
| Bảng đơn giá hóa chất (thêm 2026-12-03) | Giá mua từng hóa chất (đ/kg), SO tải lên theo tháng (4.32) |
| Toa hóa chất (thêm 2026-12-03) | Danh sách hóa chất và lượng dùng của 1 lớp keo / 1 công đoạn |
| Báo giá hóa chất / mã dòng giá (thêm 2026-12-03) | Một dòng giá hóa chất của ngành TCDN cho 1 tên hàng SY + khách hàng + gia công / tính năng + quy trình; mã `CT-001` (Coating), `SA-001` (Santa), `BD-001` (Bonding), `DB-001` (Tính năng đặc biệt) (4.33) |
| Lớp keo (thêm 2026-12-03) | Một lần tráng của Coating; một mã Coating có 1..n lớp, giá tổng = cộng các lớp |
| Báo giá từng mặt hàng (thêm 2026-12-03) | Báo giá cả quy trình nhuộm của 1 mã hàng / OC do ngành TCDN tính theo thời gian sản xuất từng công đoạn; số `BGMH-YYYY-NNNNN` (4.34) |
| Yêu cầu báo giá (thêm 2026-12-03) | Sales xin ngành TCDN báo giá khi chưa có giá; số `YCBG-YYYY-NNNNN` (4.35) |

## 4. Data (Dữ liệu)

### 4.1 Mã vải (Fabric)
Một dòng cho mỗi TCFNO.

| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| tcfno | text | Yes | đúng 10 ký tự, chữ in hoa + số, duy nhất | Mã vải đã làm sạch (BR-02) | EM35790026 |
| tcfno_raw | text | No | ≤ 40 | Mã gốc trong file | GEF29500023SN04 |
| sy_item | text | No | ≤ 30 | Tên hàng SY (đuôi mã) | SN04 |
| fabric_name | text | Yes | ≤ 300 | Tên vải (Fabric) | TC34/2(65/35)SE800+CTRANG+DTY75D/36F/1 |
| structure | text | No | | Structure | EM |
| fabric_kind | text | No | | Fabric Kind | Export MULTI YARN |
| tcfno_status | text | No | | TCFNO Status (TRIAL / OFFICIAL…) | OFFICIAL |
| created_date | date | No | | Date create | 2026-07-08 |
| in_charge | text | No | | In-Charge | Vinh Khuu The |
| greige_width_cm | decimal | No | ≥ 0 | Khổ mộc (cm) | 175 |
| greige_cut_width_cm | decimal | No | ≥ 0 | Khổ cắt mộc | 175 |
| greige_gsm | decimal | No | ≥ 0 | Trọng lượng mộc g/m2 | 202.29 |
| greige_g_per_m | decimal | No | ≥ 0 | Trọng lượng mộc g/m | 354 |
| greige_warp_density | decimal | No | ≥ 0 | Mật độ dọc mộc (sợi/10 cm) | 344 |
| greige_weft_density | decimal | No | ≥ 0 | Mật độ ngang mộc (sợi/10 cm) | 205 |
| greige_shrink_warp, greige_shrink_weft | decimal | No | | Độ co dọc / ngang ghi trong hệ thống (tham khảo) | 7.5 |
| finished_width_cm, finished_cut_width_cm, finished_gsm, finished_g_per_m, finished_warp_density, finished_weft_density, finished_shrink_warp, finished_shrink_weft | decimal | No | ≥ 0 | Các thông số tương ứng của thành phẩm (nhóm "After") | 153 |
| warping_loss_rate | decimal | Yes | 0 ≤ x < 1; mặc định 0.10 | Độ co mắc | 0.10 |
| source | list: Peace / WFX / Nhập tay | Yes | | Nguồn dữ liệu hiện tại | Peace |
| remark | text | No | ≤ 500 | Ghi chú (Remark) | THONG SÔ THIET KE |
| updated_at, updated_by | datetime, text | Yes | | Lần cập nhật cuối | |

### 4.1a Thông số mã vải theo nguồn (Fabric source data) (thêm 2026-12-30, BR-230)
Một dòng = 1 mã vải × 1 nguồn (WFX hoặc Peace). Mã có ở cả hai nguồn có 2 dòng, không dòng nào ghi đè dòng kia.
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| tcfno | text | Yes | mỗi mã × nguồn 1 dòng | Mã vải | EF31650624 |
| source | list: WFX / Peace | Yes | | Nguồn của bộ thông số này | WFX |
| các trường thông số của 4.1 | | như 4.1 | như 4.1 | Tên vải, khổ, g/m, g/m2, mật độ… của nguồn đó | |
| yarns | các dòng 4.2 | No | | Dòng sợi của nguồn đó | |
| updated_at, updated_by | datetime, text | Yes | | Lần cập nhật cuối của nguồn đó | 30/12/2026 09:00 |

Độ co mắc dùng chung cho cả hai nguồn của một mã. Mã "Nhập tay" không có dòng 4.1a (vẫn ở 4.1). Dữ liệu đang có trước
2026-12-30: mỗi mã thành 1 dòng của nguồn đang ghi ở 4.1; nguồn còn lại chưa có cho tới khi SO tải lại file (BR-230).

### 4.2 Thành phần sợi (Fabric yarn)
Nhiều dòng cho mỗi mã vải; thứ tự giữ như trong file.

| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| tcfno | text | Yes | có trong 4.1 | Mã vải | EM35790026 |
| direction | list: WARP / WEFT | Yes | "Warp", "WARP", "Soi doc", "Sợi dọc" -> WARP; tương tự WEFT | Hướng sợi | WARP |
| seq | integer | Yes | 1..9 trong mỗi hướng | Số thứ tự dòng sợi trong hướng | 1 |
| full_yarn_name | text | No | | FNAME, mô tả sợi đầy đủ của vải | DTY150D/48F/1-HIM … |
| yarn_code | text | No | | YCODE | 005679 |
| yarn_name | text | Yes | | YNAME, tên sợi (có thể là sợi se ghép) | TC 50/2 (65/35) - 800T/M YD |
| rate | decimal | Yes | 0..100 | Rate, tỷ lệ % của sợi trong vải | 2.38 |
| yarn_kind | list: Sợi đơn / Sợi se | No | "Soi don" -> Sợi đơn; "Soi se" -> Sợi se | Loại sợi | Sợi se |
| raw_yarn_code | text | No | rỗng hoặc 0 -> lấy yarn_code | YCODE sợi gốc | 004311 |
| raw_yarn_name | text | Yes | rỗng -> lấy yarn_name | YNAME sợi gốc | TC50/1(65/35) |
| raw_rate | decimal | Yes | 0 hoặc rỗng -> 100 | RATE, tỷ lệ % sợi gốc trong sợi ghép | 100 |
| twist_tpm | text | No | BR-04 | Độ săn (T/M) lấy từ tên sợi | 800T/M |

### 4.3 Lần cập nhật dữ liệu vải (Fabric import log)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| imported_at | datetime | Yes | Thời điểm lưu | 2026-11-20 09:15 |
| imported_by | text | Yes | Người tải | so01 |
| file_names | text | Yes | Tên 4 file | Weaving control.xlsx; … |
| new_count, changed_count, unchanged_count, missing_yarn_count, error_count | integer | Yes | Số mã mới / thay đổi / không đổi / thiếu sợi / lỗi | 12 / 30 / 2790 / 6 / 0 |

### 4.4 Tỷ giá (Exchange rate)
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| month | integer | Yes | 1..12 | Tháng | 9 |
| year | integer | Yes | 2020..2100 | Năm | 2026 |
| rate | decimal | Yes | > 0 | Tỷ giá VND/USD | 26080 |
| updated_by, updated_at | text, datetime | Yes | | | |
(month, year) là duy nhất (BR-60).

### 4.5 Bộ định mức (Norm set)
Mỗi lần SO tải file định mức (mục 5, F-05) tạo một bộ định mức mới.

| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| norm_set_code | text | Yes | tự sinh `DM-YYYYMMDD-NN`, duy nhất | Mã bộ | DM-20260101-01 |
| effective_from | date | Yes | không trùng bộ khác | Ngày hiệu lực | 2026-01-01 |
| note | text | No | ≤ 300 | Ghi chú | Định mức năm 2026 |
| uploaded_by, uploaded_at | text, datetime | Yes | | | |

Bộ định mức gồm các bảng sau (cột đúng như sheet tương ứng của F-05):

**4.5.1 Đơn giá theo phút (sheet `DonGiaPhut`)**: mỗi dòng 1 công đoạn máy:
- công đoạn: `SE - FILAMENT`, `SE - XƠ NGẮN`, `MAC`, `CONE`, `DET`, `KIEM HANG_1` (kiểm hàng bán mộc), `KIEM HANG_2`
  (kiểm hàng giao nhuộm), `BẤM ĐỐT - CARBON`;
- tốc độ máy BQ, số cọc BQ, chu vi guồng;
- thời gian hoạt động (phút/ngày);
- đơn giá theo phút của Nhân công, Khấu hao, Điện, Vật tư, Nhiên liệu, CPQL (đ/phút).

Giá trị ban đầu = sheet `DM 2025` của file HCM (ví dụ `SE - FILAMENT`: tốc độ 8.000, số cọc 256, thời gian 1.211,50
phút; đơn giá 1.019 / 350 / 347 / 87 / 0 / 134).

**4.5.2 Tham số Se (sheet `ThamSoSe`)**, cho Filament / Xơ ngắn:

| Tham số | Filament | Xơ ngắn |
|---|---|---|
| Đơn giá máy chạy (đ/phút) | 1.832,66 | 1.038,21 |
| Đơn giá chuẩn bị (đ/lần) | 460.728 | 332.623 |
| Sản lượng / lần chuẩn bị (kg) | 155 | 140 |
| TG chuẩn bị / lần (phút) | 330 | 240 |
| Số cọc | 2.048 | 4.240 |
| Số máy | 8 | 31 |
| Số ca | 3 | 3 |

Thêm 2 tham số chung: tổng nhân sự Se hiện có = 33; số giờ làm / ngày dùng tính số lần chạy máy = 22,5.

**4.5.3 Tham số Mắc / Kiểm (sheet `ThamSoMacKiem`)**:
- tổng canh chuẩn 7.800;
- số nhịp chuẩn 12;
- hệ số khi sợi dọc có se 1,97;
- tốc độ kiểm `KIEM HANG_1` 11, `KIEM HANG_2` 11 (m/phút).

**4.5.4 Định mức Hồ (sheet `DinhMucHo`)**:
- mỗi dòng: nguyên liệu hồ (DTY, PE, TC, TR, Visco, Cotton/OE, NYLON, FDY/ITY, ATY) + nhóm tổng canh;
- 6 khoản mục (đ/m): Nhân công, Khấu hao, Điện, Vật tư, Nhiên liệu, CPQL;
- Hóa chất (đ/m).

Nhóm tổng canh:
- NYLON, ATY, FDY/ITY: `<9000`, `9000:10000`, `10000:11000`, `11000:12000`, `>12000`;
- DTY: `<5000`, `5000:7000`, `7000:9000`, `9000:11000`, `>11000`;
- các nguyên liệu khác: `<5000`, `5000:7000`, `>7000`.

Giá trị ban đầu = sheet `DM Ho 2025`.

**4.5.5 Định mức Dệt (sheet `DinhMucDet`)**:
- mỗi dòng: mật độ ngang (sợi/cm, số nguyên);
- Nhân công, Khấu hao, Điện, Vật tư, Nhiên liệu, CPQL (đ/m mộc).

Giá trị ban đầu = sheet `Định mức Dệt`.

**4.5.6 Chi số (sheet `ChiSo`)**:
- hệ sợi (Filament / Spun), chi số (ví dụ `75D + CB`, `45/2`), chi số chuyển đổi (số);
- danh sách độ săn được chọn (170, 254, 300, …).

Giá trị ban đầu = sheet `Dữ liệu` / `DATAHCM`.

**4.5.7 Nhuộm HCM – định mức tiêu chuẩn (sheet `NhuomHCM_TieuChuan`)**:
- mỗi dòng: loại vải (Cotton thường, TC/CVC/TR thường, PE thường, Sọc màu, Melange) + cấp màu (Trắng, Nhạt, Trung bình,
  Đậm, Đặc biệt);
- 7 khoản mục đ/kg TP: HCTN, Tiền lương, Khấu hao, Điện, Nhiên liệu, Vật tư, Quản lý.

Giá trị ban đầu = sheet `TỔNG HỢP` dòng 5-57.

**4.5.8 Nhuộm HCM – công đoạn đặc biệt (sheet `NhuomHCM_CongDoan`)**:
- tên công đoạn (DOT LONG, RELAX_DINH HINH, MAI, WASH, COMPACT ONG, …);
- 7 khoản mục đ/kg;
- tiêu hao (%).

Giá trị ban đầu = `TỔNG HỢP` dòng 64-86 và 126-136.

**4.5.9 Nhuộm HCM – tính năng đặc biệt (sheet `NhuomHCM_TinhNang`)**:
- mỗi dòng: tính năng (CHONG TIA CUC TIM, KHANG TINH DIEN, …) + loại vải (để trống = áp cho mọi loại vải);
- hóa chất dùng (ghi chú);
- 7 khoản mục đ/kg.

Giá trị ban đầu = `TỔNG HỢP` dòng 92-117.

**4.5.10 Nhuộm TCDN – quy trình (sheet `NhuomTCDN_QuyTrinh`)**: mỗi dòng 1 mã quy trình:
- `Nhuộm tiêu chuẩn-<NL>-<cấp màu>`, hoặc tên công đoạn (Chuẩn Bị, CPB, Singeing, Enzyming, Setting, WR, …);
- thành phần nhuộm, nguyên liệu nhuộm (Khăn, Nylon, Cotton/Nylon, Poly, Cotton/Poly, Yarn dyed), cấp màu (White, Light,
  Medium, Dark, Special, All);
- quy trình chuẩn (chuỗi công đoạn);
- Hóa chất, Nhân công, Khấu hao, Điện, Nhiên liệu, Vật tư, CPQL;
- xưởng (Nhuộm / Phụ trợ), tiêu hao (%).

Riêng dòng CPB có 4 dòng theo nguyên liệu (Nylon, Cotton/Nylon, Poly, Cotton/Poly).

Đơn vị:
- Hóa chất tính cho vải 250 g/m;
- các khoản mục khác tính đ/m.

Giá trị ban đầu = sheet `Tiêu chuẩn` file TCDN.

**4.5.11 Nhuộm TCDN – hóa chất CPB / Tenter (sheet `NhuomTCDN_HoaChat`)**: mỗi dòng 1 khóa:
- các khóa: Mercerzing, Suse, CPB theo nguyên liệu, và `W/R (C6)`, `D.W/R`, `NON-PFC (C0)`, `BONGDING (W/R;DW/R)`,
  `BONGDING (NON-PFC)` kèm nhóm trọng lượng 1 (≤ 150 g/m2) / 2 (> 150 g/m2);
- chi phí hóa chất (đ/m cho vải 250 g/m).

Giá trị ban đầu = sheet `HC CPB Tenter`.

**4.5.12 Danh mục chọn (sheet `DanhMuc`)**:
- công đoạn đặc biệt HCM, tính năng đặc biệt HCM;
- tên công đoạn TCDN (sheet `Tên Công Đoạn`);
- hóa chất WR, phẩm nhuộm đặc biệt (Phẩm nhuộm AK, Cation Dye);
- nguyên liệu hồ.

**4.5.13 Spandex cộng thêm (sheet `Spandex`)** (thêm 2026-11-23):
- mỗi dòng: loại spandex (số đứng sau "SP", ví dụ 40) và số cộng thêm vào chi số chuyển đổi (≥ 0);
- loại spandex không trùng;
- giá trị ban đầu: SP 40 = 16, SP 70 = 22 (theo sheet "Dữ liệu" file Excel);
- bộ định mức lưu trước 2026-11-23 (chưa có bảng này) dùng giá trị ban đầu.

**4.5.14 Nhuộm TCDN – đơn giá theo phút từng công đoạn (sheet `NhuomTCDN_DonGiaPhut`)** (thêm 2026-12-03, dùng cho báo
giá từng mặt hàng 4.34):
- mỗi dòng: xưởng (Nhuộm / Tenter / Phụ trợ / Hoàn tất, đóng gói), stage (tên tiếng Anh, ví dụ Pretreatment, Kuster
  dyeing), công đoạn (tiếng Việt), **công đoạn costsheet** (tên dòng trong 4.5.10 để lấy tiêu hao, trống = không có);
- 6 khoản đ/phút: Nhân công, Khấu hao, Điện, Nhiên liệu, Vật tư, CPQL;
- khóa = xưởng + stage (Mid-inspection có ở cả Tenter và Phụ trợ).

Giá trị ban đầu = sheet `Dinh muc` của file "BAO GIA TUNG MAT HANG - template.xlsx" (34 dòng, bản đang áp dụng; ví dụ
Pretreatment: 2.784,40 / 70,97 / 166,90 / 0 / 63,84 / 136,10). Công đoạn costsheet ban đầu: Pretreatment -> Chuẩn Bị,
Singeing, Enzyming, CPB, Peach, L-Box, Santa, Bonding, Raising, Brush, Buffing, Shearing, Coating, Cire, Tenter, Curing
-> cùng tên; Mezering -> Mercerzing; Ageing room -> Ageing room 2; Suse -> Suse 2; Dehydrator -> Vắt khô; Scutchar -> Xếp
vải; Dry -> Tenter; W/R -> WR; Mid-inspection -> Kiểm Trung Gian; Print -> In Truyền Nhiệt; Inspection, packing -> Kiểm
Hàng-Đóng Gói; các stage nhuộm (Kuster dyeing, Experiment dyeing, High pressure dyeing-S / -T, Towel dyeing, Low pressure
dyeing) và Open cutting -> trống. Bộ định mức đã lưu chưa có bảng này dùng giá trị ban đầu (như 4.5.13).

### 4.6 Bộ tham số chung (Parameter set)
Mỗi lần SO lưu tạo 1 bộ có ngày hiệu lực. Costsheet hiện các giá trị này làm **mặc định**; sales được sửa trên từng
costsheet (BR-46), trừ các dòng ghi "chỉ SO".

| Field | Type | Giá trị ban đầu | Description |
|---|---|---|---|
| effective_from | date | 2026-01-01 | Ngày hiệu lực (duy nhất) |
| sa_rate | decimal | 10,09% | Tỷ lệ S&A trên giá vốn |
| vat_rate | decimal | 8% | VAT |
| warp_loss_base | decimal | 0,82% | Tiêu hao sợi dọc cơ bản |
| warp_loss_twist | decimal | 1% | Cộng thêm khi sợi dọc có Se |
| warp_loss_size | decimal | 2,06% | Cộng thêm khi sợi dọc có Hồ |
| weft_loss_table | 6 số | Se: 6,77% @130 cm, 5,47% @175 cm, 4,77% @215 cm; không Se: 5,75%, 4,45%, 3,75% | Tiêu hao sợi ngang theo khổ mộc |
| twist_loss_offset | decimal | 1% | Trừ khi tính sản lượng Se |
| greige_bc_rate_grey | decimal | 4% | % B/C mộc khi Hình thức bán = Mộc |
| greige_bc_rate_other | decimal | 5% | % B/C mộc khi bán thành phẩm |
| finished_bc_rate_grey | decimal | 0% | % B/C TP khi Hình thức bán = Mộc |
| finished_bc_rate_other | decimal | 4% | % B/C TP khi bán thành phẩm |
| yarn_waste_price | decimal | 15.000 đ/kg | Giá thanh lý sợi cặn |
| bc_fabric_price | decimal | 5.000 đ/m | Giá thanh lý TP B, C |
| quantity_factor_table | bảng | xem BR-23 | Hệ số số lượng theo số mét mộc |
| trial_quantity_factor | decimal | 2 | Hệ số số lượng cho đơn Thí nghiệm |
| warping_extra_loss | decimal | 0,65% | Hao mắc cộng thêm |
| size_chemical_factor | decimal | 1,11 | Hệ số nhân hóa chất hồ |
| default_warping_loss | decimal | 10% | Độ co mắc mặc định cho mã mới |
| hcm_small_lot_kg | decimal | 250 kg | Dưới mức này nhuộm HCM nhân hệ số |
| hcm_small_lot_factor | decimal | 2 | Hệ số nhuộm HCM cho thí nghiệm / lô nhỏ (HCTN và Tiền lương) |
| tcdn_standard_dye_loss | decimal | 4% | Tiêu hao nhuộm tiêu chuẩn TCDN |
| tcdn_factor_large | decimal | 0,95 khi ≥ 50.000 m | Hệ số TCDN |
| tcdn_factor_dye_small | decimal | 1,2 khi ≤ 150 m | Hệ số TCDN nhuộm |
| tcdn_factor_partial_small | decimal | 1,5 khi ≤ 100 m | Hệ số TCDN partial |
| min_shrinkage | decimal | 5% (chỉ SO) | Độ co tối thiểu không cần lý do |
| gp_threshold | decimal | 15% (chỉ SO) | Ngưỡng cảnh báo GP% |
| op_threshold | decimal | 6,4% (chỉ SO) | Ngưỡng cảnh báo OP% |
| yarn_price_valid_days | integer | 5 (chỉ SO) | Số ngày làm việc giá sợi còn hiệu lực |

**Sửa 2026-11-25 – tham số chia theo ngành và gom thành bảng.** Mỗi tham số trên thuộc đúng 1 nhóm (hiển thị theo nhóm
ở Màn hình 5 và thẻ Tham số của costsheet):
- **Sợi:** warp_loss_base, warp_loss_twist, warp_loss_size, weft_loss_table, twist_loss_offset, yarn_waste_price,
  yarn_price_valid_days.
- **Dệt:** bảng discount sản lượng Dệt (4.6.1), warping_extra_loss, default_warping_loss, size_chemical_factor.
- **Nhuộm HCM:** bảng discount sản lượng Nhuộm HCM (4.6.1).
- **Nhuộm TCDN:** tcdn_standard_dye_loss, bảng discount sản lượng Nhuộm TCDN (4.6.1).
- **Giá bán & chung:** sa_rate, vat_rate, gp_threshold, op_threshold, bảng % B/C (4.6.2), bc_fabric_price,
  min_shrinkage.

Các tham số rời cũ của discount (quantity_factor_table, trial_quantity_factor, hcm_small_lot_kg, hcm_small_lot_factor,
tcdn_factor_large, tcdn_factor_dye_small, tcdn_factor_partial_small) và % B/C (greige_bc_rate_grey,
greige_bc_rate_other, finished_bc_rate_grey, finished_bc_rate_other) được thay bằng 2 bảng dưới đây. Bộ tham số lưu
trước 2026-11-25 được đọc thành bảng tương ứng với đúng số cũ.

**4.6.1 Bảng discount theo sản lượng (thêm 2026-11-25)**, mỗi dòng:

| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| department | list: Dệt / Nhuộm HCM / Nhuộm TCDN | Yes | | Ngành | Dệt |
| condition | list: Đại trà / Thí nghiệm / Nhuộm / Partial | Yes | Dệt, HCM: Đại trà / Thí nghiệm; TCDN: Đại trà / Nhuộm / Partial | Loại đơn / điều kiện áp dụng | Đại trà |
| quantity_unit | list: m mộc / kg TP / m TP | Yes | Dệt: m mộc; HCM: kg TP; TCDN: m TP | Đơn vị sản lượng | m mộc |
| from_qty | decimal | No | ≥ 0; trống = không giới hạn dưới | Từ | 5000 |
| from_inclusive | yes-no | Yes | | Có tính đúng mốc "Từ" không (≥ hay >) | Yes |
| to_qty | decimal | No | > from_qty; trống = không giới hạn trên | Đến | 10000 |
| to_inclusive | yes-no | Yes | | Có tính đúng mốc "Đến" không (≤ hay <) | No |
| factor | decimal | Yes | > 0 | Hệ số | 1.05 |
| applies_to | text (chỉ xem) | | theo ngành | Áp dụng cho: Dệt -> Mắc Hồ, Mắc phân băng, Cone, Dệt, Kiểm; HCM -> Hóa chất thuốc nhuộm và Tiền lương; TCDN -> mọi dòng nhuộm | |
| interpolate | yes-no | Yes | mặc định No | Chia đều giữa mốc (chỉ để đọc đúng bộ tham số cũ theo kiểu Excel); bộ mới luôn No | No |

Giá trị theo quy định công ty (bảng "Thống nhất giảm giá / phụ phí theo sản lượng đơn hàng", người dùng gửi 2026-11-25),
**theo bậc, không chia đều**. Sản lượng Dệt là số mét mộc cần (BR-18).
- **Dệt – Đại trà:**
  - 1 < SL < 5.000 -> 1,1;
  - 5.000 ≤ SL < 10.000 -> 1,05;
  - 10.000 ≤ SL ≤ 20.000 -> 1;
  - 20.000 < SL < 50.000 -> 0,95;
  - 50.000 ≤ SL < 100.000 -> 0,92;
  - SL ≥ 100.000 -> 0,9.
- **Dệt – Thí nghiệm:** mọi sản lượng -> 2.
- **Nhuộm HCM:**
  - Thí nghiệm -> 2;
  - Đại trà, kg TP < 250 -> 2;
  - Đại trà, từ 250 -> 1.
- **Nhuộm TCDN:**
  - m TP ≥ 50.000 -> 0,95 (mọi điều kiện, ưu tiên trước);
  - Nhuộm, ≤ 150 m -> 1,2;
  - Partial, ≤ 100 m -> 1,5;
  - còn lại -> 1.

**4.6.2 Bảng % B/C theo hình thức bán (thêm 2026-11-25)**, mỗi dòng:
- sale_form: Mộc / Vải Thành Phẩm / Vải Nhuộm;
- greige_bc_rate: % B/C mộc;
- finished_bc_rate: % B/C thành phẩm;
- giá trị: Mộc 4% / 0%; Vải Thành Phẩm 5% / 4%; Vải Nhuộm 5% / 4%.
- (thêm 2026-11-25, gia công) 2 dòng mới: **Gia công dệt** 4% / 0% và **Gia công nhuộm** 5% / 4%; SO sửa được. Bộ tham
  số đã lưu chưa có 2 dòng này: Gia công dệt lấy dòng Mộc, Gia công nhuộm lấy dòng Vải Nhuộm (không đổi dữ liệu đã lưu).

**Bộ tham số mới (2026-11-25):**
- App tạo sẵn 1 bộ tham số hiệu lực **25/11/2026**: lấy mọi giá trị của bộ mới nhất trước đó, thay bảng discount Dệt
  bằng bảng bậc trên, và đặt yarn_waste_price = 0, bc_fabric_price = 0.
- Bộ ban đầu cài mới (seed) cũng có giá thanh lý = 0 nhưng giữ kiểu Excel cho bộ 01/01/2026.
- Không sửa bộ tham số cũ: phiếu có ngày tính giá trước 25/11/2026 giữ đúng cách tính cũ.

### 4.7 Hệ số theo mã hàng (Fabric factor)
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| tcfno | text | Yes | có trong 4.1 | Mã vải | ES17020213 |
| stage | list: Se / Mắc Hồ / Mắc / Cone / Dệt / Kiểm | Yes | | Công đoạn | Dệt |
| cost_item | list: Nhân công / Khấu hao / Điện / Vật tư / Nhiên liệu / Hóa chất / CPQL | Yes | | Khoản mục | Vật tư |
| multiplier | decimal | Yes | > 0, mặc định 1 | Hệ số nhân | 1.12 |
| addition | decimal | Yes | mặc định 0 | Cộng thêm (đ/đơn vị của công đoạn) | 231 |
| effective_from | date | Yes | | Hiệu lực từ | 2026-01-01 |
| active | yes-no | Yes | | Đang dùng | Yes |
| note | text | No | ≤ 300 | Ghi chú | |

Dữ liệu ban đầu: ES17020213 và ES17020413, mỗi mã 3 dòng:
- Mắc Hồ – Hóa chất ×1,5 + 0;
- Dệt – Nhân công ×1,25 + 0;
- Dệt – Vật tư ×1,12 + 231.

### 4.7a Hệ số theo khách hàng (thêm 2026-12-25, BR-224, BR-225)
Mỗi bảng hệ số của 1 khách:
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| customer | khách hàng 4.9 | Yes | đang dùng, chọn từ danh sách | Khách hàng; khách đổi tên thì bảng hệ số đi theo khách | CAIMEI |
| sale_forms | list, nhiều giá trị: Mộc / Vải Thành Phẩm / Gia công dệt | Yes | ≥ 1, mặc định Gia công dệt | Hình thức bán được áp dụng | Gia công dệt |
| effective_from | date | Yes | duy nhất trong các bảng đang dùng của khách | Hiệu lực từ | 2027-01-01 |
| lines | các dòng dưới đây | Yes | 1..42 dòng | Các hệ số | |
| active | yes-no | Yes | mặc định Yes | Đang dùng | Yes |
| note | text | No | ≤ 300 | Ghi chú | |

Mỗi dòng hệ số:
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| stage | list như 4.7 | Yes | | Công đoạn ("Mắc" = Mắc phân băng) | Mắc Hồ |
| cost_item | list như 4.7 | Yes | mỗi cặp công đoạn + khoản mục 1 dòng | Khoản mục | Hóa chất |
| multiplier | decimal | Yes | > 0, mặc định 1 | Hệ số nhân | 1,5 |
| addition | decimal | Yes | mặc định 0 | Cộng thêm (đ/đơn vị của công đoạn) | 250 |
| size_materials | text | No | tên nguyên liệu hồ có trong 4.5.4, cách nhau dấu phẩy; chỉ với Mắc Hồ | Chỉ áp dụng khi hồ một trong các nguyên liệu này; trống = mọi nguyên liệu | Cotton/OE, PE, VISCO |
| max_ends | số nguyên | No | > 0; chỉ với Mắc Hồ | Chỉ áp dụng khi tổng canh nhỏ hơn số này; trống = mọi tổng canh | 5000 |

Không có dữ liệu ban đầu: SO tự nhập. Bảng của Caimei theo yêu cầu 2026-12-25: Mắc – Điện ×20, Nhân công ×5; Mắc Hồ – Điện
×20, Nhân công ×5, Hóa chất ×1,5 (hồ Cotton/OE, PE, VISCO và tổng canh < 5.000); Dệt – Điện ×1,1, Nhân công ×2; Kiểm – Điện
×1,2, Nhân công ×2, Vật tư ×1 + 250.

### 4.8 Ngày lễ (Holiday)
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| date | date | Yes | duy nhất | Ngày nghỉ lễ | 2026-09-02 |
| name | text | Yes | ≤ 100 | Tên ngày lễ | Quốc khánh |

### 4.9 Khách hàng (Customer)
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| customer_code | text | Yes | 2-8 ký tự, chữ in hoa và số, duy nhất (BR-50) | Mã khách hàng, dùng trong số costsheet | ICHI |
| name | text | Yes | 2-200 ký tự, duy nhất (so sánh không dấu, không phân biệt hoa thường, bỏ khoảng trắng thừa) | Tên khách hàng | Ichimura Sangyo |
| team | list: FS1 / FS2 / Chung | Yes | | Team phụ trách | FS1 |
| created_by, created_at | text, datetime | Yes | | Người tạo | sales05 |
| active | yes-no | Yes | | Đang dùng | Yes |

### 4.10 Người dùng và vai trò
Không lưu riêng trong ứng dụng. Lấy từ tài khoản đăng nhập:
- tên đăng nhập, tên hiển thị (họ tên);
- các vai trò quản trị viên cấp cho ứng dụng này (BR-51); team: FS1, FS2, Dệt (vai trò `DET`, thêm 2026-12-14, BR-188). Vai trò thêm `KIEM_GCN` = "Kiêm gia công nhuộm" (thêm 2026-12-24 (b), BR-222), không phải team.

Mỗi costsheet lưu lại tên đăng nhập, họ tên và team của người lập tại thời điểm tạo.

### 4.11 Costsheet – đầu phiếu (Costsheet)
Mỗi phiên bản là một bản ghi; các phiên bản chung `costsheet_no`.

| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| costsheet_no | text | Yes | tự sinh `CS-<mã KH>-YYYY-NNNNN` (BR-41) | Số costsheet | CS-ICHI-2026-00125 |
| version | integer | Yes | ≥ 1 | Phiên bản | 2 |
| status | list: Nháp / Chờ duyệt / Trả lại / Đã duyệt / Đã chốt đơn / Hủy / Đã thay thế | Yes | BR-30..BR-38 | Trạng thái | Đã duyệt |
| copied_from | text | No | | Số costsheet + phiên bản nguồn khi sao chép | CS-2026-00098 v1 |
| dye_plant | list: HCM / TCDN | Yes | | Nhà máy nhuộm | TCDN |
| customer_name | text | Yes | có trong 4.9 | Khách hàng | Ichimura Sangyo |
| market | list: Xuất Khẩu / Nội Địa | Yes | | Thị trường | Xuất Khẩu |
| order_type | list: Thí Nghiệm / Sản Xuất / Dự Trữ / Gia Công | Yes | | Loại đơn hàng | Sản Xuất |
| oc_no | text | No | BR-40 | Số OC (Main hoặc Summary) | KDV10-SX-EX-0826-7809.1 |
| style | text | No | ≤ 100 | Style | BANVAI-0221 |
| sale_form | list: Mộc / Vải Thành Phẩm / Vải Nhuộm / Gia công dệt / Gia công nhuộm | Yes | (sửa 2026-11-25: thêm Gia công dệt, Gia công nhuộm; phiếu đã lưu giữ giá trị cũ) | Hình thức bán | Vải Thành Phẩm |
| greige_buy_price | decimal | Có khi Vải Nhuộm | > 0 | Giá vải mộc mua ngoài (đ/m) dùng để tính; = greige_buy_input × exchange_rate khi USD (BR-175) (sửa 2026-12-09: trước đây chỉ nhập đ/m) | 21000 |
| greige_buy_currency | list: VND / USD | Có khi Vải Nhuộm | | Đơn vị nhập giá mộc mua ngoài (thêm 2026-12-09, BR-175); phiếu đã lưu trước đây = VND | VND |
| greige_buy_input | decimal | Có khi Vải Nhuộm | > 0 | Giá mộc mua ngoài Sales nhập (VND/m hoặc USD/m) (thêm 2026-12-09, BR-175); phiếu đã lưu trước đây = greige_buy_price | 0.8 |
| delivery_date | date | No | | Ngày giao hàng | 2026-09-15 |
| sales_username, sales_name | text | Yes | người đăng nhập có vai trò SALES, TRUONG_TEAM hoặc SO (sửa 2026-11-23: thêm SO) | Người lập | khue.dt, Doãn Thị Khuê |
| team | list: FS1 / FS2 / DET / SO / GCN | Yes | lấy từ vai trò team của người lập lúc tạo (BR-51); người lập chỉ có vai trò SO (không có FS1 / FS2) -> "SO" (sửa 2026-11-23: thêm giá trị SO; sửa 2026-12-14: thêm DET = team Dệt, hiện trên màn hình là "Dệt", BR-188; phiếu đã lưu giữ team cũ); sửa 2026-12-22 (c): GCN = team Gia công nhuộm, chỉ có ở phiếu gia công nhuộm 4.21, BR-209) | Team | FS1 |
| costing_date | date | Yes | mặc định hôm nay | Ngày tính giá | 2026-08-07 |
| tcfno | text | Yes | có trong 4.1 (BR-03) | Mã vải | EF35320026 |
| order_meters | decimal | Yes | > 0 | Số lượng đặt (m TP) | 10000 |
| exchange_rate | decimal | Yes | tra theo BR-61 | Tỷ giá dùng | 26790 |
| norm_set_code | text | Yes | BR-62 | Bộ định mức dùng | DM-20260101-01 |
| parameter_set_date | date | Yes | BR-62 | Bộ tham số dùng | 2026-01-01 |
| fabric_snapshot | dữ liệu | Yes | | Bản chụp thông số 4.1 + 4.2 lúc tính | |
| fabric_overridden | yes-no | Yes | chỉ Yes được khi mã vải nguồn "Nhập tay" (BR-47) | Sales đã sửa thông số vải trên phiếu | No |
| fabric_source | list: WFX / Peace / Nhập tay | Yes | BR-231..BR-233 | (thêm 2026-12-30) Nguồn thông số vải phiếu đang dùng; phiếu đã lưu trước đó = nguồn trong bản chụp của phiếu | Peace |
| fabric_source_note | text | No | app tự ghi | (thêm 2026-12-30) Lý do không dùng WFX | WFX thiếu g/m thành phẩm, mật độ ngang thành phẩm |
| shrinkage_exception | list: Không / Mộc khách đã ổn định / Có pre-setting | Yes | mặc định Không | Lý do ngoại lệ độ co | Không |
| shrinkage_reason | text | Có khi BR-14 cảnh báo | ≤ 300 | Lý do độ co thấp / bằng 0 | Mộc khách gửi đã ổn định |
| price_type | list: FOB / CIF / EXW / CPT / CIP / FCA | Yes | | Loại giá | CIF |
| note | text | No | ≤ 1000 | Ghi chú | |
| return_reason, cancel_reason | text | Theo BR-33, BR-36 | ≤ 500 | Lý do trả lại / hủy | |
| approved_by, approved_at | text, datetime | No | | Người, lúc duyệt | |
| created_by, created_at, updated_at | | Yes | | | |

### 4.12 Dòng sợi (Costsheet yarn line)
Tối đa 9 dòng WARP + 9 dòng WEFT, tự lấy từ 4.2 theo mã vải.

| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| direction, seq | list, integer | Yes | | Hướng, thứ tự | WARP, 1 |
| yarn_name | text | Yes | | Tên sợi gốc (raw_yarn_name) | DTY 75D/72F/1 SIM FD |
| twist_tpm | text | No | | Độ săn | 400T/M |
| ratio | decimal | Yes | tính BR-05 | Tỷ lệ sợi trong vải (0..1) | 0.4877 |
| price_currency | list: USD / VND | Yes | | Đơn vị nhập giá | USD |
| price_input | decimal | Yes | > 0 khi ratio > 0 | Giá sales nhập (USD/kg hoặc đ/kg) | 3.95 |
| price_vnd | decimal | Yes | = price_input × tỷ giá nếu USD | Giá sợi đ/kg | 105820.5 |
| price_entered_on | date | Yes | | Ngày nhập / xác nhận giá (BR-44) | 2026-08-07 |
| waste_rate | decimal | Yes | 0 ≤ x < 1 | Tỷ lệ sợi cặn | 0.02 |
| tax_rate | decimal | Yes, mặc định 0 | 0 ≤ x < 1 (BR-160) | Thuế (%) của sợi: thuế nhập khẩu (đơn KDND), thuế chống bán phá giá… Sales tự nhập; trống = 0. Dòng sợi đã lưu trước 2026-12-08 = 0 (thêm 2026-12-08) | 0.05 |
| is_twisted | yes-no | Yes | gợi ý BR-06 | Tick Se | No |
| is_sized | yes-no | Yes | gợi ý BR-07..BR-09 | Tick Hồ (chỉ sợi dọc) | Yes |
| size_suggest_reason | text | No | | Lý do app gợi ý Hồ | Tên vải có "HO" |

### 4.13 Dòng Se (Costsheet twist line)
Tối đa 9 dòng Se dọc + 9 dòng Se ngang (Excel dòng 51-68).

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| direction | list: Dọc / Ngang | Yes | | Dọc |
| fiber_system | list: Filament / Spun | Yes | Hệ sợi; app gợi ý sẵn theo chi số (BR-83), sales chọn lại được nếu sai (sửa 2026-11-23) | Filament |
| count | text | Yes | Chi số, app gợi ý sẵn (BR-86), sales gõ lại tự do, dạng theo BR-81 (sửa 2026-11-23: trước đây chỉ chọn trong 4.5.6) | 75D + CB |
| converted_count | decimal | Yes (tính) | Chi số chuyển đổi do app tính (BR-81), lưu để tính, **không hiển thị** (giống file Excel) (thêm 2026-11-23) | 95 |
| twist | integer | Yes | Độ săn T/M, app gợi ý sẵn (BR-86), sales gõ lại 50-3.000 (BR-82) (sửa 2026-11-23) | 400 |
| quantity_kg | decimal | Yes | > 0, SL yêu cầu (kg); app gợi ý sẵn (BR-86) | 14.02 |

Chi số cone 1, 2 (4.14) cũng gõ tự do theo BR-81, không hiển thị chi số chuyển đổi (sửa 2026-11-23). (sửa
2026-11-26: chi số cone nay nằm trong bảng cone 4.14a, vẫn gõ tự do theo BR-81.)

### 4.14 Ngành Dệt – lựa chọn và gia công (Costsheet weaving input)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| size_material | list (4.5.4 nguyên liệu hồ) | Có khi có Hồ | Nguyên liệu hồ | DTY |
| warping_band | list: Có / Không | Có khi không có nguyên liệu hồ | Mắc phân băng | Không |
| cone_count_1, cone_count_2 | text (chi số) | No | (bỏ từ 2026-11-26, thay bằng bảng cone 4.14a; số đã lưu được chuyển thành dòng cone) Chi số sợi cone 1, 2; cone 1 điền sẵn theo BR-87 (sửa 2026-11-23) | 150D |
| cone_qty_1, cone_qty_2 | decimal kg | No | (bỏ từ 2026-11-26, thay bằng bảng cone 4.14a) Số lượng cone; cone 1 điền sẵn theo BR-87, hiện ngay trong ô (sửa 2026-11-23: trước đây để trống = tổng Se ngang nhưng không hiện số) | 930 |
| twist_outsourcing_price | decimal đ/kg | No | Gia công Se | 0 |
| twist_outsourcing_qty | decimal kg | No | SL gia công Se | 0 |
| size_outsourcing_price | decimal đ/m | No | Gia công Hồ | 0 |
| weaving_outsourcing_price | decimal đ/m | No | Gia công Dệt | 0 |
| other_outsourcing_price | decimal đ/m | No | Chi phí gia công khác | 0 |

### 4.14a Dòng cone (Costsheet cone line) (thêm 2026-11-26)
Mỗi dòng là 1 cone (1 lần đánh ống sợi ngang). Không giới hạn số dòng (tối đa 18, bằng số dòng Se ngang × 2).

| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| count | text (chi số) | Có khi SL > 0 | Dạng theo BR-81 | Chi số cone; app gợi ý sẵn (BR-100), sales gõ lại tự do | 150D + 30D |
| quantity_kg | decimal kg | Yes | ≥ 0 | SL cone; app gợi ý sẵn = tổng SL các dòng Se ngang gộp vào cone (BR-100) | 76.51 |
| members | text | No (chỉ xem) | | Các dòng Se ngang gộp vào cone, app ghi khi gợi ý; dòng sales thêm thì trống | 150D (400 T/M) + 30D (400 T/M) |
| suggested | yes-no | Yes | | Dòng do app gợi ý (Yes) hay sales đã sửa / tự thêm (No) | Yes |

Costsheet lưu trước 2026-11-26: cone 1 / cone 2 có số (chi số hoặc SL) thành 1 dòng cone mỗi cone, giữ nguyên chi số và
SL; dòng có ô còn là gợi ý BR-87 thì suggested = Yes, còn lại = No. Cone trống không tạo dòng.
Danh sách các dòng gợi ý sales đã xóa được nhớ để không tạo lại (giống dòng Se, BR-86).

### 4.15 Nhuộm HCM – lựa chọn (Costsheet HCM dyeing input)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| dye_material | list: Cotton thường / TC/CVC/TR thường / PE thường / Sọc màu / Melange | Có khi không phải Mộc | Nguyên liệu nhuộm | TC/CVC/TR thường |
| color_level | list: Trắng / Nhạt / Trung bình / Đậm / Đặc biệt / Blended | Có khi không phải Mộc | Cấp màu | Đậm |
| blend_ratios | 5 decimal (Trắng, Nhạt, Trung bình, Đậm, Đặc biệt) | Có khi Blended | Tỷ trọng, tổng = 100% | 0/0/50/50/0 |
| width_type | list: 1 / 2 / 3 | Yes, mặc định 1 | Khổ đơn / đôi / ba | 1 |
| dye_loss_rate | decimal | Có khi có nhuộm tiêu chuẩn | Tiêu hao quy trình nhuộm (%) | 0.024 |
| special_stages | tối đa 7 dòng: tên (4.5.8) | No | Công đoạn đặc biệt | COMPACT |
| special_features | tối đa 6 dòng: tên (4.5.9) | No | Tính năng đặc biệt | CHONG TIA CUC TIM |
| special_costs | tối đa 2 dòng: tên + đ/kg | No | Chi phí đặc biệt (chưa có trong quy định) | |
| extra_cost_name + 7 khoản mục đ/kg | text + decimal | No | Chi phí phát sinh do ngành báo giá (báo giá riêng) | |
| extra_cost_reason | text | Có khi sales sửa số so với giá ngành báo | | |
| outsourcing_lines | tối đa 2 dòng: tên + đ/kg | No | Gia công | |

### 4.16 Nhuộm TCDN – lựa chọn (Costsheet TCDN dyeing input)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| dye_material | list: Khăn / Nylon / Cotton/Nylon / Poly / Cotton/Poly / Yarn dyed | Có khi không phải Mộc | Nguyên liệu nhuộm | Poly |
| color_level | list: White / Light / Medium / Dark / Special / All / Blended | Có khi không phải Mộc | Cấp màu | White |
| blend_ratios | 5 decimal (White, Light, Medium, Dark, Special) | Có khi Blended | Tổng = 100% | |
| special_dye | list: Phẩm nhuộm AK / Cation Dye | No | Phẩm nhuộm đặc biệt | |
| special_dye_chemical_price | decimal | Có khi chọn phẩm nhuộm đặc biệt | Giá hóa chất thuốc nhuộm (đ/m cho vải 250 g/m) | |
| wr_chemical | list: W/R (C6) / D.W/R / NON-PFC (C0) / BONGDING (W/R;DW/R) / BONGDING (NON-PFC) | No | Hóa chất WR | |
| extra_stages | tối đa 13 dòng: tên công đoạn — chỉ chọn các công đoạn có dòng riêng trong 4.5.10 (không phải dòng "Nhuộm tiêu chuẩn-…"), tức 28 công đoạn như file Excel (CPB có 4 dòng theo nguyên liệu, tính là 1) (sửa 2026-11-23: trước đây danh sách gộp cả tên ở 4.5.12 như Suse 1, Ageing room, Kuster, Dyeing, Dry không có định mức) + giá hóa chất đ/m (bắt buộc với Coating, Santa, Bonding, Soaping) | No | Công đoạn ngoài quy trình tiêu chuẩn; công đoạn lặp lại = thêm dòng | Soaping / 362 |
| special_features | tối đa 6 dòng: tên + giá hóa chất đ/m | No | Tính năng đặc biệt (chưa có giá = "liên hệ TCDN") | |
| quote_code (mỗi dòng extra_stages Coating / Santa / Bonding và mỗi dòng special_features) (thêm 2026-12-03) | text | No | Mã dòng giá đã chọn (4.33, BR-142); trống = Sales gõ tay như trước. Dòng đã lưu trước 2026-12-03: trống | CT-390 |
| quote_price, quote_date (thêm 2026-12-03) | decimal, date | Có khi có quote_code | Giá đ/m và ngày cập nhật của dòng giá lúc chọn (giữ nguyên dù báo giá đổi sau đó) | 8.724; 18/10/2024 |
| quote_change_reason (thêm 2026-12-03) | text | Có khi giá hóa chất khác quote_price | ≥ 5 ký tự, ≤ 300 | Lý do Sales sửa giá app đã điền | Khách chịu 1 lớp keo |
| item_quote_no (thêm 2026-12-03) | text | No | Số báo giá từng mặt hàng đã chọn cho chi phí phát sinh (4.34, BR-143); trống = Sales gõ tay. Dòng đã lưu: trống | BGMH-2026-00001 |
| quote_request_nos (thêm 2026-12-03) | danh sách text | No | Các yêu cầu báo giá (4.35) gửi từ phiếu này | YCBG-2026-00003 |
| extra_cost_type | list: Nhuộm / Partial | Có khi có chi phí phát sinh | Loại quy trình | |
| extra_cost_loss_rate | decimal | Có khi có chi phí phát sinh | Tiêu hao quy trình nhuộm | |
| extra_cost_name + 7 khoản mục đ/m | | No | Chi phí phát sinh do ngành báo giá | |
| extra_cost_reason | text | Có khi sales sửa số so với giá ngành báo | | |
| outsourcing_lines | tối đa 2 dòng: tên + đ/m + tiêu hao % | No | Gia công ngoài | |
| (chỉ xem) quy trình chuẩn | text, không lưu riêng | - | Chuỗi công đoạn của quy trình nhuộm tiêu chuẩn theo nguyên liệu nhuộm, lấy từ bộ định mức của phiếu (BR-105) (thêm 2026-11-30) | Chuẩn Bị-CPB-Ageing room 1-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói |

### 4.17 Giá bán (Costsheet price)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| sell_price_currency | list: USD / VND | Yes | | USD |
| sell_price_input | decimal | Yes, > 0 | Giá bán chưa VAT (USD/m hoặc đ/m) | 2.26 |
| cogs_extra_lines | tối đa 10 dòng: tên + đ/m + ghi chú | No | Chi phí phát sinh vào giá vốn (ví dụ Chi phí test vải) | Chi phí test vải / 300 |
| commission | decimal đ/m | Yes, ≥ 0, mặc định 0 | Commission | 0 |
| freight_insurance | decimal đ/m | Theo BR-29 | F&I hoặc phí vận chuyển | 0 |
| interest_cost | decimal đ/m | Yes, ≥ 0, mặc định 0 | Lãi vay đơn hàng trả chậm | 0 |
| ship_date | date | No | Ngày shipment | |

### 4.18 Tham số đã sửa trên costsheet (Parameter override)
| Field | Type | Description | Example |
|---|---|---|---|
| parameter | text | Tên tham số ở 4.6 | sa_rate |
| default_value | decimal | Giá trị của bộ tham số | 0.1009 |
| used_value | decimal | Giá trị sales dùng | 0.09 |

### 4.19 Lịch sử (Costsheet history)
| Field | Type | Description | Example |
|---|---|---|---|
| costsheet_no, version | | | CS-2026-00125, 2 |
| action | list: Tạo / Lưu / Gửi duyệt / Duyệt / Duyệt tự động / Trả lại / Tạo phiên bản mới / Chốt đơn / Sửa OC / Hủy / Sao chép / Rút lại (thêm 2026-11-30, UC-49) | | Duyệt |
| by, at | text, datetime | | truong.fs1, 2026-08-08 10:02 |
| comment | text | Lý do / ghi chú | |

### 4.19a Xác nhận duyệt GP dưới ngưỡng (thêm 2026-12-24, BR-221)
Lưu cùng costsheet (4.11) và cùng phiếu gia công nhuộm (4.21), chỉ có ở phiếu duyệt qua bảng cảnh báo BR-220. Phiếu đã
duyệt trước 2026-12-24 và phiếu duyệt khi GP đạt ngưỡng: để trống.
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| confirmed_by, confirmed_by_name, confirmed_at | text, text, datetime | Yes | tự ghi | Người và lúc bấm "Xác nhận duyệt" | truong.fs1, 2026-12-24 10:02 |
| gp_pct | decimal | Yes | chỉ đọc | GP% của phiếu lúc xác nhận | 12,50% |
| gp_threshold | decimal | Yes | chỉ đọc | Ngưỡng GP% của phiếu lúc xác nhận | 15% |
| reason | text | No | ≤ 500 ký tự | Lý do người duyệt ghi | Khách chiến lược, đơn mở màu |

### 4.20 Kết quả tính (lưu cùng mỗi phiên bản, chỉ đọc)
Các trường tính ra ở BR-10..BR-29, lưu lại để costsheet cũ giữ nguyên số:
- lượng mộc, kg mộc, kg TP, hệ số số lượng, độ co, tiêu hao nhuộm;
- tiền sợi (gồm thuế); tiền thuế từng dòng sợi và tổng tiền thuế sợi (thêm 2026-12-08, BR-160); chi phí ngành Dệt;
  chi phí Nhuộm; thanh lý B/C và số mét B/C bán được (sửa 2026-12-08, BR-27);
- tổng chi phí, đơn giá (đ/m, USD/m);
- giá vốn, GP, GP%, S&A, OP, OP%, giá có VAT;
- bảng chi phí theo khoản mục (Se, Dệt, Nhuộm, đ/m);
- danh sách cảnh báo.

### 4.21 Phiếu gia công nhuộm – đầu phiếu (Dyeing job order) (thêm 2026-11-25)
Một phiếu = 1 hợp đồng / 1 lần trình, gồm nhiều dòng mã hàng (4.22). Nguồn: file "Forrmat NGC Nhuộm TCDN.xlsm".
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| job_no | text | Yes | tự sinh BR-96 | Số phiếu gia công | GC-SONE-2026-00001 |
| contract_no | text | No | ≤ 60 | Số hợp đồng | TCG2024-SONE |
| customer_name | text | Yes | có trong 4.9 | Khách hàng | S-ONE |
| dye_plant | list: HCM / TCDN | Yes | mặc định **TCDN** | Đơn vị gia công | TCDN |
| costing_date | date | Yes | | Ngày tính giá (lấy tỷ giá, bộ định mức, bộ tham số theo ngày này: BR-61, BR-62) | 2026-11-25 |
| exchange_rate | decimal | Yes | > 0 | Tỷ giá (lấy theo BR-61, chỉ đọc) | 26290 |
| note | text | No | ≤ 1000 | Ghi chú | |
| status, sales_username, team, approver, return_reason, cancel_reason | như 4.11 | | | Trạng thái, người lập, team, người duyệt, lý do | Nháp |
| result | chỉ đọc | | | Kết quả tính 4.23, lưu cùng phiếu (giữ số cũ như BR-39) | |

### 4.22 Dòng mã hàng gia công nhuộm (Dyeing job line) (thêm 2026-11-25)
Tối đa 30 dòng / phiếu. Mỗi dòng = 1 mã hàng / 1 OC. (sửa 2026-11-25: file NGC ghi "Số PO", app ghi "Số OC")
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| finished_bc_rate | decimal | Yes | 0 ≤ x < 1, mặc định **0%** | % thành phẩm B, C | 0% |
| item_code | text | Yes | ≤ 40, gõ tự do (chữ, số, dấu - . / khoảng trắng); không cần có trong 4.1 | Mã hàng (mã vải) do sales điền | DVDP-SAFM001-PA |
| style | text | No | ≤ 100 | Tên vải (Item) / Style | DVDP-SAFM001-PA |
| oc_no | text | No | ≤ 40 | Số OC (cột "Số PO" của file NGC) | KDV20-GC-EX-0926-8643 |
| odno | text | No | ≤ 40 | ODNO | 2608-7041 |
| g_per_m | decimal | Yes | > 0 | Trọng lượng g/m (thành phẩm) | 245 |
| g_per_m2 | decimal | Yes | > 0 | Trọng lượng g/m2 (chọn nhóm WR ≤ 150 / > 150) | 167 |
| shrinkage | decimal | Yes | 0 ≤ x < 1 | Độ co do sales gõ | 1% |
| quantity_m | decimal | Yes | > 0 | Số lượng (m) | 7404 |
| job_price_vnd | decimal | Yes | > 0 | Đơn giá nhận gia công (đ/m) | 7905,40 |
| tcdn_dyeing | như 4.16 (nguyên liệu, cấp màu, tỷ trọng, phẩm nhuộm đặc biệt + giá, WR, công đoạn ngoài quy trình + giá hóa chất, tính năng đặc biệt) | Khi TCDN | | Lựa chọn nhuộm TCDN | Poly; Chuẩn Bị, Coating 1861, Cire, Kiểm Trung Gian, Kiểm Hàng-Đóng Gói; UPF50+ 868 |
| stage repeat_count | integer | No | 0..9 | Số lần xử lý thêm của từng công đoạn ngoài quy trình (TCDN) | Coating 1 |
| hcm_dyeing | như 4.15 | Khi HCM | | Lựa chọn nhuộm HCM | |
| quoted_items | 7 khoản mục đ/m (Hóa chất, Nhân công, Khấu hao, Điện, Nhiên liệu, Vật tư, CPQL) | No | ≥ 0 | "Báo giá riêng từng mặt hàng": có tổng > 0 thì thay toàn bộ phần tự tính | |
| quote_code, quote_price, quote_date, quote_change_reason, item_quote_no (thêm 2026-12-03) | như 4.16 | No | | Dòng TCDN chọn được giá hóa chất (BR-142) và báo giá từng mặt hàng cho "Báo giá riêng từng mặt hàng" (BR-143); dòng đã lưu: trống | CT-390; BGMH-2026-00001 |

### 4.23 Kết quả phiếu gia công nhuộm (chỉ đọc, lưu cùng phiếu)
- Mỗi dòng: các dòng chi phí (công đoạn / tính năng, 7 khoản mục), hệ số chiết khấu / phụ phí, Tổng định mức (đ/m), Tổng định
  mức – TP (đ/m), Thành tiền chi phí, Thành tiền giá gia công, GP, %GP, cảnh báo.
- Tổng phiếu: Tổng số lượng, Tổng chi phí, Tổng giá gia công, GP, %GP; cờ "%GP dưới ngưỡng".

### 4.24 Hệ số vận hành công đoạn TCDN (Op. Rate to costing) (thêm 2026-11-25)
Bảng trong bộ tham số (4.6), SO sửa trên Màn hình 5, có ngày hiệu lực theo bộ tham số. Công đoạn không có trong bảng
= 1. Giá trị ban đầu (theo file NGC): In Truyền Nhiệt 0,3; Santa 0,4; Bonding 0,3; Raising 0,3; Brush 0,3; Buffing 0,3;
Shearing 0,3; Coating 0,6; Cire 0,7; Heavy Cire 0,7; Kiểm Trung Gian 1; Peach 0,3. Bộ tham số đã lưu chưa có bảng này
thì dùng giá trị ban đầu. Chỉ dùng cho phiếu gia công nhuộm (BR-93); costsheet thường không đổi.

### 4.25 Quy trình ngành theo mã hàng / OC (Dyeing process reference) (thêm 2026-11-30)
Mỗi dòng của file F-10, lưu theo lần tải (4.26); app chỉ dùng lần tải mới nhất, các lần cũ giữ lại để tra. (sửa 2026-12-02: Process reference của TCDN = lần tải F-10 mới nhất + các dòng có mã hàng và quy trình của các file OC ngành Nhuộm TCDN (F-11, 4.29), xem BR-107; bảng này không đổi)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| upload_id | id lần tải (4.26) | Có | | |
| sheet | text | Có | Tên sheet | GC+VẢI 2026 |
| process_date | ngày giờ | No | Cột "Ngày" | 03/01/2026 07:45 |
| buyer | text | No | Khách hàng | CÔNG TY TNHH HATENKO VIỆT NAM |
| oc_no | text | No | OCNo | KDV20-SX-LO-1225-6999.1 |
| job_order_no | text | No | JobOrderNo | 2512-1040 |
| article | text | Có | ArticleName (mã hàng) | EF33290225 |
| color | text | No | Màu | #DARK BROWN |
| color_level | text | No | Cấp màu (Blended, Middle, Dark…) | Blended |
| process | text | Có | Proces – chuỗi công đoạn tiếng Anh, ngăn cách " - " | Pretreatment - CPB - Ageing - Suse - … |


### 4.26 Lần tải quy trình ngành (Process reference upload) (thêm 2026-11-30)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| file_name | text | Có | Tên file | KHĂN -VẢI-GC 2026.xlsx |
| uploaded_by / uploaded_at | người, ngày giờ | Có | | xuanttt, 30/11/2026 |
| row_count / skipped_count | số | Có | Số dòng lưu / bỏ qua | 2740 / 0 |
| article_count | số | Có | Số mã hàng khác nhau | 283 |

### 4.27 Kết quả kiểm của ngành (Department review) (thêm 2026-12-02)
Mỗi bản ghi = 1 ngành kiểm 1 phiếu (costsheet: 1 phiên bản; phiếu gia công nhuộm: 1 dòng mã hàng / OC). Lưu mọi lần kiểm
(lịch sử); bản mới nhất của phiếu / dòng là kết quả đang dùng.
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| department | list: Nhuộm HCM / Nhuộm TCDN | Có | Ngành kiểm (BR-110) | Nhuộm TCDN |
| doc_type | list: Costsheet / Phiếu gia công | Có | Loại phiếu | Costsheet |
| doc_no, version, line_no | text, số, số | Có (line_no chỉ phiếu gia công) | Phiếu được kiểm | CS-ASTY-2026-00012, 1 |
| oc_no | text | No | Số OC lúc kiểm | KDV20-SX-LO-0326-2338.3 |
| result | list: Đã duyệt / Từ chối | Có | Kết quả | Từ chối |
| reason | text | Có khi Từ chối | ≥ 5 ký tự, ≤ 500 | Thiếu công đoạn Coating |
| gaps | danh sách chữ | No | Các chỗ lệch app tìm thấy lúc kiểm (BR-112) | Thiếu: Coating |
| source | list: Danh sách / Tìm OC / File OC | Có | Ngành kiểm từ đâu | File OC |
| submitted_at | ngày giờ | Có | Lúc gửi duyệt gần nhất của phiếu khi ngành kiểm (BR-111) | 02/12/2026 09:10 |
| reviewed_by, reviewed_at | người, ngày giờ | Có | | tcdn01, 02/12/2026 10:00 |

Trạng thái ngành của phiếu (không lưu riêng, tính ra theo BR-111): **Chờ kiểm / Đã duyệt / Từ chối**.

### 4.28 Yêu cầu Sales (Department request) (thêm 2026-12-02)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| request_no | text | Có | Tự sinh `YC-<HCM/TCDN/DET>-YYYY-NNNNN` (sửa 2026-12-09: thêm DET cho Dệt HCM) | YC-TCDN-2026-00001 |
| department | list: Nhuộm HCM / Nhuộm TCDN / Dệt HCM | Có | Ngành yêu cầu (sửa 2026-12-09: thêm Dệt HCM, BR-172) | Nhuộm TCDN |
| kind | list: Tính giá cho OC / Nhập OC cho phiếu | Có | BR-115 | Tính giá cho OC |
| oc_no | text | Có khi "Tính giá cho OC" | OC ngành đang sản xuất (sửa 2026-12-21: yêu cầu "Nhập OC cho phiếu" gửi từ báo cáo doanh thu ghi luôn OC ngành đề nghị, BR-202) | KDV20-SX-LO-1225-7001.1 |
| item_code, buyer | text | No | Mã hàng, khách hàng (từ file OC hoặc ngành gõ) | EF33290225, HATENKO |
| doc_no, version | text, số | Có khi "Nhập OC cho phiếu" | Phiếu cần nhập OC | CS-ASTY-2026-00012, 1 |
| sales_username, sales_name | text | Có | Sales phải làm (gợi ý theo BR-118) | khue.dt |
| note | text | No | ≤ 500, lời nhắn của ngành | |
| status | list: Chờ Sales / Sales đã hoàn thiện / Đã đóng | Có | BR-115 | Chờ Sales |
| done_doc_no, done_at | text, ngày giờ | No | Phiếu làm hoàn thiện yêu cầu, lúc hoàn thiện | |
| created_by, created_at | người, ngày giờ | Có | | tcdn01 |

### 4.29 Lần tải file OC ngành (Department OC upload) (thêm 2026-12-02)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| department | list: Nhuộm HCM / Nhuộm TCDN | Có | | Nhuộm TCDN |
| file_name, uploaded_by, uploaded_at | | Có | | OC-1202.xlsx, tcdn01 |
| row_count, matched_count, unmatched_count | số | Có | Số dòng, số dòng ghép được / không ghép được phiếu (BR-114) | 40 / 36 / 4 |
| rows | các dòng F-11 | Có | OC, mã hàng, nguyên liệu, cấp màu, quy trình, ngày, buyer | |

### 4.30 Báo cáo doanh thu ngành theo tháng (Department revenue report) (thêm 2026-12-02)
Một báo cáo = 1 ngành × 1 tháng; tải file sản lượng mới thì tính lại (khi chưa chốt). Các dòng lưu cùng báo cáo.
(sửa 2026-12-21, BR-203: báo cáo Thực tế vẫn 1 cho mỗi ngành × tháng như trên; báo cáo Kế hoạch có nhiều bản, mỗi lần lưu
là 1 bản mới, không ghi đè, không xoá.)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| department | list: Nhuộm HCM / Nhuộm TCDN / Dệt HCM | Có | Ngành | Nhuộm TCDN |
| month, year | số | Có | Tháng báo cáo | 10, 2026 |
| file_name, uploaded_by, uploaded_at | | Có | File sản lượng F-13 đã tải | SL-T10.xlsx |
| exchange_rate | decimal | Có | Tỷ giá tháng đó (4.4) để đổi USD (BR-123) (sửa 2026-12-21, BR-200: nay là tỷ giá báo cáo ngành của năm báo cáo, 4.41) | 26080 / 24200 |
| status | list: Nháp / Đã chốt | Có | BR-124 | Nháp |
| report_type | list: Thực tế / Kế hoạch | Có | (thêm 2026-12-21, BR-203) Báo cáo đã lưu trước đó = Thực tế | Kế hoạch |
| plan_no | số | Khi Kế hoạch | (thêm 2026-12-21) Kế hoạch lần 1, 2… của ngành × tháng; mỗi lần lưu kế hoạch là 1 bản mới | 2 |
| saved_by, saved_at | người, ngày giờ | Có | (thêm 2026-12-21) Người / lúc lưu bản này; báo cáo cũ lấy người / lúc tải file | tcdn01 |
| BR-125 | **Duyệt giá ngành Dệt HCM** (thêm 2026-12-02, mở rộng BR-110..BR-118): vai trò `NGANH_DET_HCM` (SO làm thay được) kiểm costsheet có phần dệt (hình thức bán Mộc / Vải Thành Phẩm / Gia công dệt), mọi nhà máy nhuộm, trạng thái Chờ duyệt / Đã duyệt / Đã chốt đơn; phiếu gia công nhuộm không thuộc Dệt. Một phiếu Vải Thành Phẩm được ngành Dệt và ngành Nhuộm kiểm riêng, trên phiếu hiện trạng thái từng ngành. Mọi việc khác như ngành Nhuộm: Duyệt / Từ chối (phiếu Chờ duyệt -> Trả lại, BR-113), tìm OC, yêu cầu Sales (số `YC-DET-YYYY-NNNNN`), file OC, duyệt hàng loạt, xuất Excel; ngành Dệt xem (chỉ xem) costsheet có phần dệt (sửa 2026-12-14, BR-189: costsheet team Dệt không vào danh sách ngành Dệt kiểm; ngành Dệt vẫn xem được phiếu đó) | Bạn không có quyền kiểm phiếu của ngành Dệt HCM. |
| BR-126 | **Thông tin và chỗ lệch của ngành Dệt** (thêm 2026-12-02): hiện mã vải (khổ mộc, mật độ dọc / ngang mộc, g/m mộc, độ co mắc, "Sales đã sửa thông số vải" nếu có), sợi dọc / ngang (tên, tỷ lệ, Se, Hồ), dòng Se (hướng, hệ sợi, chi số, độ săn, kg), hồ, mắc phân băng, bảng cone, gia công Se / Hồ / Dệt / khác, số lượng đặt, hệ số số lượng, chi phí dệt đ/m (Se + Dệt). Chỗ lệch: (a) cột Quy trình của file OC ngành Dệt (ví dụ "Se - Mắc - Cone - Dệt - Kiểm") so có / không các bước Se (phiếu có dòng Se), Hồ (có sợi tick Hồ hoặc chọn nguyên liệu hồ), Cone (có dòng cone), Gia công (có giá gia công) -> "Thiếu: <bước>" / "Dư: <bước>"; (b) luôn so thông số vải trên phiếu với dữ liệu mã vải hiện tại (khổ mộc, mật độ dọc / ngang mộc, g/m mộc) -> "Thông số vải khác dữ liệu mã vải: <tên> phiếu <x>, mã vải <y>" (sửa 2026-12-30: so với dữ liệu mã vải của đúng nguồn phiếu đang dùng, BR-233) | - |
| locked_by, locked_at | người, ngày giờ | Khi chốt | | tcdn01 |
| lines | các dòng 4.30a | Có | | |

**4.30a Dòng báo cáo**: STT, Loại hàng (BR-121), Số OC, Mặt hàng, Quy trình, Nguyên liệu, Cấp màu, Khách hàng, Sản lượng (m),
Số kg, nguồn đơn giá (Phiếu `<số phiếu>` / File ngành / Không có), 8 khoản đ/m (Nhân công, Khấu hao, Điện, Vật tư, CPQL,
Hóa chất, Nhiên liệu, GC ngoài) + Tổng đ/m, 8 khoản thành tiền + Tổng doanh thu, Chênh lệch nhận gia công (GP), ghi chú.
(thêm 2026-12-21) Thêm: **Nhuộm?** (X / GC NGOÀI / 0, BR-199), **GC?** (full / công đoạn / trống, BR-199), **Chỗ lệch**
(BR-198), số phiếu và dòng phiếu gia công để duyệt (BR-197). Hai cột **Trạng thái phiếu** và **Ngành kiểm** không lưu cố
định: luôn hiện trạng thái hiện tại của phiếu (BR-197). Dòng đã lưu trước 2026-12-21 chưa có các cột mới: để trống cho tới
lần "Tính lại báo cáo" (báo cáo Nháp); báo cáo Đã chốt giữ nguyên số (BR-124), các cột mới để trống.
(thêm 2026-12-22 (d), ngành Dệt) Thêm: **ĐVT** (mét / kg, BR-214; dòng cũ = mét) và **Giá nhận GC** (đ/m hoặc đ/kg: giá nhận gia công của dòng hàng nhận gia công, BR-213; dòng cũ để trống). Dòng "NGC se" (BR-213) không có Số OC; Sản lượng của dòng đó là kg và 8 khoản đơn giá là đ/kg.

### 4.31 Costsheet tải từ file Excel (Costsheet Excel import) (thêm 2026-12-02)
Một bản ghi = 1 lần Sales tạo phiếu từ file tính giá Excel (F-15). Lưu riêng, không đổi bản ghi costsheet 4.11; phiếu tạo
ra là costsheet bình thường (Nháp v1). Phiếu tạo tay không có bản ghi này.

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| costsheet_id, costsheet_no, version | | Có | Phiếu được tạo | CS-ICHI-2026-00130, 1 |
| file_name | text | Có | Tên file Sales tải | EF2551 TEST ROLL- TCDN.xlsm |
| template | list: HCM / TCDN | Có | Mẫu file app nhận ra (BR-127) = nhà máy nhuộm của phiếu | TCDN |
| uploaded_by, uploaded_at | người, ngày giờ | Có | | sales1, 2026-12-02 14:05 |
| price_type | list (như 4.11) | Có | Loại giá Sales chọn lúc tải | FOB |
| po_no | text | Không | Ô "Số PO#" của file (cũng ghi vào Ghi chú của phiếu) | PO-12345 |
| excel_exchange_rate | decimal | Không | Tỷ giá trong file | 26080 |
| compare_rows | các dòng 4.31a | Có | Bảng so sánh lúc tạo phiếu (BR-130) | |
| anomalies | các dòng 4.31b | Không | Điểm bất thường lúc tạo phiếu (BR-131) | |

**4.31a Dòng so sánh**: Phần (Sợi + tiêu hao / Se / Dệt / Nhuộm / Giá vốn / Giá bán / GP %), Excel (đ/m), App (đ/m),
Chênh lệch (App − Excel), Chênh lệch %. Số Excel trống hoặc lỗi (#N/A…) -> ô Excel để trống, không tính chênh lệch.

**4.31b Điểm bất thường** (thêm 2026-12-02, sau khi chốt vòng 3): Nhóm (Se / Hồ / Bảng Se / Cone / Tỷ lệ sợi / Tỷ giá /
Tham số / Công đoạn nhuộm / Giá), Nội dung, Trong file, App dùng. Ví dụ: Hồ | Sợi BR1 30D/6F/1 (dọc) | Có | Không.

### 4.32 Bảng đơn giá hóa chất (Chemical price list) (thêm 2026-12-03)
Mỗi lần SO lưu file F-16 tạo 1 bảng mới có ngày hiệu lực; các bảng cũ giữ lại. Báo giá dùng bảng có hiệu lực ở ngày tính
(BR-132).
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| price_list_code | text | Yes | tự sinh `HC-YYYYMMDD-NN` | Mã bảng | HC-20261203-01 |
| effective_from | date | Yes | không trùng bảng khác | Ngày hiệu lực | 2026-12-01 |
| exchange_rate | decimal | Yes | > 0 | Tỷ giá dùng đổi giá USD (tỷ giá tháng của ngày hiệu lực, 4.4; SO sửa được) | 25.594 |
| file_name, note, uploaded_by, uploaded_at | | | | | Don gia HC T11.xlsx |
| rows | các dòng 4.32a | Yes | ≥ 1 dòng | | |
| blends | các dòng 4.32b | No | | Hóa chất pha | |

**4.32a Dòng hóa chất**: tên hóa chất (Material Name, khóa, so không phân biệt hoa thường, bỏ khoảng trắng thừa), tên ngắn
(Name Simply), đơn giá gốc (số > 0), **loại tiền** (VND / USD), đơn giá đ/kg (= đơn giá gốc, hoặc × tỷ giá khi USD),
đơn vị (KG / L …), nhà cung cấp, tháng.

**4.32b Hóa chất pha**: tên (ví dụ WP20) + các thành phần (tên hóa chất 4.32a, số phần). Đơn giá đ/kg = Σ (phần × đơn giá
thành phần) ÷ Σ phần. Ban đầu: WP20 = 200 phần ET-2000 + 1.074 phần Toluene (như ô DK2 trang Coating).

### 4.33 Báo giá hóa chất (Chemical quote line) (thêm 2026-12-03)
Mỗi bản ghi = 1 phiên bản của 1 mã dòng giá. Sửa dòng đã duyệt tạo phiên bản mới cùng mã (BR-137).
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| quote_code | text | Yes | `CT-` / `SA-` / `BD-` / `DB-` + 3 số trở lên, BR-137 | Mã dòng giá | CT-390 |
| kind | list: Coating / Santa / Bonding / Tính năng đặc biệt / Thuốc nhuộm đặc biệt (thêm 2026-12-03, BR-147: mã `TN-`, thêm mã hàng, màu, số bài thuốc, quy trình chuẩn, g/m tính) | Yes | | Loại | Coating |
| version | integer | Yes | từ 1 | Phiên bản | 1 |
| customer_name | text | No | có trong 4.9; trống = **Tất cả khách hàng** (BR-146) | Khách hàng | ILKWANG |
| tc_item | text | No | ≤ 60 | Tên hàng TC (mã vải) | EF15690111 |
| sy_item | text | Yes | ≤ 60 | Tên hàng SY | CM60/2 X CM16 PLAIN |
| treatment | text | Yes | ≤ 80 | Gia công (Coating / Santa / Bonding) hoặc Tính năng (Tính năng đặc biệt) | PU 2 TIME |
| process | text | No | ≤ 120 | Quy trình | WR-CT1-CR-BD-KH |
| stage | text | Có khi Tính năng đặc biệt | ≤ 40 | Công đoạn (Nhuộm / Tenter …) | Tenter |
| machine, speed, viscosity, note, note2 | text | No | ≤ 120 | Máy coating, tốc độ (m/phút), độ đặc, ghi chú | CT1; 45; 2500CPS |
| width_inch | decimal | Có khi Bonding | > 0, mặc định **60** | Khổ tính keo (inch) | 60 |
| glue_g_m2 | decimal | Có khi Bonding | > 0 | Gam keo / m2 | 12 |
| yards_per_100l | decimal | No (Santa) | > 0; trống = "Chưa đủ toa" (BR-135) | Số yard vải cho 100 lít | 1.200 |
| manual_price_vnd | decimal | Có khi Tính năng đặc biệt | > 0 | Đơn giá hóa chất đ/m (gõ tay) | 426 |
| layers | các dòng 4.33a | Có khi Coating / Santa / Bonding | Coating 1..n lớp; Santa, Bonding 1 toa | | |
| price_vnd, price_usd | decimal, chỉ đọc | | | Giá đ/m và USD/m (BR-133..BR-136) | 8.724,07; 0,3364 |
| price_list_code, exchange_rate | chỉ đọc | | | Bảng đơn giá hóa chất và tỷ giá đã dùng | HC-20261203-01 |
| status | list: Nháp / Chờ duyệt / Đã duyệt / Trả lại / Ngưng dùng | Yes | BR-138 | | Đã duyệt |
| updated_on | date | Yes | | Ngày cập nhật (file: cột "Ngày cập nhật") | 18/10/2024 |
| source | list: File ban đầu / Lập trên app / Yêu cầu báo giá | Yes | | | File ban đầu |
| request_no | text | No | | Yêu cầu báo giá đã trả lời (4.35) | YCBG-2026-00003 |
| created_by, approved_by, approved_at, return_reason | | | | | |

**4.33a Lớp keo / toa**: thứ tự lớp; Coating: G/Y keo (gam keo / yard, > 0) và các dòng (hóa chất 4.32a hoặc 4.32b, số
phần > 0); Bonding: các dòng (hóa chất, số phần); Santa: các dòng (hóa chất, nồng độ g/l > 0). Chỉ đọc theo từng dòng:
gam / m, đơn giá đ/g, thành tiền đ/m; mỗi lớp: giá 1 lớp đ/m.

### 4.34 Báo giá từng mặt hàng (Item process quote) (thêm 2026-12-03)
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| item_quote_no | text | Yes | tự sinh `BGMH-YYYY-NNNNN` | Số báo giá | BGMH-2026-00001 |
| version | integer | Yes | từ 1 | Phiên bản (sửa báo giá đã duyệt = phiên bản mới, BR-141) | 1 |
| item_code | text | Yes | ≤ 40 | Mã hàng / mã vải | TL1878.04.14 |
| oc_no | text | No | dạng BR-40 | Số OC (nếu báo giá cho 1 OC) | |
| customer_name | text | No | có trong 4.9 | Khách hàng | |
| sy_item | text | No | ≤ 60 | Tên hàng SY | |
| weft_density_greige, weft_density_finished | decimal | Yes | > 0 | Mật độ ngang mộc / thành phẩm | 106; 128 |
| quote_date | date | Yes | | Ngày tính (chọn bộ định mức, bảng đơn giá hóa chất, tỷ giá) | 2026-12-03 |
| process_text | text | No | ≤ 500 | Quy trình sản xuất (chữ) | CHUẨN BỊ-SINGEING-… |
| note | text | No | ≤ 1000 | | |
| stages | các dòng 4.34a | Yes | 1..40 dòng | | |
| result | chỉ đọc (4.34c) | | | | |
| status, created_by, approved_by, approved_at, return_reason, request_no | như 4.33 | | | | |

**4.34a Dòng công đoạn**: thứ tự; công đoạn (xưởng + stage của 4.5.14); thời gian sản xuất (phút, > 0); sản lượng (m, >
0, mặc định 1.000); tiêu hao (mặc định theo BR-140, sửa được, 0 ≤ x < 1); chia độ co (Có / Không, mặc định theo BR-140, sửa
được); hóa chất: **hoặc** 1 mã dòng giá (4.33, đã duyệt) **hoặc** bảng 4.34b; ghi chú.

**4.34b Hóa chất của công đoạn**: tên hóa chất (4.32a / 4.32b), nồng độ (chữ, ví dụ 20G/L), lượng sử dụng (kg cho sản
lượng của công đoạn, ≥ 0).

**4.34c Kết quả (chỉ đọc, lưu cùng phiên bản)**: độ co; mỗi công đoạn: 6 khoản đ/m, hóa chất đ/m, tổng đ/m, USD/m; tổng
7 khoản (Hóa chất, Nhân công, Khấu hao, Điện, Nhiên liệu, Vật tư, CPQL) đ/m, tổng đ/m, USD/m; bộ định mức, bảng đơn giá hóa
chất, tỷ giá đã dùng.

### 4.35 Yêu cầu báo giá (Quote request) (thêm 2026-12-03)
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| request_no | text | Có | Tự sinh `YCBG-YYYY-NNNNN` | YCBG-2026-00003 |
| kind | list: Hóa chất / Quy trình | Có | Hóa chất -> người báo giá hóa chất; Quy trình -> người báo giá quy trình (BR-144) | Hóa chất |
| doc_type, doc_no, version, line_no | | Có | Phiếu gửi yêu cầu (costsheet / phiếu gia công + dòng) | CS-ICHI-2026-00130, 1 |
| target | text | Có | Dòng cần giá: công đoạn (Coating / Santa / Bonding), tính năng, hoặc "Chi phí phát sinh" | Coating |
| tcfno, sy_item, customer_name, treatment, process, quantity_m | | Tự điền từ phiếu | Mã vải, tên SY, khách hàng, gia công / tính năng, quy trình, số mét | EF15690111, SN04, ICHIMURA, WR, …, 10.000 |
| sales_note | text | No | ≤ 500 | |
| status | list: Mới / Đang báo giá / Chờ duyệt / Đã có giá / Từ chối / Hủy | Có | BR-144 | Mới |
| assignee | text | No | Người báo giá nhận làm | tcdn_hc1 |
| answer_code | text | No | Mã dòng giá hoặc số báo giá từng mặt hàng đã trả lời | CT-395 |
| reject_reason | text | Có khi Từ chối | ≥ 5 ký tự | |
| created_by, created_at, answered_at | | Có | | |

### 4.36 Email người nhận (Recipient email) (thêm 2026-12-03)
Một dòng = 1 người dùng của ứng dụng. Chưa có dòng = chưa có email, app không gửi cho người đó (BR-149).
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| username | text | Có | Tên đăng nhập (không trùng) | xuanttt |
| display_name | text | Có | Họ tên (lấy từ tài khoản) | Trần Thị Thanh Xuân |
| email | text | Có | Địa chỉ email công ty, đúng dạng `ten@ten-mien` (BR-153) | xuanttt@thanhcong.com.vn |
| updated_by, updated_at | | Có | Người sửa gần nhất (SO hoặc chính người đó) | so01, 03/12/2026 09:10 |

### 4.37 Loại email nhận (Email preference) (thêm 2026-12-03)
Một dòng = 1 người × 1 loại email (BR-148) mà người đó đã **tắt**. Không có dòng = đang nhận (mặc định mọi loại đều bật).
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| username | text | Có | | sales01 |
| email_type | list: E-01..E-13 (BR-148) | Có | | E-13 |
| enabled | yes/no | Có | Không = không nhận loại này. Thêm 2026-12-14 (BR-191): dòng loại E-01 với Có = người đó tick "Nhận bản sao khi tôi gửi duyệt" (bản sao E-01 / E-03 khi chính họ gửi duyệt); không có dòng này = không nhận bản sao | Không |

### 4.38 Lịch sử email (Email log) (thêm 2026-12-03)
Một dòng = 1 email app gửi (hoặc thử gửi). Lưu mãi; nút "Gửi lại" tạo dòng mới (BR-157).
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| sent_at | ngày giờ | Có | Lúc gửi | 03/12/2026 07:30 |
| email_type | list: E-01..E-14 (BR-148) | Có | Loại email | E-01 |
| subject | text | Có | Tiêu đề (BR-151) | [Tính giá vải dệt] Costsheet CS-ICHI-2026-00130 v1 chờ duyệt |
| to, cc | danh sách email | Có (to) | Người nhận thật sự (sau khi bỏ người tắt / chưa có email) | tt01@…; tdv01@… |
| skipped | danh sách tên | No | Người lẽ ra nhận nhưng bị bỏ qua và lý do ("chưa có email", "đã tắt loại email này") | sales02 (chưa có email) |
| doc_type, doc_no, version | | No | Phiếu / báo cáo / yêu cầu liên quan | Costsheet, CS-ICHI-2026-00130, 1 |
| attachment | text | No | Tên file đính kèm | BCDT-Nhuộm TCDN-T11-2026.xlsx |
| message | text | No | Lời nhắn người gửi gõ (email gửi bằng tay) | |
| status | list: Đã gửi / Không gửi được / Không có người nhận | Có | BR-152 | Đã gửi |
| error | text | No | Lý do không gửi được, bằng lời | Chưa có hộp thư chung của ứng dụng. |
| sent_by | text | Có | Người làm việc dẫn tới email, hoặc "Lịch tự động" | tt01 |
| sent_from | text | Có khi Đã gửi | Hộp thư đã gửi: "Hộp thư chung" hoặc email của người bấm (BR-150) | Hộp thư chung |
| resend_of | text | No | Dòng gốc khi là email gửi lại | |

### 4.39 Phiếu gia công tải từ file Excel (Dyeing job Excel import) (thêm 2026-12-08)
Một bản ghi = 1 lần Sales tạo phiếu gia công nhuộm từ file F-20. Lưu riêng, không đổi phiếu 4.21 / dòng 4.22; phiếu tạo
ra là phiếu gia công bình thường (Nháp). Phiếu tạo tay không có bản ghi này.

| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| job_id, job_no | | Có | Phiếu gia công được tạo | GC-SONE-2026-00012 |
| file_name | text | Có | Tên file Sales tải | NGC SONE 12-2026.xlsm |
| uploaded_by, uploaded_at | người, ngày giờ | Có | | sales1, 2026-12-08 14:05 |
| job_form | text | Không | Ô C7 "Hình thức Gia công" của file (chỉ lưu để xem) | NHẬN GIA CÔNG |
| excel_exchange_rate | decimal | Không | Tỷ giá trong file (ô C6) | 25800 |
| compare_rows | các dòng 4.39a | Có | Bảng so sánh lúc tạo phiếu (BR-168) | |
| anomalies | các dòng 4.31b | Không | Điểm bất thường lúc tạo phiếu (khách hàng BR-161, tỷ giá) | |

**4.39a Dòng so sánh**: STT dòng, Mã hàng, Tổng định mức Excel / App (đ/m), Định mức TP Excel / App (đ/m), %GP Excel /
App, Chênh lệch định mức (App − Excel), Chênh lệch %. Số Excel trống hoặc lỗi -> ô Excel để trống, không tính chênh lệch.

### 4.40 Ngôn ngữ của người dùng (User language) (thêm 2026-12-09)
Một dòng = 1 người dùng đã chọn ngôn ngữ trên app vải (UC-102). Chưa có dòng = Tiếng Việt: mọi người dùng hiện có giữ
nguyên tiếng Việt cho tới khi tự chọn English. Chỉ đổi chữ hiển thị, không đổi dữ liệu nào khác (BR-177).
| Field | Type | Required | Description | Example |
|---|---|---|---|---|
| username | text | Có | Tên đăng nhập (không trùng) | FS |
| language | list: Tiếng Việt / English | Có | Mặc định Tiếng Việt | English |
| updated_at | ngày giờ | Có | Lúc chọn gần nhất | 09/12/2026 15:20 |

### 4.41 Tỷ giá báo cáo ngành theo năm (Report exchange rate) (thêm 2026-12-21)
Một dòng = 1 năm. Chỉ dùng để đổi USD trên báo cáo doanh thu ngành (BR-200); tính giá costsheet vẫn dùng tỷ giá tháng
(4.4). Khi thêm bảng, năm 2026 được điền sẵn 24.200 (người cập nhật "Hệ thống").
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| year | integer | Yes | 2020..2100, không trùng | Năm | 2026 |
| rate | decimal | Yes | > 0 | Tỷ giá VND/USD cho báo cáo ngành | 24200 |
| updated_by, updated_at | text, datetime | Yes | | | SO, 21/12/2026 |

### 4.42 Người nhận báo cáo doanh thu theo ngành (Revenue report recipients) (thêm 2026-12-28)
Một dòng = 1 ngành (Nhuộm HCM / Nhuộm TCDN / Dệt HCM). Chưa có dòng = ngành đó dùng danh sách theo vai trò như trước
(BR-226). Khi thêm bảng này chưa có dòng nào.
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| department | list: Nhuộm HCM / Nhuộm TCDN / Dệt HCM | Yes | không trùng | Ngành | Nhuộm TCDN |
| to_users | danh sách người dùng của app | Khi không có to_addresses | người có vai trò của app | Người nhận | Cao Thị Tựa |
| to_addresses | danh sách email | Khi không có to_users | BR-153 | Địa chỉ người nhận gõ thêm, ngoài danh sách tài khoản | giamdoc@thanhcong.com.vn |
| cc_users, cc_addresses | như trên | No | BR-153 | Người nhận cc | Phạm Thùy Dung |
| updated_by, updated_at | text, datetime | Yes | | Người sửa gần nhất | Trần Thị Thanh Xuân, 28/12/2026 14:00 |

### 4.43 Tên sợi tương đương (Same yarn names) (thêm 2026-12-30)
Một dòng = 1 cặp tên của cùng một sợi (BR-235). Khi thêm bảng này chưa có dòng nào.
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| name_a | text | Yes | ≤ 200 | Tên thứ nhất (tên trong file nếu cặp đến từ file) | WHITE CARBON 20D/3F |
| name_b | text | Yes | ≤ 200, khác name_a (BR-235); cặp không trùng cặp đang dùng / đang chờ | Tên thứ hai (tên ở mã vải) | WHITE CACBON 20D/3F/1 |
| status | list: Chờ SO xác nhận / Đang dùng / Từ chối / Đã bỏ | Yes | BR-237 | Trạng thái | Đang dùng |
| different_count | yes/no | Yes | BR-236 | SO đã xác nhận dù khác chi số | No |
| reason | text | Khi Từ chối | ≥ 5 ký tự | Lý do từ chối | Sợi của nhà cung cấp khác |
| tcfno, file_name | text | No | | Mã vải và file nơi gặp cặp này | EM33720025 |
| requested_by, requested_at | text, datetime | Yes | | Người gửi / người thêm | Võ Thị Tú Nhi, 30/12/2026 14:00 |
| decided_by, decided_at | text, datetime | Khi khác Chờ | | SO trả lời hoặc bỏ gần nhất | Trần Thị Thanh Xuân, 30/12/2026 14:10 |

### 4.44 Nguồn chuẩn của mã vải (Standard source) (thêm 2026-12-30)
Một dòng = 1 lần SO / PD chốt nguồn cho 1 mã vải; dòng mới nhất đang có hiệu lực, các dòng cũ là lịch sử. Mã app tự điền (BR-239) không có dòng.
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| tcfno | text | Yes | có ở cả WFX và Peace | Mã vải | EM22040017 |
| source | list: WFX / Peace | Yes | BR-240 | Nguồn được chốt | Peace |
| reason | text | Khi đổi nguồn đã chốt | ≥ 5 ký tự | Lý do đổi | PD đo lại mật độ |
| gap_pct | number | No | | % lệch định mức sợi lúc chốt | 51,1 |
| data_mark | text | Yes | | Dấu của số liệu hai nguồn lúc chốt, để biết "Cần xem lại" | |
| decided_by, decided_at | text, datetime | Yes | | Người chốt | Trần Thị Thanh Xuân, 30/12/2026 15:00 |

### 4.45 Mục cần điều chỉnh của phiếu (Items to adjust) (thêm 2026-12-30)
Lưu theo phiếu, tạo từ file Excel (BR-242). Phiếu có trước và phiếu nhập tay không có mục nào.
| Field | Type | Required | Validation | Description | Example |
|---|---|---|---|---|---|
| kind | list: Mã vải chưa có / Sợi trong file không khớp / File thiếu sợi / Chưa có giá / Không có trong danh sách / Số, ngày sai | Yes | | Loại lỗi | Dư sợi |
| cell | text | No | | Ô trong file | D31 |
| in_file | text | No | | Nội dung ghi trong file | WHITE C 20D/3F/1 |
| file_values | price, tax_rate, waste_rate | No | | Giá, thuế, sợi cặn của sợi trong file | 185.000 đ/kg |
| status | list: Chưa xử lý / Đã xử lý | Yes | BR-243 | | Chưa xử lý |
| action, done_by, done_at | text, text, datetime | Khi Đã xử lý | | Cách xử lý, người, lúc | Dùng giá cho sợi WHITE CACBON 20D/3F/1 |

## 5. Input / output files (File nhập / xuất)

Giới hạn chung cho mọi file nhập:
- định dạng .xlsx / .xls;
- ≤ 20 MB, ≤ 50.000 dòng dữ liệu;
- tên cột so sánh không dấu, không phân biệt hoa thường, bỏ khoảng trắng thừa;
- file sai định dạng, quá giới hạn hoặc thiếu cột bắt buộc thì bị từ chối cả file (BR-70), không lưu gì.

| ID | File | Direction | Format | Columns / placeholders |
|---|---|---|---|---|
| F-01 | Peace – Weaving control | in | .xlsx, sheet đầu tiên | Xem bảng F-01 bên dưới |
| F-02 | Peace – TCFNO STANDARD | in | .xlsx, sheet đầu tiên | Xem bảng F-02 bên dưới |
| F-03 | WFX – Weaving_Control_Report | in | .xlsx, sheet đầu tiên | Như F-01, không có 4 cột TCFNO_INST, TCFNO_NO, TCFNO_SEQ, TCFNO_YEAR; thêm Use, Remark, RAW_MATERIAL ở cuối |
| F-04 | WFX – TCFNO_Standard_Report | in | .xlsx, sheet đầu tiên | Như F-02, thêm cột TPM ở cuối |
| F-05 | Bộ định mức | in / out (file mẫu) | .xlsx, 13 sheet (sửa 2026-11-23: thêm sheet `Spandex`; file 12 sheet cũ vẫn nhận) | Xem bảng F-05 bên dưới |
| F-06 | Danh sách khách hàng | in | .xlsx, sheet đầu tiên | `Team`, `Customer` (bắt buộc); `Mã KH` (không bắt buộc, thiếu thì app tự tạo theo BR-50); cột khác bỏ qua; chỉ lấy dòng Team = FS1 hoặc FS2 |
| F-07 | Nhãn thông số vải | out | .docx | Xem bảng F-07 bên dưới |
| F-08 | Danh sách costsheet | out | .xlsx, sheet `Costsheet` | (sửa 2026-12-09: thêm cột "Giá mộc mua ngoài (VND/m)", BR-175) Đúng các cột của bảng ở Màn hình 1, theo bộ lọc đang chọn |
| F-10 | Quy trình ngành theo mã hàng / OC (thêm 2026-11-30) | in | .xlsx, mọi sheet có đủ cột | `ArticleName`, `Proces` (hoặc `Process`) bắt buộc; `Ngày`, `Buyer`, `OCNo`, `JobOrderNo`, `Color`, `Cấp màu` (hoặc `Câp màu`) không bắt buộc; dòng 1 là tiêu đề; sheet thiếu cột bắt buộc thì bỏ qua sheet đó (BR-106). Mẫu: `D:\Vibe Coding\Woven-fabric\Format\KHĂN -VẢI-GC 2026.xlsx` (sheet KHĂN 2026, GC+VẢI 2026) |
| F-09 | Bảng giá gia công nhuộm (thêm 2026-11-25) | out | .xlsx, sheet `Thông tin` + sheet `Output` | Sheet `Thông tin`: đầu phiếu (Số phiếu, Số hợp đồng, Khách hàng, Đơn vị gia công, Tỷ giá, Hình thức gia công "NHẬN GIA CÔNG", Ngày tính giá, Trạng thái). Sheet `Output`: dòng TỔNG CỘNG + mỗi dòng: STT, % Thành phẩm B C, Mã vải, Tên vải / Style, Số OC, ODNO, Nguyên liệu nhuộm, Cấp màu, Tổng các quy trình, Số lượng, Tổng định mức, Tổng định mức – TP, Đơn giá nhận GC, Thành tiền (chi phí), Thành tiền (giá GC), GP, %GP, 7 khoản mục (như sheet Output file NGC) |
| F-11 | File OC ngành Nhuộm (thêm 2026-12-02) | in | .xlsx, sheet đầu tiên, dòng 1 là tiêu đề | `OC` (hoặc `OCNo`, `Số OC`) bắt buộc; `Mã hàng` (hoặc `ArticleName`), `Nguyên liệu`, `Cấp màu` (hoặc `Câp màu`), `Quy trình` (hoặc `Proces`, `Process`), `Ngày`, `Buyer` không bắt buộc; ô để trống thì app không so phần đó (BR-112, BR-116). Tối đa 2.000 dòng |
| F-12 | Danh sách kiểm của ngành (thêm 2026-12-02) | out | .xlsx, sheet `Kiem nganh` + sheet `Yeu cau Sales` | Các dòng đang xem ở Màn hình 9 / 10. (sửa 2026-12-02 sau lần thử đầu: trước đây chỉ có nguyên liệu, cấp màu, tên công đoạn) Sheet `Kiem nganh`: Ngành, Loại phiếu, Số phiếu, Phiên bản / Dòng, Số OC, Sales, Khách hàng, Mã vải / mã hàng, Số lượng (m), Nguyên liệu, Cấp màu, Tỷ trọng màu, Khổ, Tiêu hao quy trình nhuộm (Sales nhập), Quy trình chuẩn, Công đoạn ngoài quy trình (kèm số lần, giá hóa chất), Tính năng đặc biệt (kèm giá), Phẩm nhuộm đặc biệt (kèm giá), Hóa chất WR, Chi phí đặc biệt, Chi phí phát sinh do ngành báo giá (tên, tổng, loại, tiêu hao, lý do sửa), Gia công ngoài (kèm đơn giá, tiêu hao), Chi phí nhuộm (đ/m), Tiêu hao nhuộm (%), Quy trình thật, Nguyên liệu / cấp màu ngành, Chỗ lệch, Ngày gửi duyệt, Trạng thái phiếu, Trạng thái ngành, Lý do, Người kiểm; không có dòng nào thì vẫn đủ tiêu đề cột |
| F-13 | File sản lượng tháng của ngành (thêm 2026-12-02) | in | .xlsx, sheet đầu tiên, dòng 1 là tiêu đề | `OC` (hoặc `OCNo`, `Số OC`, `Số PO`) và `Sản lượng` (hoặc `Số met`, `Số mét`) bắt buộc; `Mã hàng` (`Mặt hàng`), `Số kg`, `Loại hàng`, `Khách hàng`, `Quy trình`, `Nguyên liệu`, `Cấp màu` không bắt buộc; OC không có phiếu trong app (ví dụ hàng HT) có thể kèm 8 cột đ/m `Nhân công`, `Khấu hao`, `Điện`, `Vật tư`, `CPQL`, `Hóa chất`, `Nhiên liệu`, `GC ngoài` (BR-120). Một OC nhiều dòng thì cộng sản lượng. Tối đa 5.000 dòng. App có nút "Tải file mẫu" (sửa 2026-12-21, BR-195: 8 cột đ/m chỉ dùng cho dòng Loại hàng "HT"; dòng khác bỏ qua đơn giá trong file; Quy trình / Nguyên liệu / Cấp màu dùng để so chỗ lệch BR-198 và cột Nhuộm? BR-199; file mẫu ghi chú "8 cột đơn giá chỉ điền cho hàng HT") (thêm 2026-12-22 (d), BR-213: báo cáo Dệt HCM nhận thêm dòng Loại hàng "NGC se" không có OC: Mặt hàng = tên sợi, Sản lượng = kg, 8 cột đơn giá đ/kg, cột mới `Giá nhận GC` (hoặc `Giá vốn`) đ/kg; file mẫu thêm cột `Giá nhận GC` và ghi chú) |
| F-14 | Báo cáo doanh thu ngành (thêm 2026-12-02) | out | .xlsx, sheet `Details_T<MM>.<YY>` + sheet `BCDT_SO` | Như file mẫu `BCDT NN TCDN - Tháng 10_2026.xlsx` / `BCDT Ngành Dệt HCM -T.10.2026.xlsx`: tiêu đề "BÁO CÁO DOANH THU NGÀNH <ngành>" + "THÁNG <MM> NĂM <YYYY>"; sheet chi tiết = các cột 4.30a; sheet BCDT_SO = các dòng tổng BR-122 (VND và USD) (sửa 2026-12-21, BR-201: bố cục đúng file mẫu của ngành, có công thức) (sửa 2026-12-22 (d), BR-216: báo cáo Dệt HCM theo bố cục mẫu Dệt) |
| F-15 | File tính giá costsheet Excel của Sales (thêm 2026-12-02) | in | .xlsm / .xlsx, sheet `CostSheet` | Mẫu `Tinh Gia Det - HCM (Official) 2026 07 01.xlsm` và `Tinh Gia Det - TCDN (Official) 2026 07 01 .xlsm` (ví dụ đã điền: `EF2551 TEST ROLL- TCDN (Official) 2026 07 01.xlsm`). App chỉ đọc các ô Sales điền (BR-128) và vài ô kết quả để so sánh (BR-130); không đọc công thức, không đọc các sheet khác. (thêm 2026-12-08) Mẫu mới `Tinh Gia Det - TCDN (Official) 2026 12 08.xlsm` / `Tinh Gia Det - HCM (Official) 2026 12 08.xlsm`: thêm cột N "Thuế (%)" ở dòng sợi 21–38 (BR-128 b); mẫu 2026 07 01 vẫn nhận (thuế = 0%) |
| F-16 | Bảng đơn giá hóa chất (thêm 2026-12-03) | in / out (file mẫu) | .xlsx, sheet `Don gia HC` (hoặc sheet đầu tiên), dòng tiêu đề có ô "Material Name" | Material Name (bắt buộc), Name Simply, Unit price (cột "Unit price by VND" hoặc "Unit in ERP"), **Loại tiền** (VND / USD; cột mới, trống -> BR-132), Unit, Suppliers, Month. File mẫu điền sẵn bảng đang hiệu lực, cột Loại tiền đã điền |
| F-17 | Báo giá hóa chất ban đầu (thêm 2026-12-03) | in (một lần, có thể tải lại) | .xlsx `[BÁO GIÁ TCDN] - BÁO GIÁ HÓA CHẤT.xlsx`, các sheet `Coating`, `Santa`, `Bonding`, `Tinh Nang Dac Biet` | Đọc ô nhập của từng dòng (không đọc công thức): Coating – Mã SO, Khách hàng, Tên hàng TC, Tên hàng SY, Gia công, Quy trình, Máy, Tốc độ, số phần từng hóa chất (cột K..BT, tên hóa chất ở dòng 1 cột CC..EL), Ghi chú, Ghi chú 1, Ngày cập nhật, G/Y keo (CB); dòng bỏ trống tên SY = lớp keo tiếp theo của mã ở trên. Bonding – Tên TC, Tên SY, Gia công, Quy trình, Tốc độ, Độ đặc, số phần MEK / T-300 / T-233, Ghi chú, Ngày, G/m2 keo. Santa – Tên TC, Tên SY, Gia công, Quy trình, Ghi chú, Tốc độ, g/l Isol-ASF82 / IPA, Ngày, Số yard vải cho 100 lít. Tính năng đặc biệt – Khách hàng, Tên TC, Tên SY, Tính năng, Công đoạn, Đơn giá VND/m, Ngày |
| F-18 | Phiếu báo giá cho Sales (thêm 2026-12-03) | out | .xlsx, sheet `Bao gia` | Như sheet "Báo giá": A. Thông tin đơn hàng (Số đơn hàng, Khách hàng, Mã hàng, Sản lượng + đơn vị mét / yard, Tỷ giá, Đơn giá hóa chất USD/m); B. Quy trình; C. Chi tiết: STT, Mã SO, Công đoạn, Gia công / Tính năng, VND/m, USD/m, VND/yard, USD/yard, Ghi chú; D. Tổng theo công đoạn |
| F-19 | Báo giá từng mặt hàng (thêm 2026-12-03) | out | .xlsx, 1 sheet tên = mã hàng | Như 1 sheet của "BAO GIA TUNG MAT HANG": đầu (tỷ giá, mật độ, độ co, quy trình), bảng công đoạn (Công đoạn, Stage, Thời gian, Sản lượng, Tiêu hao, Co, 6 khoản, Hóa chất, Tổng VND, USD), dòng Tổng, các bảng hóa chất từng công đoạn |
| F-20 | File phiếu gia công nhuộm NGC của Sales (thêm 2026-12-08) | in | .xlsm / .xlsx, sheet `Input` | Mẫu `Forrmat NGC Nhuộm TCDN.xlsm` (chỉ mẫu TCDN). App đọc ô đầu phiếu C3..C7 và dòng mã hàng 11–25 của sheet `Input` (BR-166), đọc cột K, L, Q của sheet `Output` (dòng 10–24) để so sánh (BR-168); không đọc công thức, không đọc các sheet khác |
| F-21 | Kết quả tải nhiều file costsheet (thêm 2026-12-10) | out | .xlsx, 1 sheet `Ket qua` | Một dòng / file của đợt tải (UC-104): STT, Tên file, Mã vải, Khách hàng, Nhà máy, Loại giá, Kết quả (Đã tạo / Không tạo), Số costsheet, Lý do. Tiêu đề theo ngôn ngữ người bấm (BR-179) |
| F-22 | So sánh 2 bản báo cáo doanh thu ngành (thêm 2026-12-21) | out | .xlsx, sheet `Tong hop` + sheet `Chi tiet OC` | Tên file `SoSanh-BCDT-<ngành>-T<MM>-<YYYY>.xlsx`. Dòng đầu: ngành, tháng, bản A (tên, người, lúc lưu), bản B. `Tong hop`: Sản lượng, DT hàng công ty, DT nhận gia công, Chênh lệch GC, Tổng doanh thu, 8 khoản – cột Bản A, Bản B, Chênh lệch (B − A), % (trống khi A = 0). `Chi tiet OC`: Số OC, Loại hàng, Mặt hàng, Khách hàng, Sản lượng A / B / chênh lệch / %, Tổng đ/m A / B / chênh lệch, Doanh thu A / B / chênh lệch, Ghi chú (Chỉ có ở bản A / Chỉ có ở bản B / Đổi đơn giá) (BR-204) |

File đính kèm email (thêm 2026-12-03): không có file mới; email dùng đúng file đang có – F-14 (báo cáo doanh thu, E-12),
F-18 (phiếu báo giá cho Sales, E-14), F-09 (bảng giá gia công nhuộm, E-14), giống hệt khi bấm tải về.

**F-01 / F-03 – Weaving control**
- Dòng 1 là tiêu đề.
- F-01 có thêm dòng 2 (tiêu đề phụ) và dòng 3 (dòng tổng): bỏ qua mọi dòng không có TCFNO hoặc TCFNO không chứa
  chữ cái.
- Cột bắt buộc: `TCFNO`, `Fabric`.
- Các cột lấy theo tên: `Code`, `Structure`, `Fabric Kind`, `Fabric type`, `TCFNO Status`, `Date create` (yyyy/mm/dd ở
  Peace, dd/mm/yyyy ở WFX), `In-Charge`, `Remark` (chỉ WFX).
- Nhóm mộc là 13 cột bắt đầu từ cột `Before`, theo thứ tự: Width, Cut W., Weight (g/m2), G/Mt, Density Warp, Density
  Weft, Wale, Gause, Loop, Needle, SHR-Warp, SHR-Weft, Course.
- Nhóm TP là 13 cột bắt đầu từ cột `After`, cùng thứ tự.
- Ví dụ dòng: `EM35780026 | WFTW-EM-03556 | TC34/2(65/35)SE800+CTRANG+DTY75D/36F/1+DTY 300D/96F/1SIM | EM | Export MULTI
  YARN | WOVEN FABRIC | | | 08/07/2026 | | 175 | 175 | 202.29 | 354 | 344 | 205 | … | 7.5 | 5 | …`

**F-02 / F-04 – TCFNO Standard**
- Các cột theo vị trí (vì có tên trùng):
  1. TCFNO
  2. YARN (hướng)
  3. TCFNO-YARN
  4. CONDITIONS
  5. SEARCH
  6. FCODE
  7. CSP
  8. Code
  9. FNAME
  10. YCODE
  11. YNAME
  12. Direction (số)
  13. Rate
  14. Direction (chữ)
  15. YSEL_TCFNO_YARN
  16. Loai soi
  17. YCODE (gốc)
  18. YNAME (gốc)
  19. RATE (gốc)
  20. TPM (chỉ F-04)
- Bắt buộc: cột 1, 2, 11, 13.
- Ví dụ dòng: `ED27110020 | WARP | ED27110020-WARP | | | | 2 | 062940 | DTY150D/48F/1-HIM … | 005679 | TC 50/2 (65/35) -
  800T/M YD | 1 | 2.38 | Soi doc | 2 | Soi se | 004311 | TC 50/1 (65/35) | 100`

**F-05 – Bộ định mức** (1 file, 12 sheet; tiêu đề ở dòng 1; app tạo file mẫu điền sẵn số của bộ đang hiệu lực)

| Sheet | Cột (đúng thứ tự) |
|---|---|
| `DonGiaPhut` | Công đoạn, Tốc độ máy BQ, Số cọc BQ, Chu vi guồng, Thời gian hoạt động (phút), Nhân công, Khấu hao, Điện, Vật tư, Nhiên liệu, CPQL |
| `ThamSoSe` | Tham số, Filament, Xơ ngắn (7 dòng của 4.5.2) + dòng `Tổng nhân sự Se`, `Số giờ làm/ngày` |
| `ThamSoMacKiem` | Tham số, Giá trị (Tổng canh chuẩn, Số nhịp chuẩn, Hệ số sợi dọc có se, Tốc độ kiểm hàng bán mộc, Tốc độ kiểm hàng giao nhuộm) |
| `DinhMucHo` | Nguyên liệu hồ, Nhóm tổng canh, Nhân công, Khấu hao, Điện, Vật tư, Nhiên liệu, CPQL, Hóa chất |
| `DinhMucDet` | Mật độ ngang, Nhân công, Khấu hao, Điện, Vật tư, Nhiên liệu, CPQL |
| `ChiSo` | Hệ sợi, Chi số, Chi số chuyển đổi; và bảng `Độ săn` ở cột E |
| `NhuomHCM_TieuChuan` | Loại vải, Cấp màu, HCTN, Tiền lương, Khấu hao, Điện, Nhiên liệu, Vật tư, Quản lý |
| `NhuomHCM_CongDoan` | Công đoạn, HCTN, Tiền lương, Khấu hao, Điện, Nhiên liệu, Vật tư, Quản lý, Tiêu hao (%) |
| `NhuomHCM_TinhNang` | Tính năng, Loại vải, Hóa chất sử dụng, HCTN, Tiền lương, Khấu hao, Điện, Nhiên liệu, Vật tư, Quản lý |
| `NhuomTCDN_QuyTrinh` | Mã quy trình, Thành phần nhuộm, Nguyên liệu nhuộm, Cấp màu, Quy trình chuẩn, Hóa chất, Nhân công, Khấu hao, Điện, Nhiên liệu, Vật tư, CPQL, Xưởng, Tiêu hao (%) |
| `NhuomTCDN_HoaChat` | Khóa, Nhóm trọng lượng (1/2/rỗng), Chi phí hóa chất (đ/m vải 250 g/m) |
| `DanhMuc` | Loại danh mục, Giá trị |
| `Spandex` (thêm 2026-11-23) | Loại spandex, Cộng thêm (ví dụ: 40, 16) |
| `NhuomTCDN_DonGiaPhut` (thêm 2026-12-03) | Xưởng, Stage, Công đoạn, Công đoạn costsheet, Nhân công, Khấu hao, Điện, Nhiên liệu, Vật tư, CPQL (đ/phút) |

Thiếu sheet `Spandex` (file 12 sheet cũ): bảng spandex lấy từ bộ đang hiệu lực. Thiếu sheet `NhuomTCDN_DonGiaPhut` (file
13 sheet cũ, thêm 2026-12-03): bảng này lấy từ bộ đang hiệu lực. Mọi ô số phải là số ≥ 0; mỗi khóa (cột đầu, hoặc 2 cột đầu) không trùng trong sheet (BR-63).

**F-07 – Nhãn thông số vải** (Word, giống sheet PRINT: tối đa 4 nhãn / trang, 2 cột × 2 hàng; mỗi nhãn 1 mã vải)

| Placeholder (mỗi nhãn) | Nguồn |
|---|---|
| `{{tcfno}}` | 4.1 tcfno |
| `{{fabric_name}}` | 4.1 fabric_name (FABRIC) |
| `{{yarn_lines}}` | YARN SPEC: tối đa 6 dòng Warp rồi 6 dòng Weft; mỗi dòng: hướng, tên sợi (4.2 yarn_name), tỷ lệ = rate ÷ 100 × raw_rate ÷ 100 (hiện %) |
| `{{width_cm}}`, `{{width_inch}}` | WIDTH: khổ thành phẩm (cm) và round(khổ ÷ 2,54, 0) INCH |
| `{{gsm}}`, `{{g_per_m}}` | WEIGHT: g/m2 thành phẩm và g/m thành phẩm (G/MT) |
| `{{warp_density}}`, `{{weft_density}}` | DENSITY WARP / WEFT thành phẩm (/10 cm) |
| `{{remark}}` | REMARK: người in nhập khi in (có thể trống) |

Thông số lấy theo BR-75.

**Ngôn ngữ của file (thêm 2026-12-09, BR-179):** mọi file Excel app **xuất ra** (danh sách costsheet F-08, bảng giá /
phiếu gia công, báo giá, báo cáo doanh thu, danh sách trên các trang SO và ngành) dùng ngôn ngữ của người bấm nút xuất:
tên sheet, tiêu đề cột, chữ cố định trong ô và giá trị danh sách (trạng thái, hình thức bán…); số vẫn là số. Các file
**tải lên** (F-01..F-06, F-13, F-15, F-20…) và file mẫu tải về để điền giữ nguyên tên sheet, tên cột, tiêu đề tiếng Việt
như hiện nay, ở cả hai ngôn ngữ. Nhãn F-07 giữ nguyên.

## 6. Use cases (Nghiệp vụ)

### UC-01: Kiểm tra dữ liệu vải Peace / WFX (chưa lưu)
- **Actor:** SO
- **Trigger:** chọn 1-4 file F-01..F-04 và bấm "Kiểm tra".
- **Preconditions:** có ít nhất 1 file Weaving control (F-01 hoặc F-03) hoặc 1 file TCFNO Standard (F-02 hoặc F-04).
- **Input:** các file; app nhận loại file theo tiêu đề cột (F-01/F-03 có cột `Before`; F-02/F-04 có cột `YNAME`; WFX
  nhận ra khi không có cột `TCFNO_INST` hoặc có cột `TPM`).
- **Main flow:**
  1. Đọc từng file, kiểm tra BR-70.
  2. Làm sạch mã (BR-02), chuẩn hóa hướng sợi, loại sợi, sợi gốc, độ săn (BR-04).
  3. Tách theo nguồn (BR-230) (sửa 2026-12-30: trước đây gộp theo BR-01, ưu tiên Peace).
  4. So với dữ liệu đang lưu: mã mới / mã thay đổi / không đổi.
  5. Liệt kê mã thiếu sợi (có thông số nhưng không có dòng sợi) và mã có tổng tỷ lệ sợi khác 100% (BR-05).
- **Output:** số mã đọc được theo từng file; số mã mới / thay đổi / không đổi / thiếu sợi / lỗi; bảng chi tiết (mã, tên
  vải, nguồn, kết quả, lý do).
- **Errors:** file sai: "File <tên> không đúng mẫu: thiếu cột <tên cột>." Không có dòng hợp lệ: "Không đọc được mã vải
  nào trong file <tên>."
- **Rules applied:** BR-01, BR-02, BR-04, BR-05, BR-70

### UC-02: Lưu dữ liệu vải
- **Actor:** SO
- **Trigger:** sau UC-01, bấm "Lưu N mã".
- **Main flow:**
  1. Chạy lại UC-01.
  2. Tạo mã mới, cập nhật mã thay đổi (kể cả mã nhập tay trước đó, BR-01).
  3. Giữ nguyên độ co mắc đã có; mã mới lấy độ co mắc mặc định.
  4. Ghi nhật ký 4.3.
- **Output:** "Đã lưu: M mã mới, C mã cập nhật. S mã thiếu sợi cần kiểm tra."
- **Errors:** như UC-01.
- **Rules applied:** BR-01, BR-02, BR-03, BR-04, BR-71

### UC-03: Nhập nhanh / sửa mã vải
- **Actor:** SO, PD
- **Trigger:** bấm "Thêm mã vải" hoặc chọn 1 mã rồi "Sửa".
- **Input:**
  - các trường 4.1 (bắt buộc: tcfno, fabric_name, khổ mộc, mật độ dọc / ngang mộc, g/m mộc; với vải bán thành phẩm cần
    thêm khổ, mật độ, g/m TP);
  - danh sách sợi 4.2 (hướng, tên sợi, tỷ lệ %, loại sợi, sợi gốc, tỷ lệ sợi gốc, độ săn);
  - độ co mắc.
- **Main flow:**
  1. Kiểm tra BR-02, BR-05.
  2. Lưu với source = "Nhập tay" (khi thêm) hoặc giữ source (khi sửa). (thêm 2026-12-30) Mã có hai nguồn: chọn sửa bộ WFX
     hay Peace; bộ kia không đổi.
  3. Ghi người sửa.
- **Output:** "Đã lưu mã vải <tcfno>."
- **Errors:** "Mã vải <tcfno> đã có. Hãy dùng chức năng Sửa." / thông báo của BR-02, BR-05.
- **Rules applied:** BR-02, BR-05, BR-72

### UC-04: Tra cứu mã vải
- **Actor:** SO, PD, Sales, Trưởng team, Trưởng đơn vị
- **Input:** từ khóa (mã hoặc tên vải), nguồn, có / không có sợi.
- **Output:** danh sách mã vải; chọn 1 mã để xem thông số và các dòng sợi. (sửa 2026-12-30, BR-230: mã có hai nguồn thì
  hiện WFX và Peace cạnh nhau, ô khác nhau tô màu)

### UC-05: Cập nhật tỷ giá tháng
- **Actor:** SO
- **Input:** tháng, năm, tỷ giá.
- **Main flow:** kiểm tra BR-60; thêm mới hoặc sửa tỷ giá tháng đó.
- **Output:** "Đã lưu tỷ giá tháng MM/YYYY: <tỷ giá>." Costsheet đã gửi duyệt / đã duyệt không đổi (BR-39).
- **Rules applied:** BR-39, BR-60

### UC-06: Tải file mẫu bộ định mức
- **Actor:** SO
- **Output:** file F-05 điền sẵn số của bộ định mức đang hiệu lực hôm nay; tên `bo-dinh-muc-<YYYYMMDD>.xlsx`.

### UC-07: Kiểm tra và lưu bộ định mức mới
- **Actor:** SO
- **Input:** file F-05, ngày hiệu lực, ghi chú.
- **Main flow:**
  1. Đọc 12 sheet (và sheet `Spandex` nếu có), kiểm tra BR-63, BR-70.
  2. Hiện số dòng từng sheet và các ô thay đổi so với bộ đang hiệu lực.
  3. SO bấm "Lưu bộ định mức" -> tạo 4.5.
- **Output:** "Đã lưu bộ định mức <mã>, hiệu lực từ dd/mm/yyyy."
- **Errors:** BR-63, BR-64, BR-70.
- **Rules applied:** BR-39, BR-62, BR-63, BR-64, BR-70

### UC-08: Xem bộ định mức
- **Actor:** SO, Sales, Trưởng team, Trưởng đơn vị
- **Input:** chọn bộ (mặc định bộ đang hiệu lực).
- **Output:** các bảng 4.5.1..4.5.12 của bộ đó.

### UC-09: Cập nhật bộ tham số chung
- **Actor:** SO
- **Input:** các trường 4.6 và ngày hiệu lực.
- **Main flow:** kiểm tra BR-64, BR-65; tạo bộ mới (không sửa bộ cũ đã có costsheet dùng).
- **Output:** "Đã lưu bộ tham số hiệu lực từ dd/mm/yyyy."
- **Rules applied:** BR-39, BR-64, BR-65

### UC-10: Quản lý hệ số theo mã hàng
- **Actor:** SO
- **Input:** các trường 4.7.
- **Main flow:** thêm / sửa / ngừng dùng (active = No). Không xóa hẳn.
- **Output:** "Đã lưu hệ số cho mã <tcfno>."
- **Rules applied:** BR-24

### UC-111: Quản lý hệ số theo khách hàng (thêm 2026-12-25)
- **Actor:** SO
- **Input:** các trường 4.7a.
- **Main flow:** thêm / sửa / ngừng dùng một bảng hệ số của khách. Không xóa hẳn. Các vai trò khác xem được Màn hình 5 thì chỉ xem.
- **Output:** "Đã lưu hệ số của khách <tên khách>."
- **Errors:** BR-225.
- **Rules applied:** BR-224, BR-225

### UC-11: Quản lý ngày lễ
- **Actor:** SO
- **Input:** ngày, tên.
- **Main flow:** thêm / xóa (xóa dùng cờ xóa, khôi phục được).
- **Rules applied:** BR-44

### UC-12: Tải danh sách khách hàng ban đầu
- **Actor:** SO
- **Input:** file F-06.
- **Main flow:**
  1. Lấy dòng Team = FS1 / FS2.
  2. Bỏ dòng có tên chứa "TEAM FORECAST".
  3. Chuẩn hóa tên, bỏ trùng; lấy hoặc tự tạo mã KH (BR-50).
  4. Hiện danh sách xem trước (tên, mã KH, team); SO bấm "Lưu".
- **Output:** "Đã thêm N khách hàng, bỏ qua M tên trùng."
- **Rules applied:** BR-50, BR-70

### UC-13: Sửa khách hàng
- **Actor:** SO
- **Input:** khách hàng, tên mới, mã KH mới, team, đang dùng.
- **Main flow:**
  1. Kiểm tra BR-50.
  2. Cập nhật.
  3. Mọi costsheet Nháp / Trả lại dùng tên cũ được đổi sang tên mới; costsheet khác giữ tên đã lưu. Số costsheet đã
     tạo không đổi khi mã KH đổi.
- **Output:** "Đã cập nhật khách hàng <tên mới>."
- **Rules applied:** BR-50

### UC-14: Sửa thông số vải trên costsheet (mã nhập tay)
- **Actor:** Sales, Trưởng team (chủ phiếu)
- **Preconditions:** phiếu Nháp / Trả lại; mã vải có nguồn "Nhập tay" (chưa có trong file Peace / WFX đã tải).
- **Input:** khổ, mật độ dọc / ngang, g/m, g/m2 (mộc và TP), độ co mắc, các dòng sợi (tên, tỷ lệ, loại sợi, độ săn).
- **Main flow:**
  1. Kiểm tra BR-47, BR-05.
  2. Lưu vào bản chụp thông số của phiếu (không đổi dữ liệu gốc 4.1, 4.2).
  3. Đặt fabric_overridden = Yes; tính lại (UC-16).
- **Output:** "Đã cập nhật thông số vải cho costsheet <số>."
- **Errors:** "Mã vải <tcfno> lấy từ dữ liệu gốc Peace / WFX, không được sửa thông số."
- **Rules applied:** BR-05, BR-47

### UC-15: Tạo costsheet mới
- **Actor:** Sales, Trưởng team
- **Trigger:** bấm "Tạo costsheet".
- **Input:** nhà máy nhuộm, khách hàng, thị trường, loại đơn hàng, style, hình thức bán, ngày giao, ngày tính giá, mã vải,
  số mét, loại giá (OC có thể nhập sau); giá mộc mua ngoài kèm VND / USD (thêm 2026-12-09, BR-175).
- **Main flow:**
  1. Kiểm tra BR-03, BR-61, BR-62; có OC thì kiểm tra BR-40, BR-169 (thêm 2026-12-09).
  2. Lấy thông số vải, dòng sợi (BR-05), gợi ý Se / Hồ (BR-06..BR-09). (thêm 2026-12-30) Nguồn theo ô "Nguồn mã vải"
     (BR-231).
  3. Lấy định mức, tham số mặc định.
  4. Tạo bản Nháp v1 với số costsheet mới (BR-41).
  5. Tính (UC-16).
- **Output:** màn hình costsheet ở trạng thái Nháp.
- **Errors:**
  - Mã vải không có: "Mã vải <tcfno> chưa có trong dữ liệu gốc. Liên hệ SO hoặc PD nhập nhanh mã này."
  - Chưa có tỷ giá: thông báo BR-61.
- **Rules applied:** BR-03, BR-05..BR-09, BR-41, BR-61, BR-62, BR-91 (thêm 2026-11-25), BR-169, BR-174, BR-175 (thêm 2026-12-09)

### UC-16: Tính / tính lại costsheet
- **Actor:** Sales, Trưởng team
- **Trigger:** tự chạy mỗi khi sales đổi một ô / một lựa chọn trên phiếu (ô trong bảng: khi rời ô), và khi lưu (sửa
  2026-11-23: trước đây phải bấm nút "Tính lại"; nút này bỏ). Kết quả tự tính chưa được lưu; màn hình hiện "Có thay đổi
  chưa lưu" tới khi bấm "Lưu nháp".
- **Preconditions:** costsheet ở trạng thái Nháp hoặc Trả lại.
- **Main flow:**
  1. Lấy lại tỷ giá, bộ định mức, bộ tham số theo ngày tính giá (BR-61, BR-62).
  2. Lấy lại thông số vải hiện tại (trừ khi fabric_overridden = Yes thì giữ thông số sales đã sửa). (sửa 2026-12-30: của
     đúng nguồn phiếu đang dùng, BR-233)
  3. Áp dụng các giá trị sales đã sửa (4.18).
  4. Tính BR-10..BR-29 (thêm 2026-11-26: trước bước Ngành Dệt, cập nhật bảng cone theo BR-100).
  5. Lập danh sách cảnh báo BR-80.
- **Output:** toàn bộ kết quả 4.20 và cảnh báo.
- **Rules applied:** BR-10..BR-29, BR-45, BR-46, BR-61, BR-62, BR-80, BR-89, BR-90 (thêm 2026-11-25), BR-100 (thêm
  2026-11-26), BR-160 (thêm 2026-12-08: thuế (%) từng dòng sợi)

### UC-17: Lưu nháp
- **Actor:** Sales (chủ phiếu), Trưởng team (chủ phiếu)
- **Preconditions:** Nháp hoặc Trả lại.
- **Main flow:**
  1. Kiểm tra định dạng các ô nhập (không bắt đủ dữ liệu).
  2. Tính (UC-16) và lưu.
  3. Phiếu Trả lại chuyển về Nháp.
- **Output:** "Đã lưu nháp costsheet <số> v<phiên bản>."
- **Rules applied:** BR-31, BR-34

### UC-18: Thêm khách hàng mới
- **Actor:** Sales, Trưởng team, SO
- **Trigger:** gõ tên không có trong danh sách và bấm "Thêm khách hàng".
- **Main flow:**
  1. App tìm tối đa 10 tên tương tự (BR-50).
  2. Sales chọn 1 tên có sẵn, hoặc nhập mã KH (app gợi ý sẵn theo BR-50) và bấm "Xác nhận tạo mới".
  3. Khách hàng mới dùng được ngay, team = team của người tạo.
- **Output:** "Đã thêm khách hàng <tên>."
- **Errors:** "Khách hàng <tên> đã có." (trùng sau chuẩn hóa).
- **Rules applied:** BR-50

### UC-19: Sao chép costsheet
- **Actor:** Sales, Trưởng team
- **Preconditions:** người dùng xem được phiếu nguồn (BR-52); phiếu nguồn ở bất kỳ trạng thái nào.
- **Main flow:**
  1. Tạo costsheet mới (số mới, v1, Nháp) với mọi ô nhập của phiếu nguồn.
  2. Đặt người lập = người sao chép, team = team của người đó.
  3. Ngày tính giá = hôm nay. OC, lý do trả lại / hủy để trống.
  4. Giữ giá sợi và ngày nhập giá sợi của phiếu nguồn (BR-44 sẽ kiểm tra khi gửi duyệt); giữ thuế (%) từng dòng sợi
     (thêm 2026-12-08, BR-160).
  5. Tính theo UC-16 (tỷ giá, định mức, tham số mới nhất).
  6. Ghi copied_from.
- **Output:** "Đã tạo costsheet <số mới> từ <số nguồn> v<n>." và mở phiếu mới.
- **Rules applied:** BR-41, BR-44, BR-62

### UC-20: Gửi duyệt
- **Actor:** Sales (chủ phiếu), Trưởng team (chủ phiếu)
- **Preconditions:** Nháp hoặc Trả lại.
- **Main flow:**
  1. Tính (UC-16).
  2. Kiểm tra đủ dữ liệu (BR-42), giá sợi còn hiệu lực (BR-44), lý do độ co (BR-14), dữ liệu nhuộm (BR-43).
  3. Lỗi chặn thì dừng và liệt kê.
  4. Cảnh báo GP / OP (BR-28) chỉ hiện, không chặn.
  5. Nếu là phiên bản ≥ 2 và BR-35 thỏa thì chuyển thẳng Đã duyệt (Duyệt tự động); ngược lại chuyển Chờ duyệt.
  6. (thêm 2026-12-09) Duyệt tự động mà phiếu có OC -> tự chốt đơn theo BR-170.
- **Output:**
  - "Đã gửi duyệt costsheet <số> v<n>. Người duyệt: <trưởng team team X> hoặc trưởng đơn vị.", hoặc
  - "Phiên bản <n> không thay đổi giá so với phiên bản đã duyệt nên được duyệt tự động."
- **Errors:** danh sách thông báo BR-42, BR-43, BR-44, BR-14.
- **Rules applied:** BR-14, BR-28, BR-30, BR-35, BR-42, BR-43, BR-44, BR-53, BR-170, BR-174 (thêm 2026-12-09), BR-194 (thêm 2026-12-18), BR-205, BR-206 (thêm 2026-12-22), BR-207, BR-208 (thêm 2026-12-22 (b))

### UC-21: Duyệt costsheet
- **Actor:** Trưởng team (team của phiếu), Trưởng đơn vị
- **Preconditions:** Chờ duyệt; người duyệt có quyền theo BR-53.
- **Main flow:** xem phiếu, kể cả các ô tô màu (BR-14, BR-46, BR-28); bấm "Duyệt" -> Đã duyệt; ghi người, lúc duyệt.
  (thêm 2026-12-09) Phiếu có OC -> tự chốt đơn theo BR-170 (OC đã chốt ở costsheet khác -> giữ Đã duyệt và nhắc Sales).
- **Output:** "Đã duyệt costsheet <số> v<n>." (có OC: "Đã duyệt và chốt đơn costsheet <số> v<n> với OC <OC>.")
- **Rules applied:** BR-32, BR-53, BR-170 (thêm 2026-12-09)

### UC-22: Trả lại costsheet
- **Actor:** Trưởng team, Trưởng đơn vị
- **Preconditions:** Chờ duyệt.
- **Input:** lý do (bắt buộc).
- **Main flow:** chuyển Trả lại; lưu lý do.
- **Output:** "Đã trả lại costsheet <số> v<n>."
- **Errors:** "Vui lòng nhập lý do trả lại."
- **Rules applied:** BR-33, BR-53

### UC-23: Tạo phiên bản mới
- **Actor:** Sales (chủ phiếu), Trưởng team (chủ phiếu)
- **Preconditions:** phiên bản mới nhất ở trạng thái Đã duyệt hoặc Đã chốt đơn.
- **Main flow:**
  1. Tạo phiên bản n+1 ở trạng thái Nháp, chép mọi ô nhập.
  2. Ngày tính giá giữ nguyên; sales sửa được.
  3. Phiên bản n giữ nguyên trạng thái tới khi phiên bản n+1 được duyệt; khi đó phiên bản n chuyển Đã thay thế.
- **Output:** "Đã tạo phiên bản <n+1> của costsheet <số>."
- **Rules applied:** BR-35, BR-37

### UC-24: Nhập / sửa OC và chốt đơn
(sửa 2026-12-09: gom "Lưu OC" và "Chốt đơn" thành 1 nút "Lưu OC"; trước đây có nút "Chốt đơn" riêng và chỉ kiểm trùng OC khi chốt đơn)
- **Actor:** Sales (chủ phiếu), Trưởng team (chủ phiếu), SO (BR-85)
- **Input:** số OC.
- **Main flow:**
  1. Kiểm tra BR-40 và BR-169 (OC chưa thuộc costsheet khác).
  2. Ở Nháp / Trả lại / Chờ duyệt: lưu OC, không cần duyệt lại (BR-35).
  3. Ở Đã duyệt: hỏi lại "Lưu OC và chốt đơn costsheet <số> v<n> với OC <OC>? Sau khi chốt, phiếu không hủy được." -> lưu OC và chuyển Đã chốt đơn (BR-170). Không còn nút "Chốt đơn" riêng.
  4. Ở Đã chốt đơn vẫn được sửa OC (ghi lịch sử "Sửa OC"), không để trống được.
- **Output:** Nháp / Trả lại / Chờ duyệt / Đã chốt đơn: "Đã lưu OC <OC> cho costsheet <số> v<n>."; Đã duyệt: "Đã lưu OC <OC> và chốt đơn costsheet <số>."
- **Errors:** BR-40, BR-169; ô OC trống ở Đã duyệt / Đã chốt đơn: "Cần nhập OC trước khi chốt đơn."
- **Rules applied:** BR-35, BR-36, BR-40, BR-169, BR-170

### UC-25: Hủy costsheet
- **Actor:** Sales (chủ phiếu), Trưởng team (chủ phiếu)
- **Preconditions:** trạng thái khác Đã chốt đơn, Hủy, Đã thay thế.
- **Input:** lý do (bắt buộc).
- **Main flow:** chuyển Hủy; phiếu chỉ còn xem / sao chép.
- **Output:** "Đã hủy costsheet <số> v<n>."
- **Errors:** "Vui lòng nhập lý do hủy." / "Costsheet đã chốt đơn không hủy được."
- **Rules applied:** BR-36

### UC-26: In nhãn thông số vải
- **Actor:** Sales, Trưởng team, Trưởng đơn vị, SO, PD
- **Trigger:** "In nhãn" trên costsheet (mã vải của phiếu), hoặc trên màn hình mã vải (nhập 1-4 mã vải).
- **Input:** mã vải, REMARK cho từng nhãn (không bắt buộc).
- **Output:** file F-07 `nhan-<tcfno đầu tiên>.docx`, tối đa 4 nhãn trên 1 trang.
- **Errors:** "Mã vải <tcfno> chưa có trong dữ liệu gốc."
- **Rules applied:** BR-75

### UC-27: Danh sách costsheet
- **Actor:** mọi vai trò (theo BR-52)
- **Input:** từ khóa (số costsheet, mã vải, OC, style), trạng thái, team, sales, khách hàng, nhà máy nhuộm, loại đơn,
  loại giá, khoảng ngày tính giá, "chỉ phiên bản mới nhất" (mặc định bật), "chỉ dưới ngưỡng GP / OP", "OC trùng" (thêm 2026-12-09, BR-176, mặc định tắt).
- **Output:** bảng ở Màn hình 1, kèm số liệu tổng hợp.
- **Rules applied:** BR-28, BR-52, BR-175, BR-176

### UC-28: Xuất danh sách costsheet ra Excel
- **Actor:** như UC-27
- **Output:** file F-08 `danh-sach-costsheet-<YYYYMMDD>.xlsx` theo bộ lọc đang chọn.

### UC-29: Xem costsheet
- **Actor:** mọi vai trò (theo BR-52)
- **Output:** toàn bộ costsheet (chỉ đọc nếu không được sửa), các phiên bản, lịch sử 4.19, các ô tô màu.
- **Rules applied:** BR-14, BR-28, BR-38, BR-39, BR-46, BR-52, BR-105 (thêm 2026-11-30: dòng Quy trình chuẩn ở thẻ Nhuộm)

### UC-30: Việc chờ tôi
- **Actor:** mọi vai trò
- **Output:**
  - Người duyệt: costsheet Chờ duyệt thuộc quyền duyệt.
  - Sales: phiếu của mình ở trạng thái Trả lại; phiếu Đã duyệt chưa có OC; phiếu Nháp có giá sợi hết hiệu lực
    (BR-44).
  - SO: tháng hiện tại chưa có tỷ giá; mã vải thiếu sợi.
  - (sửa 2026-11-27) Bảng Chờ tôi duyệt và Phiếu gia công chờ tôi duyệt có thêm các cột của Màn hình 3 (BR-101,
    BR-103), duyệt nhiều phiếu (UC-47, UC-48) và trả lại ngay trên bảng (UC-22).
- **Rules applied:** BR-44, BR-53, BR-101, BR-103 (thêm 2026-11-27)

### UC-31: Xem danh sách tỷ giá
- **Actor:** SO
- **Output:** các tháng đã nhập (Tháng, Năm, Tỷ giá, Người cập nhật, Lúc cập nhật), mới nhất trên cùng.

### UC-32: Xem các bộ tham số chung
- **Actor:** SO, Sales, Trưởng team, Trưởng đơn vị
- **Output:** danh sách bộ tham số theo ngày hiệu lực và giá trị của bộ mới nhất (điền sẵn form UC-09).

### UC-33: Xem hệ số theo mã hàng
- **Actor:** SO
- **Output:** bảng 4.7.

### UC-34: Xem ngày lễ
- **Actor:** SO
- **Output:** bảng 4.8.

### UC-35: Tra cứu khách hàng
- **Actor:** SO, Sales, Trưởng team, Trưởng đơn vị
- **Input:** từ khóa.
- **Output:** bảng 4.9.

### UC-36: Xem trước danh sách khách hàng (chưa lưu)
- **Actor:** SO
- **Input:** file F-06.
- **Main flow:** bước 1-3 của UC-12, không lưu.
- **Output:** danh sách (tên, mã KH, team, kết quả: thêm / trùng).
- **Rules applied:** BR-50, BR-70

### UC-37: Kiểm tra bộ định mức (chưa lưu)
- **Actor:** SO
- **Input:** file F-05, ngày hiệu lực.
- **Main flow:** bước 1-2 của UC-07, không lưu.
- **Output:** số dòng từng sheet, ô thay đổi so với bộ đang hiệu lực, danh sách lỗi.
- **Rules applied:** BR-63, BR-64, BR-70

### UC-38: Lấy danh mục cho costsheet
- **Actor:** Sales, Trưởng team, Trưởng đơn vị, SO
- **Output:** khách hàng đang dùng, các danh sách chọn (4.5.6, 4.5.12, loại vải, cấp màu…), vai trò và team của người
  đang đăng nhập.

### UC-39: Xem lịch sử cập nhật dữ liệu vải
- **Actor:** SO
- **Output:** 5 lần cập nhật gần nhất (4.3).

### UC-40: Tạo phiếu gia công nhuộm (thêm 2026-11-25)
- **Actor:** Sales, Trưởng team, SO (sửa 2026-12-22 (c): Sales / Trưởng team phải thuộc team Gia công nhuộm GCN, BR-209, BR-210; SO như cũ)
- **Trigger:** Màn hình 8, bấm "Tạo phiếu gia công".
- **Input:** khách hàng, số hợp đồng, đơn vị gia công (mặc định TCDN), ngày tính giá.
- **Main flow:** kiểm tra BR-61, BR-62; tạo phiếu Nháp số mới (BR-96) với 1 dòng trống; team như BR-51.
- **Output:** phiếu Nháp mở trên Màn hình 8.
- **Rules applied:** BR-51, BR-61, BR-62, BR-96, BR-209, BR-210 (thêm 2026-12-22 (c))

### UC-41: Tính phiếu gia công nhuộm (thêm 2026-11-25)
- **Actor:** Sales, Trưởng team, SO
- **Trigger:** tự chạy mỗi khi sửa một ô (như UC-16), và khi lưu.
- **Main flow:** lấy tỷ giá, bộ định mức, bộ tham số theo ngày tính giá; tính từng dòng theo BR-92..BR-94; tính tổng
  BR-95; lập cảnh báo.
- **Output:** kết quả 4.23 (chưa lưu, hiện "Có thay đổi chưa lưu").
- **Rules applied:** BR-25, BR-26, BR-61, BR-62, BR-92, BR-93, BR-94, BR-95, BR-105 (thêm 2026-11-30: dòng Quy trình
  chuẩn ở Chi tiết dòng)

### UC-42: Lưu nháp phiếu gia công nhuộm (thêm 2026-11-25)
- **Actor:** chủ phiếu, SO
- **Main flow:** kiểm tra BR-97 (dữ liệu dòng hợp lệ); tính (UC-41); lưu phiếu, dòng, kết quả; phiếu Trả lại chuyển về Nháp.
- **Rules applied:** BR-31, BR-34, BR-97

### UC-43: Gửi duyệt / duyệt / trả lại / hủy phiếu gia công nhuộm (thêm 2026-11-25)
- **Actor:** chủ phiếu (gửi, hủy); người duyệt theo BR-53 (duyệt, trả lại)
- **Main flow:** gửi duyệt khi đủ dữ liệu (BR-98) -> Chờ duyệt; duyệt / trả lại (lý do) / hủy (lý do) **cho cả phiếu 1 lần**;
  phiếu Chờ duyệt, Đã duyệt, Hủy không tính lại, giữ số đã lưu.
- **Rules applied:** BR-32, BR-33, BR-36 (phần lý do hủy), BR-52, BR-53, BR-98, BR-99, BR-164 (thêm 2026-12-08: nút "Không duyệt" = trả lại)

### UC-44: Danh sách phiếu gia công nhuộm (thêm 2026-11-25)
- **Actor:** Sales, Trưởng team, Trưởng đơn vị, SO
- **Output:** các phiếu được phép xem (BR-52): Số phiếu, Ngày tính giá, Khách hàng, Số hợp đồng, Đơn vị gia công, Số dòng,
  Tổng số lượng, Tổng giá GC, GP, %GP, Trạng thái, Sales, Người duyệt; lọc theo từ khóa (số phiếu / hợp đồng / mã hàng /
  OC), trạng thái, khách hàng, khoảng ngày.
- **Rules applied:** BR-52

### UC-45: Sao chép phiếu gia công nhuộm (thêm 2026-11-25)
- **Actor:** Sales, Trưởng team, SO (sửa 2026-12-22 (c): như UC-40 – team GCN hoặc SO; phiếu sao chép thuộc team của người sao chép, BR-210)
- **Main flow:** tạo phiếu Nháp mới (số mới BR-96, ngày tính giá hôm nay) với đầu phiếu và mọi dòng của phiếu gốc; tính lại.
- **Rules applied:** BR-96

### UC-46: Xuất bảng giá gia công nhuộm ra Excel (thêm 2026-11-25)
- **Actor:** ai xem được phiếu
- **Output:** file F-09 `gia-cong-<số phiếu>.xlsx` theo kết quả đang hiện.

### UC-47: Duyệt nhiều costsheet một lần (thêm 2026-11-27)
- **Actor:** Trưởng team, Trưởng đơn vị, SO (theo BR-53)
- **Trigger:** ở Màn hình 3, bảng "Chờ tôi duyệt", tick một hoặc nhiều phiếu rồi bấm "Duyệt các phiếu đã chọn".
- **Main flow:**
  1. App hiện hộp xác nhận: số phiếu, từng phiếu với GP%, OP%; các phiếu có "Cần chú ý" (BR-101) được liệt kê riêng ở
     đầu hộp.
  2. Người duyệt bấm "Duyệt"; mỗi phiếu được duyệt như UC-21 (kiểm tra BR-53, trạng thái Chờ duyệt; ghi người, lúc
     duyệt, lịch sử "Duyệt"; phiên bản cũ chuyển Đã thay thế theo BR-37). (sửa 2026-12-24: có phiếu GP dưới ngưỡng thì
     hộp ở bước 1 là cửa sổ cảnh báo của UC-110)
  3. Phiếu không duyệt được thì bỏ qua, các phiếu khác vẫn được duyệt (BR-102).
- **Output:** "Đã duyệt N costsheet." và, nếu có, từng dòng "Không duyệt được <số> v<n>: <lý do>."
- **Rules applied:** BR-37, BR-53, BR-101, BR-102

### UC-48: Duyệt nhiều phiếu gia công nhuộm một lần (thêm 2026-11-27)
- **Actor:** như UC-47 (BR-99)
- **Trigger:** ở Màn hình 3, bảng "Phiếu gia công chờ tôi duyệt", tick một hoặc nhiều phiếu rồi bấm "Duyệt các phiếu đã
  chọn".
- **Main flow:** như UC-47; mỗi phiếu được duyệt như UC-43 (duyệt); hộp xác nhận ghi %GP từng phiếu, liệt kê riêng phiếu
  có "Cần chú ý". (sửa 2026-12-24: có phiếu %GP dưới ngưỡng thì theo UC-110)
- **Output:** "Đã duyệt N phiếu gia công." và, nếu có, từng dòng "Không duyệt được <số phiếu>: <lý do>."
- **Rules applied:** BR-99, BR-101, BR-102

### UC-49: Rút lại costsheet đang chờ duyệt (thêm 2026-11-30)
- **Actor:** chủ phiếu (Sales, Trưởng team lập phiếu), SO (BR-85)
- **Preconditions:** phiếu ở trạng thái Chờ duyệt (chưa được duyệt / trả lại).
- **Trigger:** ở Màn hình 2, bấm "Rút lại" ở thanh nút; hộp xác nhận "Rút costsheet <số> v<n> về Nháp để sửa?" có ô "Lý do
  rút lại" (không bắt buộc), nút "Rút lại" / "Không".
- **Main flow:**
  1. Kiểm tra BR-104.
  2. Phiếu chuyển Nháp, giữ số phiếu, phiên bản và mọi ô đã nhập; tính lại như phiếu Nháp (BR-39 không còn giữ số).
  3. Ghi lịch sử "Rút lại" (người, lúc, lý do nếu có).
  4. Phiếu không còn trong bảng "Chờ tôi duyệt" của người duyệt (Màn hình 3).
- **Output:** "Đã rút costsheet <số> v<n> về Nháp."
- **Errors:** BR-104.
- **Rules applied:** BR-30, BR-37, BR-85, BR-104

### UC-50: Rút lại phiếu gia công nhuộm đang chờ duyệt (thêm 2026-11-30)
- **Actor:** chủ phiếu, SO (BR-99)
- **Preconditions:** phiếu gia công ở trạng thái Chờ duyệt.
- **Trigger:** ở Màn hình 8, bấm "Rút lại"; hộp xác nhận "Rút phiếu gia công <số> về Nháp để sửa?", nút "Rút lại" /
  "Không" (không có ô lý do vì phiếu gia công không có lịch sử thao tác).
- **Main flow:** như UC-49 bước 1, 2 và 4.
- **Output:** "Đã rút phiếu gia công <số> về Nháp."
- **Errors:** BR-104.
- **Rules applied:** BR-99, BR-104

### UC-51: Lấy quy trình nhuộm chuẩn theo bộ định mức (thêm 2026-11-30)
- **Actor:** mọi vai trò xem được costsheet / phiếu gia công nhuộm (như UC-29)
- **Trigger:** mở thẻ Nhuộm (Màn hình 2) hoặc Phiếu gia công nhuộm (Màn hình 8).
- **Input:** mã bộ định mức của phiếu (trống hoặc không tìm thấy = bộ đang có hiệu lực hôm nay).
- **Output:** nguyên liệu nhuộm TCDN -> chuỗi Quy trình chuẩn (BR-105). Chỉ xem, không ghi gì.
- **Rules applied:** BR-62, BR-105

### UC-52: Kiểm tra file quy trình ngành (chưa lưu) (thêm 2026-11-30)
- **Actor:** SO, Ngành Nhuộm TCDN (sửa 2026-12-02)
- **Input:** file F-10.
- **Main flow:** đọc mọi sheet có đủ cột (BR-106); đếm dòng lưu được, dòng bỏ qua (thiếu mã hàng hoặc quy trình), số mã
  hàng, số OC; ghép tên công đoạn (BR-108) và liệt kê các tên chưa ghép được.
- **Output:** bản xem trước (các con số trên, 20 dòng đầu, tên chưa ghép được). Không lưu gì.
- **Errors:** BR-70, BR-106.
- **Rules applied:** BR-70, BR-106, BR-108

### UC-53: Lưu file quy trình ngành (thêm 2026-11-30)
- **Actor:** SO, Ngành Nhuộm TCDN (sửa 2026-12-02)
- **Main flow:** chạy lại UC-52; lưu lần tải 4.26 và các dòng 4.25. Lần tải mới thành lần đang dùng; lần cũ giữ lại.
- **Output:** "Đã lưu quy trình ngành: <n> dòng, <m> mã hàng."
- **Rules applied:** BR-106

### UC-54: Xem Process reference của mã hàng (thêm 2026-11-30)
- **Actor:** mọi vai trò xem được costsheet / phiếu gia công (như UC-29)
- **Trigger:** mở thẻ Nhuộm (Màn hình 2) hoặc Chi tiết dòng (Màn hình 8) của nhà máy TCDN.
- **Input:** mã vải (costsheet) hoặc mã hàng (dòng phiếu gia công), Số OC (nếu có).
- **Output:** các quy trình của ngành cho mã đó (BR-107). Chỉ xem.
- **Rules applied:** BR-107, BR-108

### UC-55: Lấy công đoạn từ Process reference (thêm 2026-11-30)
- **Actor:** Sales, Trưởng team, SO (người đang sửa được phiếu)
- **Trigger:** bấm "Lấy công đoạn từ Process reference" ở thẻ Nhuộm / Chi tiết dòng.
- **Main flow:** lấy quy trình hiện đầu tiên của UC-54; ghép tên (BR-108); trừ các công đoạn đã có trong quy trình chuẩn
  của nguyên liệu (BR-105); thêm phần còn lại vào bảng Công đoạn ngoài quy trình và Tính năng đặc biệt (BR-109).
- **Output:** bảng đã điền (chưa lưu, "Có thay đổi chưa lưu") + thông báo BR-109.
- **Rules applied:** BR-105, BR-107, BR-108, BR-109

### UC-56: Danh sách chờ ngành kiểm (thêm 2026-12-02)
- **Actor:** Ngành Nhuộm HCM, Ngành Nhuộm TCDN, SO (BR-110)
- **Input:** ngành (khi người dùng có 2 vai trò ngành), bộ lọc: trạng thái ngành, khách hàng, Sales, khoảng ngày gửi duyệt,
  từ khóa (số phiếu, mã vải, OC).
- **Main flow:** lấy costsheet có nhà máy nhuộm = ngành, hình thức bán có nhuộm, trạng thái Chờ duyệt / Đã duyệt / Đã
  chốt đơn (BR-110); và các dòng phiếu gia công nhuộm có đơn vị gia công = ngành, phiếu ở các trạng thái đó; gắn trạng thái
  ngành (BR-111) và chỗ lệch (BR-112).
- **Output:** bảng phiếu / dòng (Màn hình 9), mặc định "Chờ kiểm".
- **Rules applied:** BR-110, BR-111, BR-112

### UC-57: Ngành xem chi tiết và duyệt (thêm 2026-12-02)
- **Actor:** như UC-56
- **Main flow:** chọn 1 phiếu / dòng -> app hiện phần nhuộm Sales đã nhập, quy trình thật của OC (BR-114) và chỗ lệch
  (BR-112) -> "Duyệt" -> lưu 4.27 kết quả Đã duyệt. Không đổi trạng thái phiếu.
- **Output:** "Đã duyệt phần Nhuộm <ngành> của <số phiếu>."
- **Rules applied:** BR-110, BR-111, BR-112

### UC-58: Ngành từ chối (thêm 2026-12-02)
- **Actor:** như UC-56
- **Input:** lý do (≥ 5 ký tự).
- **Main flow:** lưu 4.27 kết quả Từ chối; theo BR-113 phiếu Chờ duyệt chuyển "Trả lại", phiếu đã duyệt / chốt đơn giữ
  nguyên và Sales nhận việc tạo phiên bản mới.
- **Output:** "Đã từ chối <số phiếu>, Sales đã nhận lý do."
- **Errors:** "Vui lòng nhập lý do từ chối (ít nhất 5 ký tự)."
- **Rules applied:** BR-111, BR-113

### UC-59: Tìm phiếu theo Số OC (thêm 2026-12-02)
- **Actor:** như UC-56
- **Input:** Số OC.
- **Main flow:** tìm costsheet / dòng phiếu gia công có OC này (BR-114), mọi trạng thái trừ Hủy / Đã thay thế. Có phiếu
  Chờ duyệt trở đi -> mở chi tiết (UC-57). Chỉ có phiếu Nháp / Trả lại -> "Sales <tên> chưa gửi duyệt phiếu <số>", nút
  "Nhắc Sales" (UC-60). Không có -> "Chưa có phiếu nào mang OC này", nút "Yêu cầu Sales tính giá" (UC-60).
- **Rules applied:** BR-114, BR-115

### UC-60: Gửi yêu cầu Sales (thêm 2026-12-02)
- **Actor:** như UC-56
- **Input:** loại yêu cầu (BR-115); OC, mã hàng, khách hàng (khi "Tính giá cho OC") hoặc phiếu (khi "Nhập OC cho phiếu");
  Sales (gợi ý BR-118, đổi được); lời nhắn.
- **Main flow:** lưu 4.28 "Chờ Sales". Sales thấy yêu cầu ở Việc chờ tôi, mục "Ngành yêu cầu".
  (thêm 2026-12-09, BR-172) Gửi từ bảng "OC chưa có đơn giá" của báo cáo doanh thu: mỗi dòng có ô chọn Sales điền sẵn Sales gợi ý; gửi nhiều dòng cùng lúc thì mỗi dòng thành 1 yêu cầu cho đúng Sales của dòng đó. Ngành Dệt HCM cũng gửi được.
- **Output:** "Đã gửi yêu cầu <số yêu cầu> cho <Sales>." (gửi nhiều dòng: "Đã gửi <n> yêu cầu cho <k> Sales.")
- **Errors:** "Vui lòng chọn Sales nhận yêu cầu." / "Vui lòng nhập Số OC." / "Dòng <OC>: vui lòng chọn Sales nhận yêu cầu." (thêm 2026-12-09)
- **Rules applied:** BR-115, BR-118, BR-172

### UC-61: Kiểm tra file OC ngành (chưa lưu) (thêm 2026-12-02)
- **Actor:** như UC-56
- **Input:** file F-11.
- **Main flow:** đọc file (BR-116); ghép từng OC với phiếu (BR-114); tính chỗ lệch (BR-112).
- **Output:** số dòng, số ghép được / không ghép được; 2 bảng xem trước. Không lưu gì.
- **Errors:** BR-70, BR-116.
- **Rules applied:** BR-112, BR-114, BR-116, BR-118

### UC-62: Lưu file OC ngành (thêm 2026-12-02)
- **Actor:** như UC-56
- **Main flow:** chạy lại UC-61; lưu 4.29 (các dòng có mã hàng và quy trình của ngành Nhuộm TCDN dùng luôn cho Process reference, BR-107).
- **Output:** "Đã lưu file OC: <n> dòng, ghép được <m> phiếu, <k> OC chưa có phiếu." Bảng ghép được và bảng chưa ghép được
  (Màn hình 9, thẻ "Từ file OC").
- **Rules applied:** BR-114, BR-116

### UC-63: Duyệt hàng loạt từ file OC (thêm 2026-12-02)
- **Actor:** như UC-56
- **Input:** bảng ghép được của 1 lần tải; các dòng ngành đánh "Từ chối" + lý do.
- **Main flow:** hộp thoại "Từ chối <a> phiếu, duyệt <b> phiếu còn lại?" -> các dòng Từ chối chạy UC-58, các dòng còn lại
  đang "Chờ kiểm" chạy UC-57 (BR-117).
- **Output:** "Đã duyệt <b> phiếu, từ chối <a> phiếu."
- **Errors:** dòng Từ chối thiếu lý do -> "Dòng <n>: vui lòng nhập lý do từ chối." (không làm gì cả).
- **Rules applied:** BR-113, BR-117

### UC-64: Danh sách yêu cầu Sales và xuất Excel (thêm 2026-12-02)
- **Actor:** như UC-56 (Sales xem yêu cầu của mình ở UC-30)
- **Main flow:** bảng 4.28 lọc theo trạng thái, Sales, khoảng ngày; "Đóng yêu cầu" (ngành tự đóng, ví dụ OC hủy); "Xuất
  Excel" (F-12) cho bảng đang xem ở Màn hình 9 hoặc 10.
- **Rules applied:** BR-115

### UC-65: Tính báo cáo doanh thu ngành (thêm 2026-12-02)
- **Actor:** Ngành Nhuộm HCM, Ngành Nhuộm TCDN, Ngành Dệt HCM (ngành của mình), SO (mọi ngành)
- **Input:** ngành, tháng / năm, file F-13.
- **Main flow:** đọc file (BR-120); ghép từng OC với phiếu (BR-120); lấy đơn giá đ/m từng khoản của ngành (BR-120); tính
  thành tiền, chênh lệch gia công (BR-122), loại hàng (BR-121); bước "Kiểm tra" chỉ xem trước, "Lưu báo cáo" lưu 4.30
  (thay báo cáo Nháp cùng tháng; báo cáo Đã chốt thì không cho). (thêm 2026-12-28) Trước khi lưu, kiểm tra người nhận
  email (UC-113).
- **Output:** "Đã lưu báo cáo doanh thu <ngành> tháng <MM>/<YYYY>: <n> OC, ghép được <m>, <k> OC chưa có đơn giá."
- **Errors:** BR-120, BR-124, BR-70.
- **Rules applied:** BR-119..BR-124, BR-171 (thêm 2026-12-09), BR-195, BR-196, BR-198, BR-199, BR-200 (thêm 2026-12-21), BR-212, BR-213, BR-214, BR-215 (thêm 2026-12-22 (d), ngành Dệt HCM)
- **Errors (thêm 2026-12-22 (d)):** BR-213.

### UC-66: Xem báo cáo doanh thu ngành (thêm 2026-12-02)
- **Actor:** như UC-65
- **Main flow:** chọn ngành, tháng -> ô tổng (BR-122), bảng chi tiết, bảng OC chưa có đơn giá (nút gửi yêu cầu Sales, UC-60).
  (thêm 2026-12-09) Báo cáo Nháp có OC trước đây chưa có đơn giá nay đã có phiếu -> dòng nhắc và nút "Tính lại báo cáo" (UC-101, BR-173).
  (thêm 2026-12-21) Bảng chi tiết có cột Trạng thái phiếu, Ngành kiểm, Chỗ lệch, Nhuộm?, GC?; ô lọc "Chỉ dòng lệch" và
  "Ngành kiểm"; ngành duyệt / từ chối ngay trên bảng (UC-105).
- **Rules applied:** BR-119, BR-122, BR-173, BR-197, BR-198, BR-202, BR-203 (thêm 2026-12-21), BR-214, BR-215 (thêm 2026-12-22 (d): báo cáo Dệt HCM có cột ĐVT, Giá nhận GC, ô tổng Sản lượng dệt (m) và Sản lượng GC công đoạn (kg), Chỗ lệch)

### UC-67: Chốt tháng (thêm 2026-12-02)
- **Actor:** như UC-65
- **Main flow:** hỏi lại -> báo cáo thành "Đã chốt" (BR-124). (sửa 2026-12-28: cửa sổ hỏi lại có danh sách người nhận,
  UC-113; chốt xong gửi email bản chính thức, BR-229; trước đây không gửi email)
- **Output:** "Đã chốt báo cáo doanh thu <ngành> tháng <MM>/<YYYY>."

### UC-68: Xuất Excel báo cáo doanh thu ngành (thêm 2026-12-02)
- **Actor:** như UC-65
- **Output:** file F-14 `BCDT-<ngành>-T<MM>-<YYYY>.xlsx`. (sửa 2026-12-21: bố cục theo BR-201) (sửa 2026-12-22 (d): báo cáo Dệt HCM theo BR-216)

### UC-69: Kiểm tra file costsheet Excel (chưa lưu) (thêm 2026-12-02)
- **Actor:** như UC-15 (Sales, Trưởng team, SO)
- **Trigger:** Màn hình 1, bấm "Tải costsheet từ Excel", chọn file F-15 và Loại giá, bấm "Kiểm tra file". (sửa 2026-12-10, BR-185: ô Loại giá được điền sẵn theo ô F&I của file, Sales đổi được; trước đây Sales tự chọn)
- **Main flow:** nhận mẫu file và nhà máy (BR-127); đọc các ô (BR-128); kiểm tra (BR-129); tính thử như UC-15 + UC-16 (chưa
  lưu) và lập bảng so sánh (BR-130).
- **Output:** thông tin đầu phiếu đọc được (khách hàng, mã vải, số mét, nhà máy…), số dòng sợi / Se / cone / công đoạn nhuộm
  đọc được, bảng so sánh Excel – App; hoặc danh sách lỗi (không có nút tạo phiếu).
- **Errors:** BR-127, BR-129.
- **Sửa 2026-12-30 (BR-242):** phần lớn lỗi không chặn nữa, hiện thành danh sách "Sẽ cần điều chỉnh trên phiếu" và vẫn có nút tạo phiếu.
- **Rules applied:** BR-241, BR-242, BR-127..BR-130, BR-160 (thêm 2026-12-08: đọc thuế cột N), BR-161 (khách hàng chọn trên khung tải), BR-194 (thêm 2026-12-18: giá sợi theo hình thức bán)

### UC-70: Tạo costsheet nháp từ file Excel (thêm 2026-12-02)
- **Actor:** như UC-69
- **Trigger:** sau UC-69 không có lỗi, bấm "Tạo phiếu nháp". (sửa 2026-12-30, BR-242: có mục cần điều chỉnh vẫn bấm được)
- **Main flow:** như UC-15 bước 1-5 với các ô đọc từ file (BR-128) thay cho Sales gõ: tạo Nháp v1, số costsheet mới (BR-41),
  tính (UC-16); lưu 4.31 với bảng so sánh (BR-130); lịch sử phiếu ghi như tạo tay.
- **Output:** "Đã tạo costsheet <số> (Nháp) từ file <tên file>." và mở Màn hình 2 của phiếu đó.
- **Errors:** như UC-69 (file được kiểm lại khi bấm).
- **Rules applied:** BR-41, BR-127..BR-130, BR-161 và các quy tắc của UC-15 / UC-16

### UC-71: Xem so sánh với file Excel (thêm 2026-12-02)
- **Actor:** ai xem được phiếu (UC-29)
- **Main flow:** Màn hình 2, phiếu tạo từ file: phần "So sánh với file Excel" hiện tên file, người tải, ngày tải và bảng
  4.31a lúc tạo. Phiên bản sau (UC-23) và bản sao (UC-19) không mang theo bảng này.
- **Rules applied:** BR-130

### UC-72: Kiểm tra file đơn giá hóa chất (chưa lưu) (thêm 2026-12-03)
- **Actor:** SO
- **Input:** file F-16, ngày hiệu lực, tỷ giá (mặc định tỷ giá tháng của ngày hiệu lực).
- **Main flow:** đọc file (BR-132); điền loại tiền còn trống; so với bảng đang hiệu lực (số hóa chất mới / bỏ / đổi giá).
- **Output:** số dòng, số dòng USD, số hóa chất đổi giá; bảng xem trước; các báo giá đã duyệt dùng hóa chất đổi giá (số
  dòng). Không lưu gì.
- **Errors:** BR-70, BR-132.
- **Rules applied:** BR-132

### UC-73: Lưu bảng đơn giá hóa chất (thêm 2026-12-03)
- **Actor:** SO
- **Main flow:** chạy lại UC-72; lưu 4.32 (giữ các bảng cũ).
- **Output:** "Đã lưu bảng đơn giá hóa chất <mã>: <n> hóa chất, hiệu lực từ <ngày>."
- **Rules applied:** BR-132

### UC-74: Xem bảng đơn giá hóa chất (thêm 2026-12-03)
- **Actor:** SO, 3 vai trò TCDN (4.33 / 4.34), Sales (chỉ xem)
- **Main flow:** chọn bảng (mặc định bảng đang hiệu lực); bảng hóa chất lọc theo tên / nhà cung cấp / loại tiền; "Tải file
  mẫu" (F-16 điền sẵn bảng đang xem); hóa chất pha (SO sửa).
- **Rules applied:** BR-132

### UC-75: Tải báo giá hóa chất từ file (thêm 2026-12-03)
- **Actor:** Người báo giá hóa chất, SO
- **Input:** file F-17.
- **Main flow:** "Kiểm tra" đọc 4 sheet (BR-137, BR-146), tính giá từng mã theo bảng đơn giá hóa chất đang hiệu lực (BR-133..
  BR-136), lập danh sách khác biệt với giá trong file (cột BZ / P / N / I); "Lưu" tạo các dòng 4.33 **Đã duyệt** (nguồn "File
  ban đầu", giữ mã cũ). Mã đã có trên app thì bỏ qua (không ghi đè).
- **Output:** "Đã tải <n> dòng giá: Coating <a>, Santa <b>, Bonding <c>, Tính năng đặc biệt <d>; <k> dòng khác giá file;
  <m> dòng Santa chưa đủ toa."; bảng khác giá (Mã, Giá file, Giá app, Chênh lệch, Lý do) và bảng khách hàng chưa ghép được.
- **Errors:** BR-70; khách hàng chưa ghép được -> phải chọn trước khi lưu (BR-146).
- **Rules applied:** BR-133..BR-137, BR-146

### UC-76: Lập / sửa báo giá hóa chất (thêm 2026-12-03)
- **Actor:** Người báo giá hóa chất, SO
- **Input:** 4.33 (loại, khách hàng, tên SY, gia công / tính năng, quy trình, toa / lớp keo …); có thể mở từ 1 yêu cầu báo
  giá (UC-88, điền sẵn).
- **Main flow:** tính giá ngay khi đổi ô (BR-133..BR-136); "Lưu nháp"; sửa dòng Đã duyệt -> tạo phiên bản mới Nháp cùng mã,
  phiên bản cũ vẫn dùng đến khi bản mới được duyệt (BR-137).
- **Output:** "Đã lưu <mã> (Nháp)."
- **Rules applied:** BR-133..BR-138

### UC-77: Gửi duyệt báo giá hóa chất / báo giá từng mặt hàng (thêm 2026-12-03)
- **Actor:** người lập (UC-76 / UC-82), SO
- **Main flow:** kiểm đủ (BR-135, BR-141); Nháp / Trả lại -> Chờ duyệt; trưởng ngành thấy ở Việc chờ tôi.
- **Output:** "Đã gửi duyệt <mã>."
- **Rules applied:** BR-138, BR-141

### UC-78: Trưởng ngành duyệt / trả lại / ngưng dùng (thêm 2026-12-03)
- **Actor:** Trưởng ngành TCDN, SO
- **Main flow:** chọn 1 hoặc nhiều dòng Chờ duyệt -> "Duyệt" (yêu cầu báo giá gắn kèm thành "Đã có giá" và giá tự điền vào
  phiếu, BR-144) hoặc "Trả lại" kèm lý do; dòng Đã duyệt -> "Ngưng dùng" (hỏi lại) để Sales không chọn được nữa.
- **Output:** "Đã duyệt <n> báo giá." / "Đã trả lại <mã>." / "Đã ngưng dùng <mã>."
- **Errors:** "Vui lòng nhập lý do trả lại."
- **Rules applied:** BR-138, BR-141, BR-144, BR-145

### UC-79: Tính lại theo bảng đơn giá hóa chất mới (thêm 2026-12-03)
- **Actor:** Người báo giá hóa chất / quy trình, SO
- **Main flow:** chọn các báo giá Đã duyệt -> "Tính lại theo giá mới": bảng Mã, Giá đang duyệt, Giá theo bảng mới, Chênh
  lệch, %; tick các dòng cần cập nhật -> tạo phiên bản mới Chờ duyệt (BR-139).
- **Output:** "Đã tạo <n> phiên bản mới chờ duyệt."
- **Rules applied:** BR-139

### UC-80: Danh sách báo giá hóa chất (thêm 2026-12-03)
- **Actor:** 3 vai trò TCDN, SO, Sales (chỉ dòng Đã duyệt)
- **Main flow:** lọc loại, tên SY, khách hàng, gia công / tính năng, trạng thái, mã; xem chi tiết 1 dòng (toa, lớp keo,
  lịch sử phiên bản); "Xuất Excel" (bảng đang xem).
- **Rules applied:** BR-137, BR-145

### UC-81: Lập phiếu "Báo giá cho Sales" (thêm 2026-12-03)
- **Actor:** Người báo giá hóa chất, SO
- **Input:** số đơn hàng, khách hàng, mã hàng, sản lượng + đơn vị (mét / yard), quy trình, các mã dòng giá (tối đa 10).
- **Main flow:** app lấy loại, gia công, giá từng mã (chỉ Đã duyệt), đổi USD và yard (BR-136); "Xuất Excel" F-18. Không lưu.
- **Rules applied:** BR-136

### UC-82: Lập / sửa báo giá từng mặt hàng (thêm 2026-12-03)
- **Actor:** Người báo giá quy trình, SO
- **Input:** 4.34 (mã hàng, OC, khách hàng, mật độ ngang mộc / TP, ngày tính, quy trình); bảng công đoạn 4.34a; hóa chất
  4.34b hoặc mã dòng giá. Có thể mở từ yêu cầu báo giá (điền sẵn) hoặc "Sao chép" 1 báo giá có sẵn.
- **Main flow:** thêm công đoạn (chọn trong 4.5.14) -> app điền tiêu hao, chia co (BR-140); tính khi đổi ô (UC-83); "Lưu
  nháp"; sửa bản Đã duyệt -> phiên bản mới (BR-141).
- **Output:** "Đã lưu báo giá <số> (Nháp)."
- **Errors:** "Mật độ ngang thành phẩm phải lớn hơn 0." / "Công đoạn <tên> chưa có đơn giá theo phút trong bộ định mức."
- **Rules applied:** BR-140, BR-141

### UC-83: Tính báo giá từng mặt hàng (thêm 2026-12-03)
- **Actor:** như UC-82
- **Main flow:** chọn bộ định mức, bảng đơn giá hóa chất, tỷ giá theo ngày tính; tính từng công đoạn và tổng (BR-140).
- **Output:** 4.34c.
- **Rules applied:** BR-140

### UC-84: Danh sách báo giá từng mặt hàng và xuất Excel (thêm 2026-12-03)
- **Actor:** 3 vai trò TCDN, SO, Sales (chỉ Đã duyệt)
- **Main flow:** lọc số, mã hàng, OC, khách hàng, trạng thái, ngày; mở 1 báo giá; "Xuất Excel" F-19; "Sao chép".
- **Rules applied:** BR-141, BR-145

### UC-85: Sales chọn giá hóa chất trên phiếu (thêm 2026-12-03)
- **Actor:** người sửa được phiếu (costsheet UC-16, phiếu gia công UC-41), nhà máy TCDN
- **Trigger:** dòng công đoạn Coating / Santa / Bonding hoặc dòng tính năng đặc biệt, bấm "Chọn giá".
- **Main flow:** chọn lần lượt tên SY (gợi ý BR-142) -> khách hàng (gồm "Tất cả khách hàng") -> gia công / tính năng -> quy
  trình -> app điền giá, mã, ngày cập nhật; tính lại phiếu. Sửa giá đã điền -> bắt buộc lý do.
- **Output:** dòng hiện "CT-390 · 8.724 đ/m · cập nhật 18/10/2024".
- **Errors:** "Chưa có giá cho tên hàng <SY>. Bấm "Yêu cầu báo giá" để gửi ngành TCDN." / "Vui lòng nhập lý do sửa giá
  hóa chất."
- **Rules applied:** BR-142

### UC-86: Sales chọn báo giá từng mặt hàng (thêm 2026-12-03)
- **Actor:** như UC-85
- **Trigger:** costsheet: phần Chi phí phát sinh; phiếu gia công: "Báo giá riêng từng mặt hàng" của dòng; bấm "Chọn báo giá
  mặt hàng".
- **Main flow:** danh sách báo giá Đã duyệt (cùng mã vải / OC lên đầu) -> chọn -> 7 khoản điền vào; tính lại phiếu.
- **Rules applied:** BR-143

### UC-87: Sales gửi yêu cầu báo giá (thêm 2026-12-03)
- **Actor:** như UC-85
- **Trigger:** "Yêu cầu báo giá" ở dòng công đoạn / tính năng (loại Hóa chất) hoặc ở Chi phí phát sinh / báo giá riêng
  (loại Quy trình).
- **Main flow:** app điền sẵn 4.35 từ phiếu; Sales thêm lời nhắn; lưu "Mới"; phiếu ghi số yêu cầu.
- **Output:** "Đã gửi yêu cầu báo giá <số> cho ngành TCDN."
- **Rules applied:** BR-144

### UC-88: Ngành nhận và trả lời yêu cầu báo giá (thêm 2026-12-03)
- **Actor:** người báo giá đúng loại (BR-144), Trưởng ngành TCDN (xem), SO
- **Main flow:** danh sách yêu cầu (lọc trạng thái, loại, Sales); "Nhận làm" -> Đang báo giá; "Lập báo giá" mở UC-76 /
  UC-82 điền sẵn; khi gửi duyệt báo giá thì yêu cầu thành Chờ duyệt; hoặc chọn 1 mã / báo giá Đã duyệt có sẵn ("Dùng giá có
  sẵn") -> Đã có giá ngay; "Từ chối" kèm lý do.
- **Output:** "Đã trả lời yêu cầu <số>." / "Đã từ chối yêu cầu <số>."
- **Rules applied:** BR-144

### UC-89: Sales theo dõi yêu cầu báo giá (thêm 2026-12-03)
- **Actor:** Sales (của mình), Trưởng team / Trưởng đơn vị (team), SO
- **Main flow:** Việc chờ tôi nhóm "Yêu cầu báo giá": trạng thái từng yêu cầu; "Đã có giá" -> "Mở phiếu" (giá đã tự điền
  khi phiếu còn sửa được; ngược lại hiện nút "Dùng giá này" ở bản sửa tiếp theo); "Hủy yêu cầu".
- **Rules applied:** BR-144

### UC-90: Quản lý email người nhận (thêm 2026-12-03)
- **Actor:** SO
- **Main flow:** Màn hình 16: bảng 4.36 (tên đăng nhập, họ tên, vai trò trong app, email); thêm / sửa email từng người (chọn
  người từ danh sách người dùng có vai trò của app); bảng "Chưa có email" liệt kê người có vai trò nhưng chưa có dòng 4.36;
  xoá email của 1 người (gắn cờ xoá, khôi phục được).
- **Output:** "Đã lưu email của <họ tên>."
- **Errors:** BR-153.
- **Rules applied:** BR-149, BR-153, BR-158

### UC-91: Email của tôi và loại email nhận (thêm 2026-12-03)
- **Actor:** mọi người dùng có vai trò của ứng dụng
- **Main flow:** Màn hình 3 (Việc chờ tôi), khung "📧 Email nhận thông báo của tôi": xem / sửa email của mình (4.36); danh
  sách các loại email (BR-148) liên quan tới vai trò của mình, mỗi loại 1 công tắc bật / tắt (4.37); "Lưu".
  Thêm 2026-12-14 (BR-191): ô tick "Nhận bản sao khi tôi gửi duyệt" (mặc định không tick).
- **Output:** "Đã lưu cài đặt email của bạn."
- **Errors:** BR-153.
- **Rules applied:** BR-148, BR-153, BR-191

### UC-92: Gửi email khi có việc (thêm 2026-12-03)
- **Actor:** ứng dụng, ngay sau khi việc chính đã lưu xong: UC-20, UC-21, UC-22, UC-47 (costsheet); UC-43, UC-48 (phiếu gia
  công); UC-58, UC-60, UC-63 (ngành); UC-87, UC-88 (yêu cầu báo giá); UC-77, UC-78 (báo giá); UC-73 (bảng đơn giá hóa
  chất); UC-65 "Lưu báo cáo" (báo cáo doanh thu); (thêm 2026-12-28) UC-101, UC-67 (báo cáo doanh thu, người nhận theo
  UC-113)
- **Main flow:** xác định loại email và người nhận (BR-148); bỏ người làm việc đó, người chưa có email, người đã tắt loại
  này (BR-149); soạn nội dung (BR-151); gửi từ hộp thư theo BR-150; ghi 4.38.
- **Output:** thông báo của việc chính giữ nguyên, thêm dòng "Đã gửi email cho <n> người." Không gửi được -> BR-152.
- **Rules applied:** BR-148..BR-152, BR-155, BR-192, BR-193 (thêm 2026-12-14: E-03 có bảng giá từng mã hàng và ký tên)

### UC-93: Email "Việc chờ tôi" buổi sáng (thêm 2026-12-03)
- **Actor:** ứng dụng trên máy chủ, tự chạy theo lịch (quản trị viên bật một lần)
- **Main flow:** 7:30 thứ Hai..thứ Sáu, trừ ngày lễ (4.8): với mỗi người có email và chưa tắt E-13, lấy các việc chờ người đó
  như Màn hình 3; có ≥ 1 việc thì gửi 1 email tổng hợp; ghi 4.38.
- **Output:** 4.38 có 1 dòng / người đã gửi; người không có việc không nhận email.
- **Rules applied:** BR-149..BR-152, BR-154

### UC-94: Gửi email bằng tay (thêm 2026-12-03)
- **Actor:** người tải được file: phiếu "Báo giá cho Sales" (UC-81, Màn hình 13), bảng giá gia công nhuộm (UC-46, Màn hình 8)
- **Trigger:** nút "Gửi email" cạnh nút tải file.
- **Input:** người nhận (chọn nhiều từ 4.36), địa chỉ khác (gõ, cách nhau bằng dấu ";", kể cả email của khách hàng), CC (không
  bắt buộc), tiêu đề (điền sẵn, sửa được), lời nhắn (≤ 1.000 ký tự).
- **Main flow:** kiểm tra BR-156; tạo file đúng như khi tải về; gửi (BR-150); ghi 4.38 (E-14).
- **Output:** "Đã gửi email <tiêu đề> cho <n> người."
- **Errors:** BR-156, BR-152 (ở đây email không gửi được thì báo lỗi đỏ, vì gửi email là việc chính).
- **Rules applied:** BR-150, BR-151, BR-156

### UC-95: Xem lịch sử email (thêm 2026-12-03)
- **Actor:** SO (mọi email); người khác (email gửi cho mình hoặc do mình gửi)
- **Main flow:** Màn hình 17: lọc ngày, loại email, trạng thái, số phiếu; bảng 4.38; chọn 1 dòng xem tiêu đề, người nhận,
  người bị bỏ qua và lý do, lỗi.
- **Rules applied:** BR-157, BR-158

### UC-96: Gửi lại email (thêm 2026-12-03)
- **Actor:** SO; người đã gửi email đó (E-14)
- **Trigger:** dòng 4.38 "Không gửi được" (hoặc bất kỳ dòng nào), nút "Gửi lại" (hỏi lại).
- **Main flow:** soạn lại theo số liệu **hiện tại** của phiếu / báo cáo, cùng người nhận (tính lại theo BR-149), tiêu đề thêm
  "(gửi lại)"; gửi; ghi dòng 4.38 mới có resend_of.
- **Output:** "Đã gửi lại email." / lỗi BR-152.
- **Rules applied:** BR-150..BR-152, BR-157

### UC-97: Kiểm tra file phiếu gia công nhuộm (thêm 2026-12-08)
- **Actor:** người được tạo phiếu gia công (như UC-40)
- **Trigger:** Màn hình 8, khung "Tải phiếu gia công từ Excel", chọn file F-20, bấm "Kiểm tra file".
- **Main flow:** nhận mẫu file (BR-165); đọc các ô (BR-166); kiểm tra (BR-167, khách hàng theo BR-161); tính thử các dòng
  như UC-41 theo bộ định mức / tham số / tỷ giá của ngày hôm nay; so sánh với file (BR-168). Không lưu gì.
- **Output:** danh sách lỗi; hoặc đầu phiếu đọc được, các dòng mã hàng, bảng so sánh 4.39a, điểm bất thường.
- **Errors:** BR-165, BR-167.
- **Rules applied:** BR-161, BR-165..BR-168, BR-92..BR-97

### UC-98: Tạo phiếu gia công nhuộm từ file (thêm 2026-12-08)
- **Actor:** như UC-97
- **Input:** file đã kiểm tra không lỗi; khách hàng (khi file trống hoặc tên không dùng được, BR-161).
- **Main flow:** kiểm tra lại như UC-97; tạo phiếu gia công Nháp như UC-40 (người lập = người tải, ngày tính giá hôm
  nay) với đầu phiếu và các dòng của file; tính (UC-41); lưu phiếu và bản ghi 4.39; mở phiếu ở Màn hình 8.
- **Output:** "Đã tạo phiếu gia công <số phiếu> (Nháp) từ file <tên file>."
- **Errors:** BR-161 "Vui lòng chọn khách hàng trước khi tạo phiếu.", BR-167.
- **Rules applied:** BR-96, BR-97, BR-161, BR-165..BR-168

### UC-99: Xem so sánh với file Excel của phiếu gia công (thêm 2026-12-08)
- **Actor:** người xem được phiếu (BR-52)
- **Main flow:** phiếu tạo từ file -> Màn hình 8 hiện khung "So sánh với file Excel": tên file, người tải, ngày tải, hình
  thức gia công, bảng 4.39a (lệch quá 1% tô màu), điểm bất thường. Phiếu tạo tay không có khung này.
- **Rules applied:** BR-168

### UC-100: Ngành duyệt / từ chối ngay trên phiếu (thêm 2026-12-08)
- **Actor:** như UC-56 (vai trò ngành của Màn hình 9, SO)
- **Trigger:** mở costsheet (Màn hình 2) hoặc phiếu gia công (Màn hình 8) đang chờ ngành mình kiểm (BR-163), từ cột "Mở"
  của Màn hình 9 (BR-162) hoặc từ chỗ khác.
- **Main flow:** khung "Duyệt giá ngành <ngành>" -> "Duyệt" chạy UC-57, hoặc nhập lý do + "Từ chối" chạy UC-58 (cùng
  kết quả 4.27, cùng email, cùng BR-113); mở từ Màn hình 9 thì xong tự quay về Màn hình 9, mở từ chỗ khác thì ở lại phiếu.
  "Quay lại danh sách duyệt" về Màn hình 9 không làm gì.
- **Output:** như UC-57 / UC-58.
- **Errors:** "Vui lòng nhập lý do từ chối (ít nhất 5 ký tự)."
- **Rules applied:** BR-110..BR-113, BR-162, BR-163

### UC-101: Tính lại báo cáo doanh thu từ file đã tải (thêm 2026-12-09)
- **Actor:** như UC-65
- **Preconditions:** báo cáo tháng đó ở trạng thái Nháp (đã lưu ít nhất 1 lần).
- **Trigger:** bấm "Tính lại báo cáo" (hiện cùng dòng nhắc BR-173, và luôn có ở báo cáo Nháp).
- **Main flow:** lấy lại các dòng OC / sản lượng / cột của file đã tải ở lần lưu gần nhất (không phải tải file lại); ghép phiếu và đơn giá lại theo BR-120, BR-171; tính lại BR-121..BR-123; lưu đè báo cáo Nháp như "Lưu báo cáo" (gửi email E-12 "cập nhật lần n" theo BR-155). (thêm 2026-12-28) Trước khi tính lại, kiểm tra người nhận email (UC-113).
- **Output:** "Đã tính lại báo cáo doanh thu <ngành> tháng <MM>/<YYYY>: <n> OC, ghép được <m>, <k> OC chưa có đơn giá."
- **Errors:** BR-124 (báo cáo đã chốt).
- **Rules applied:** BR-120..BR-124, BR-155, BR-171, BR-173

### UC-102: Chọn ngôn ngữ Tiếng Việt / English (thêm 2026-12-09)
- **Actor:** mọi người dùng mở được ít nhất 1 màn hình của app vải
- **Preconditions:** đã đăng nhập.
- **Trigger:** bấm nút chọn "Tiếng Việt" / "English" trên một màn hình bất kỳ của app vải.
- **Main flow:** app lưu lựa chọn cho tài khoản (4.40); trang hiện lại ngay bằng ngôn ngữ đã chọn; mọi màn hình khác của
  app vải, file Excel người đó xuất và câu báo cho người đó dùng ngôn ngữ này (BR-177..BR-179), kể cả sau khi đăng xuất,
  đăng nhập lại hoặc mở trên máy khác. Người khác không bị ảnh hưởng.
- **Output:** trang hiện bằng ngôn ngữ mới (không có câu báo riêng).
- **Errors:** -
- **Rules applied:** BR-177, BR-178, BR-179, BR-181, BR-182

### UC-103: Kiểm tra nhiều file costsheet Excel (chưa lưu) (thêm 2026-12-10)
- **Actor:** như UC-69 (Sales, Trưởng team, SO; cần team theo BR-51)
- **Trigger:** Màn hình 1, khung "Tải costsheet từ Excel": chọn từ 2 đến 30 file F-15, bấm "Kiểm tra các file".
- **Main flow:** đếm số file (BR-183); kiểm từng file riêng như UC-69 (BR-127..BR-131, BR-160, BR-161), file này lỗi không
  làm dừng file khác; mỗi file 1 dòng trong bảng kết quả với trạng thái (BR-184), Loại giá app nhận từ file (BR-185), cảnh báo
  file trùng (BR-186). Sales chọn khách hàng / trang tính giá / đổi Loại giá ở từng dòng; đổi trang tính giá hoặc Loại
  giá thì app kiểm lại riêng file đó.
- **Output:** ô số (Số file, Sẵn sàng, Cần chọn, Lỗi), bảng kết quả 1 dòng / file; bấm 1 dòng -> xem bảng so sánh Excel –
  App và điểm bất thường của file đó (như UC-69). Không lưu gì.
- **Errors:** BR-183 (quá 30 file); lỗi từng file theo BR-127, BR-129 ghi ở dòng của file.
- **Rules applied:** BR-127..BR-131, BR-160, BR-161, BR-183..BR-186

### UC-104: Tạo các costsheet nháp từ nhiều file (thêm 2026-12-10)
- **Actor:** như UC-103
- **Trigger:** sau UC-103, bấm "Tạo các phiếu nháp" (hỏi lại "Tạo <n> costsheet nháp từ <n> file đã tích?").
- **Main flow:** với từng dòng được tích (BR-187): kiểm lại file như UC-70, tạo phiếu như UC-70 (Nháp v1, số costsheet mới
  BR-41, tính UC-16, lưu 4.31 với bảng so sánh, lịch sử phiếu như tạo tay); dòng nào không tạo được thì ghi lý do và vẫn
  tạo các dòng khác.
- **Output:** "Đã tạo <n> costsheet nháp từ <n> file." (thêm " <k> file không tạo được: xem cột Lý do." khi có), bảng kết
  quả (Tên file -> Số costsheet bấm để mở, hoặc Lý do), nút "Tải kết quả (Excel)" (F-21). Không gửi email (phiếu Nháp).
- **Errors:** như UC-70 cho từng file (ghi ở dòng của file).
- **Rules applied:** BR-41, BR-127..BR-131, BR-160, BR-161, BR-183..BR-187 và các quy tắc của UC-15 / UC-16

### UC-105: Ngành duyệt / từ chối ngay trên báo cáo doanh thu (thêm 2026-12-21)
- **Actor:** Ngành Nhuộm HCM, Ngành Nhuộm TCDN, Ngành Dệt HCM (ngành của mình), SO (làm thay)
- **Preconditions:** báo cáo đã lưu (Nháp hoặc Đã chốt); dòng có phiếu (nguồn "Phiếu …") mà ngành được kiểm (BR-110,
  BR-125) và đang Chờ kiểm hoặc Từ chối.
- **Trigger:** Màn hình 11, tick các dòng trong bảng chi tiết, cột "Duyệt" hoặc "Từ chối" (+ Lý do), bấm "Lưu kết quả
  kiểm".
- **Main flow:** hỏi lại "Lưu kết quả kiểm <n> phiếu?" -> mỗi dòng ghi 4.27 như UC-57 (Duyệt) / UC-58 (Từ chối, BR-113);
  dòng phiếu gia công ghi theo dòng của phiếu; nhiều dòng báo cáo cùng 1 phiếu chỉ ghi 1 lần. Số tiền của báo cáo không
  đổi (BR-197); cột Ngành kiểm đổi ngay. Kết quả này cũng hiện ở Màn hình 9 / 10 và trên phiếu (một kết quả chung).
- **Output:** "Đã lưu kết quả kiểm: <a> duyệt, <b> từ chối."
- **Errors:** "Dòng <OC>: vui lòng nhập lý do từ chối (ít nhất 5 ký tự)." / "Dòng <OC>: chọn Duyệt hoặc Từ chối, không
  chọn cả hai." / "Dòng <OC>: phiếu không thuộc ngành <ngành> kiểm."
- **Rules applied:** BR-110, BR-111, BR-113, BR-125, BR-197

### UC-106: Nhập tỷ giá báo cáo ngành theo năm (thêm 2026-12-21)
- **Actor:** SO
- **Trigger:** Màn hình 6, khung "Tỷ giá báo cáo ngành (theo năm)": nhập Năm, Tỷ giá, bấm "Lưu tỷ giá năm".
- **Main flow:** lưu / sửa dòng 4.41 của năm đó. Báo cáo Nháp của năm đó dùng tỷ giá mới ở lần "Lưu" / "Tính lại" kế
  tiếp; báo cáo Đã chốt giữ tỷ giá đã lưu (BR-124).
- **Output:** "Đã lưu tỷ giá báo cáo ngành năm <YYYY>: <tỷ giá>."
- **Errors:** "Tỷ giá phải lớn hơn 0."
- **Rules applied:** BR-200

### UC-107: Lưu báo cáo kế hoạch (thêm 2026-12-21)
- **Actor:** như UC-65
- **Trigger:** Màn hình 11, chọn Loại "Kế hoạch", tải file kế hoạch (cùng mẫu F-13, Sản lượng = sản lượng dự kiến), bấm
  "Kiểm tra" rồi "Lưu kế hoạch".
- **Main flow:** tính như UC-65 (BR-120..BR-123, BR-195..BR-200); lưu 4.30 loại Kế hoạch, lần = lần kế hoạch lớn nhất của
  ngành × tháng + 1; không ghi đè bản cũ; không gửi email E-12. Bảng gửi yêu cầu Sales hiện ngay dưới bảng chi tiết (UC-60,
  BR-202).
- **Output:** "Đã lưu kế hoạch lần <n> – <ngành> tháng <MM>/<YYYY>: <n> OC, ghép được <m>, <k> OC chưa có đơn giá."
- **Errors:** BR-120.
- **Rules applied:** BR-120..BR-123, BR-195..BR-200, BR-202, BR-203

### UC-108: So sánh 2 bản báo cáo doanh thu (thêm 2026-12-21)
- **Actor:** như UC-65
- **Trigger:** Màn hình 11, thẻ "So sánh": chọn bản A và bản B (các bản Kế hoạch và bản Thực tế của ngành × tháng).
  Mặc định A = Kế hoạch lần 1, B = Thực tế (chưa có Thực tế thì B = kế hoạch mới nhất).
- **Main flow:** so theo BR-204 -> bảng tổng, bảng chi tiết theo OC, ô lọc.
- **Output:** 2 bảng; nút "Xuất Excel so sánh" (F-22).
- **Errors:** "Chọn 2 bản khác nhau để so sánh." / "Tháng <MM>/<YYYY> chỉ có 1 bản báo cáo, chưa có gì để so sánh."
- **Rules applied:** BR-204

### UC-109: Lọc bảng chờ duyệt và xem số trung bình của nhóm phiếu (thêm 2026-12-24)
- **Actor:** người duyệt (BR-53, BR-99, BR-217)
- **Trigger:** Màn hình 3, bảng "Chờ tôi duyệt" hoặc "Phiếu gia công chờ tôi duyệt".
- **Main flow:**
  1. Người duyệt chọn / gõ ở các ô lọc -> bảng chỉ còn phiếu khớp (BR-218).
  2. Tick một hoặc nhiều phiếu -> dòng số của nhóm phiếu đang tick hiện dưới bảng (BR-219); tick thêm / bỏ tick thì số đổi.
- **Errors:** không có phiếu khớp: "Không có phiếu nào khớp bộ lọc."
- **Rules applied:** BR-218, BR-219

### UC-110: Xác nhận duyệt phiếu có GP dưới ngưỡng (thêm 2026-12-24)
- **Actor:** người có quyền duyệt phiếu (BR-53, BR-99, BR-217)
- **Trigger:** bấm "Duyệt" ở Màn hình 2 (một costsheet), ở Màn hình 8 (một phiếu gia công nhuộm), hoặc "Duyệt các phiếu đã
  chọn" ở Màn hình 3 (UC-47, UC-48).
- **Main flow:**
  1. App kiểm GP% từng phiếu (BR-220). Không phiếu nào dưới ngưỡng -> hộp xác nhận như trước.
  2. Có phiếu dưới ngưỡng -> cửa sổ cảnh báo có bảng các phiếu dưới ngưỡng và ô "Lý do (không bắt buộc)".
  3. "Xác nhận duyệt" -> duyệt như UC-21 / UC-43 / UC-47 / UC-48 và ghi nhận (BR-221). "Không" -> không phiếu nào được duyệt.
- **Errors:** BR-220.
- **Rules applied:** BR-53, BR-99, BR-102, BR-217, BR-220, BR-221

### UC-112: Cài người nhận mặc định của báo cáo doanh thu (thêm 2026-12-28)
- **Actor:** SO
- **Trigger:** Màn hình 16, khung "Người nhận báo cáo doanh thu".
- **Main flow:** chọn ngành; chọn Người nhận và CC từ danh sách người dùng của app, gõ thêm địa chỉ khác (cách nhau bằng
  dấu ";"); "Lưu danh sách". Nút "Dùng lại theo vai trò" (hỏi lại) bỏ danh sách đã cài của ngành (gắn cờ xoá, khôi phục
  được), ngành quay về danh sách theo vai trò.
- **Output:** "Đã lưu người nhận báo cáo doanh thu ngành <ngành>." / "Báo cáo doanh thu ngành <ngành> gửi theo vai trò."
- **Errors:** BR-226, BR-153.
- **Rules applied:** BR-153, BR-226, BR-228

### UC-113: Kiểm tra người nhận trước khi gửi báo cáo doanh thu (thêm 2026-12-28)
- **Actor:** như UC-65
- **Trigger:** Màn hình 11, báo cáo Thực tế, bấm "Lưu báo cáo" (UC-65), "Tính lại báo cáo" (UC-101) hoặc "Chốt tháng" (UC-67).
- **Main flow:**
  1. App hiện cửa sổ "Email sẽ gửi cho" với danh sách mặc định của ngành đã tick sẵn (BR-227).
  2. Người bấm bỏ tick người không muốn gửi, hoặc bấm "Chỉ gửi cho tôi" / "Chọn lại tất cả".
  3. "Lưu và gửi email" (Chốt tháng: "Chốt và gửi email") -> lưu / chốt rồi gửi E-12 cho đúng người còn tick (BR-229).
     "Lưu, không gửi email" (Chốt tháng: "Chốt, không gửi email") -> chỉ lưu / chốt. "Đóng" -> không làm gì.
- **Output:** thông báo của việc chính như trước, thêm "Đã gửi email cho <n> người." hoặc "Không gửi email."
- **Errors:** BR-227, BR-124, BR-152.
- **Rules applied:** BR-149, BR-152, BR-155, BR-226, BR-227, BR-229

### UC-114: Đổi nguồn thông số vải trên phiếu (thêm 2026-12-30)
- **Actor:** Sales, Trưởng team (chủ phiếu), SO
- **Preconditions:** phiếu Nháp / Trả lại; mã vải có ở cả WFX và Peace.
- **Trigger:** Màn hình 2, nút "Đổi sang Peace" / "Đổi sang WFX" cạnh ô Nguồn mã vải.
- **Main flow:**
  1. App tính thử phiếu với nguồn kia (chưa lưu) và hiện cửa sổ so sánh (BR-232).
  2. "Xác nhận đổi nguồn" -> phiếu lấy thông số và dòng sợi của nguồn mới, tính lại (UC-16), lưu và ghi lịch sử.
     "Không" -> không đổi gì.
- **Output:** "Đã đổi nguồn mã vải <mã> sang <nguồn>. Giá vốn <x> -> <y> đ/m."
- **Errors:** BR-232.
- **Rules applied:** BR-05..BR-09, BR-31, BR-232

### UC-115: Gửi SO xác nhận tên sợi (thêm 2026-12-30)
- **Actor:** Sales, Trưởng team, SO (người tải được costsheet từ Excel, UC-69)
- **Trigger:** Màn hình 1, khung "Tải costsheet từ Excel", hoặc khung "Cần điều chỉnh" trên phiếu nháp: file lệch tên sợi, app hiện bảng "Tên sợi nghi là một" (BR-236).
- **Main flow:**
  1. Sales tích cặp đúng, bấm "Gửi SO xác nhận" -> lưu 4.43 "Chờ SO xác nhận", SO thấy ở Việc chờ tôi.
  2. SO tự tải file: nút là "Cùng một sợi" -> cặp "Đang dùng" ngay, app kiểm lại file.
  3. SO xác nhận xong, Sales bấm "Kiểm tra file" lại (không sửa, không chọn lại file) -> hết lỗi của cặp đó.
- **Output:** "Đã gửi SO xác nhận <n> cặp tên sợi." / "Đã ghép <n> cặp tên sợi."
- **Errors:** BR-235, BR-237.
- **Rules applied:** BR-235, BR-236, BR-237

### UC-116: SO trả lời tên sợi chờ xác nhận (thêm 2026-12-30)
- **Actor:** SO
- **Trigger:** Màn hình 3, nhóm "Tên sợi chờ xác nhận"; hoặc Màn hình 4, thẻ "Tên sợi tương đương".
- **Main flow:** xem hai tên, mã vải, file, người gửi -> "Cùng một sợi" (Đang dùng) hoặc "Khác sợi" kèm lý do (Từ chối).
- **Output:** "Đã ghép: <tên 1> = <tên 2>." / "Đã trả lời khác sợi."
- **Errors:** BR-237 (thiếu lý do; người khác vừa trả lời).
- **Rules applied:** BR-235, BR-237

### UC-117: Xem, thêm, bỏ tên sợi tương đương (thêm 2026-12-30)
- **Actor:** SO (thêm, bỏ); Sales, Trưởng team, PD chỉ xem
- **Trigger:** Màn hình 4, thẻ "Tên sợi tương đương".
- **Main flow:** tìm theo tên, lọc theo trạng thái; "Thêm cặp" nhập hai tên; chọn 1 cặp -> "Bỏ ghép" (hỏi lại).
- **Output:** "Đã ghép: <tên 1> = <tên 2>." / "Đã bỏ ghép: <tên 1> và <tên 2>. Phiếu đã có không đổi."
- **Errors:** BR-235, BR-236 (khác chi số), BR-237.
- **Rules applied:** BR-235..BR-237

### UC-118: Chốt nguồn chuẩn của mã vải (thêm 2026-12-30)
- **Actor:** SO, PD (người khác chỉ xem)
- **Trigger:** Màn hình 4, cột "Nguồn chuẩn".
- **Main flow:**
  1. Lọc "Chưa chốt" (mã lệch nhiều nhất ở trên), chọn mã để xem hai nguồn cạnh nhau.
  2. Tick mã (được nhiều mã), bấm "Chốt WFX" hoặc "Chốt Peace".
  3. Mã đã chốt mà đổi nguồn thì phải ghi lý do.
- **Output:** "Đã chốt nguồn chuẩn cho <n> mã."
- **Errors:** BR-240.
- **Rules applied:** BR-239, BR-240, BR-241

### UC-119: Xử lý mục cần điều chỉnh trên phiếu (thêm 2026-12-30)
- **Actor:** chủ phiếu (Sales, Trưởng team), SO
- **Preconditions:** phiếu Nháp / Trả lại còn mục "Chưa xử lý".
- **Trigger:** Màn hình 2, khung "Cần điều chỉnh" ở đầu phiếu.
- **Main flow:** xử lý từng dòng theo BR-243 -> tính lại (UC-16), dòng đã xong rời khung; hết dòng thì bỏ chữ "Tạm tính".
- **Output:** "Còn <n> mục cần điều chỉnh." / "Đã xử lý hết. Phiếu gửi duyệt được."
- **Errors:** BR-243.
- **Rules applied:** BR-242, BR-243

## 7. Business rules (Quy tắc nghiệp vụ)
| ID | Rule | Error message shown to user (VI) |
|---|---|---|
| BR-01 | **Gộp Peace / WFX:** cùng 1 tcfno sau làm sạch có ở cả Peace và WFX thì lấy toàn bộ thông số và sợi từ Peace; chỉ có ở WFX thì lấy WFX. Mã đang có nguồn "Nhập tay" được ghi đè bởi dữ liệu file. Mã đang lưu nhưng không có trong file thì giữ nguyên (sửa 2026-12-30, BR-230, BR-231: hai nguồn được lưu riêng, để sẵn WFX; trước đây mã có ở cả hai nguồn chỉ giữ Peace) | - |
| BR-02 | **Làm sạch TCFNO:** bỏ khoảng trắng; nếu ký tự đầu là "G" thì bỏ ký tự đó; bỏ mọi dấu chấm; tcfno = 10 ký tự đầu (in hoa); phần còn lại = sy_item. Kết quả phải đủ 10 ký tự, chỉ chữ in hoa và số. (sửa 2026-11-25: chỉ bỏ chữ "G" đầu khi mã sau khi bỏ khoảng trắng, dấu chấm dài hơn 10 ký tự; trước đây luôn bỏ, nên mã như GC12345678 bị báo sai. Thông báo giữ nguyên như cũ) | Mã vải "<mã>" không hợp lệ: cần đủ 10 ký tự chữ và số. |
| BR-03 | Mã vải trên costsheet phải có trong 4.1 | Mã vải <tcfno> chưa có trong dữ liệu gốc. Liên hệ SO hoặc PD nhập nhanh mã này. |
| BR-04 | **Chuẩn hóa sợi:** raw_yarn_code rỗng / 0 -> yarn_code; raw_yarn_name rỗng -> yarn_name; raw_rate rỗng / 0 -> 100. Độ săn: lấy cụm số đứng trước "T/M" (không phân biệt hoa thường) trong yarn_name, ví dụ "800T/M"; WFX dùng cột TPM nếu khác 0. Thứ tự seq đánh lại 1, 2, … theo thứ tự dòng trong mỗi tcfno + hướng | - |
| BR-05 | **Tỷ lệ sợi trên costsheet:** ratio = rate × raw_rate ÷ 10.000. Tổng ratio mọi dòng phải = 1 (sai lệch ≤ 0,0001) | Tỷ lệ sợi không đúng (tổng = <x>%). Vui lòng kiểm tra lại mã vải với SO / PD. |
| BR-06 | **Gợi ý Se:** dòng sợi có độ săn (twist_tpm khác rỗng) -> is_twisted gợi ý = Yes; sales sửa được (sửa 2026-12-31, người dùng "Sửa luôn đi", theo file ES35150126: độ săn bằng 0 như "0.0000T/M" của WFX là không se; tên sợi hiện trên phiếu có chữ "se sẵn" / "se sẳn" là sợi mua về đã se -> không tự tick Se. Sales vẫn tick tay được. Phiếu đã có giữ nguyên) | - |
| BR-07 | **Gợi ý Hồ – theo tên vải:** fabric_name (in hoa) có "HO" đứng riêng (trước và sau không phải chữ cái), hoặc chứa "SIMHO", hoặc "HOSOI" -> gợi ý Hồ, lý do "Tên vải có HO". Các từ chứa HO dính chữ khác (ví dụ "KHONG") không tính | - |
| BR-08 | **Gợi ý Hồ – theo sợi dọc**, chỉ xét sợi WARP; xét yarn_name và raw_yarn_name in hoa. Sợi là filament khi tên có số liền chữ D (ví dụ 75D, 150D/48F) hoặc chứa DTY, FDY, ATY, POY, NYLON; còn lại là spun. Gợi ý Hồ khi có ít nhất 1 sợi dọc: (a) spun có chi số ≥ 50 (chi số = số đứng trước dấu "/" đầu tiên của raw_yarn_name, ví dụ TC 50/1 -> 50), lý do "Sợi spun chi số ≥ 50"; (b) spun là Sợi đơn và không có độ săn, lý do "Sợi spun không se"; (c) filament có từ SIM hoặc NIM, lý do "Filament SIM/NIM". Filament chỉ có HIM không gợi ý | - |
| BR-09 | **Áp dụng Hồ:** gợi ý Hồ (BR-07 hoặc BR-08) thì tick Hồ cho **tất cả** dòng sợi dọc kèm lý do; sales bỏ tick được (bỏ là bỏ cho mọi sợi dọc). Sợi ngang không có tick Hồ | - |
| BR-10 | **Thông số dùng tính:** khổ mộc W, mật độ dọc mộc, mật độ ngang mộc / TP, g/m mộc / TP từ fabric_snapshot. m/kg mộc = 1000 ÷ g/m mộc; m/kg TP = 1000 ÷ g/m TP (0 nếu g/m TP = 0) | Mã vải <tcfno> thiếu <thông số>. Liên hệ SO / PD bổ sung. |
| BR-11 | **Tiêu hao sợi dọc** = warp_loss_base + warp_loss_twist × (Se ? 1 : 0) + warp_loss_size × (Hồ ? 1 : 0). Ví dụ 0,82% + 1% + 2,06% = 3,88% | - |
| BR-12 | **Tiêu hao sợi ngang** theo khổ mộc W và tick Se, nội suy tuyến tính từ weft_loss_table. Có Se: W = 175 -> 5,47%; W < 175 -> 6,77% − (6,77% − 5,47%) ÷ 45 × (W − 130); W > 175 -> 5,47% − (5,47% − 4,77%) ÷ 40 × (W − 175). Không Se: dùng 5,75%, 4,45%, 3,75% theo cùng công thức | - |
| BR-13 | **Độ co** = (mật độ ngang TP − mật độ ngang mộc) ÷ mật độ ngang TP; = 0 khi Hình thức bán = Mộc, khi mật độ ngang TP = 0, hoặc khi shrinkage_exception = "Mộc khách đã ổn định" (sửa 2026-11-25: Gia công dệt cũng = 0 như Mộc) | - |
| BR-14 | **Kiểm tra độ co:** khi Hình thức bán ≠ Mộc và độ co ≤ min_shrinkage (5%) thì sales phải chọn shrinkage_exception ≠ "Không" hoặc nhập shrinkage_reason. Phiếu có độ co ≤ 5% hoặc có ngoại lệ được tô màu cho người duyệt và đánh dấu "Độ co thấp / bằng 0" trong danh sách (sửa 2026-11-25: không kiểm tra khi Gia công dệt, như Mộc) | Độ co <x>% không lớn hơn 5%. Vui lòng chọn lý do ngoại lệ hoặc ghi lý do. |
| BR-15 | **Pre-setting:** shrinkage_exception = "Có pre-setting" chỉ là lý do cho độ co thấp (BR-14); mọi công thức tính như bình thường (quy tắc tính riêng cho pre-setting chưa chốt) | - |
| BR-16 | **% B/C:** %B/C mộc = greige_bc_rate_grey nếu Mộc, ngược lại greige_bc_rate_other; %B/C TP = finished_bc_rate_grey nếu Mộc, ngược lại finished_bc_rate_other. (sửa 2026-11-25: lấy theo bảng % B/C 4.6.2 của bộ tham số, dòng đúng hình thức bán) (sửa 2026-11-25, gia công: bộ chưa có dòng Gia công dệt / Gia công nhuộm thì lấy dòng Mộc / Vải Nhuộm) | - |
| BR-17 | **Tiêu hao nhuộm (E41):** Mộc -> 0. HCM: có chi phí phát sinh -> dye_loss_rate; ngược lại dye_loss_rate + tổng tiêu hao các công đoạn đặc biệt. TCDN: có chi phí phát sinh -> extra_cost_loss_rate; ngược lại (tcdn_standard_dye_loss nếu đã chọn nguyên liệu và cấp màu, không thì 0) + tổng tiêu hao công đoạn ngoài quy trình + tổng tiêu hao gia công ngoài (sửa 2026-11-25: Gia công dệt -> 0 như Mộc; Gia công nhuộm tính như Vải Nhuộm) | - |
| BR-18 | **Số lượng:** Số mét TP cần = order_meters ÷ (1 − %B/C TP). Số mét mộc = Số mét TP cần ÷ (1 − tiêu hao nhuộm) ÷ (1 − độ co), chia thêm (1 − %B/C mộc) nếu Hình thức bán ≠ Vải Nhuộm. Kg mộc = Số mét mộc ÷ m/kg mộc. Kg TP = Số mét TP cần ÷ m/kg TP (sửa 2026-11-25: Gia công nhuộm không chia (1 − %B/C mộc), như Vải Nhuộm; Gia công dệt tính như Mộc) | - |
| BR-19 | **Chi phí sợi** từng dòng: Lượng sợi (kg) = Kg mộc × ratio ÷ (1 − tiêu hao) ÷ (1 − waste_rate). Thành tiền = Lượng sợi × price_vnd × (1 + tax_rate) − Kg mộc × ratio × waste_rate × yarn_waste_price (sửa 2026-12-08: thêm thuế BR-160; trước đây = Lượng sợi × price_vnd − Kg mộc × ratio × waste_rate × yarn_waste_price). Sản lượng Se ước tính (dòng có Se) = ratio × Kg mộc ÷ (1 − (tiêu hao + waste_rate − twist_loss_offset)). Tổng chi phí sợi = tổng thành tiền (sửa 2026-11-25: Gia công dệt -> lượng sợi vẫn tính (= sợi khách cần giao), thành tiền = 0 (BR-89); Gia công nhuộm -> không tính sợi) | - |
| BR-20 | **Định mức Se** (đ/kg) cho mỗi dòng 4.13. Loại = "SE - FILAMENT" (Filament) hoặc "SE - XƠ NGẮN" (Spun); E = chi số chuyển đổi; F = độ săn. Từ 4.5.1: tốc độ G, số cọc H, thời gian I. Năng suất = (G ÷ F) × H × I × (E ÷ 9.000.000) × 2 (kg/ngày); TG máy chạy K = I ÷ năng suất (phút/kg). Từ 4.5.2: N = TG CB/lần ÷ sản lượng/lần CB; T = (đơn giá máy chạy ÷ tổng đơn giá/phút) × K; U = (đơn giá chuẩn bị ÷ TG CB/lần ÷ tổng đơn giá/phút) × N; V = T + U. Mỗi khoản mục = V × đơn giá/phút của khoản mục; riêng Nhân công nhân hệ số NC = [số giờ làm/ngày ÷ (TG CB/lần ÷ 60 + sản lượng/lần CB × K ÷ 60)] × (số máy) ÷ (round(tổng nhân sự Se ÷ tổng số cọc × số cọc) ÷ số ca). Chi số có "CB" và là Filament: cộng thêm bấm đốt = TG bấm đốt × đơn giá/phút "BẤM ĐỐT - CARBON", TG bấm đốt = 1 ÷ (tốc độ bấm đốt × số cọc bấm đốt × E ÷ 9.000.000) (phút/kg; tốc độ và số cọc lấy từ dòng "BẤM ĐỐT - CARBON" của bộ định mức theo ngày tính giá; không chia hiệu suất) (sửa 2026-11-30: trước đây ghi "÷ hiệu suất"; file Excel nhân và chia cùng "480 × 3 × hiệu suất" nên thực chất không chia, app cũng không chia). E lấy theo BR-81, hệ sợi theo BR-83 (sửa 2026-11-23: trước đây E tra trong 4.5.6 và có lỗi "chi số không khớp hệ sợi"; nay hệ sợi tự xác định nên không còn lỗi này) | - |
| BR-21 | **Kiểm tra sản lượng Se:** tổng quantity_kg các dòng 4.13 phải bằng tổng Sản lượng Se ước tính (BR-19), chênh ≤ 0,01 kg | Tổng sản lượng Se nhập (<a> kg) khác sản lượng Se ước tính (<b> kg). Vui lòng kiểm tra lại. |
| BR-22 | **Ngành Dệt** (đ, khi Hình thức bán ≠ Vải Nhuộm; Vải Nhuộm thì toàn bộ = 0). Số mét mắc = Số mét mộc ÷ (1 − warping_extra_loss) ÷ (1 − độ co mắc của mã). Se = Σ quantity_kg × định mức Se. Gia công Se = SL × đơn giá. Mắc Hồ = Số mét mắc × (6 khoản mục + Hóa chất × size_chemical_factor) của DinhMucHo theo [nguyên liệu hồ, nhóm tổng canh]; tổng canh = mật độ dọc mộc ÷ 10 × khổ mộc, nhóm theo 4.5.4. Gia công Hồ = Số mét mắc × đơn giá. Mắc phân băng (khi "Có") = Số mét mắc × Σ khoản mục, khoản mục = đơn giá/phút "MAC" × TG mắc × hệ số se; TG mắc = số nhịp tam suất ÷ (tốc độ MAC × chu vi guồng); số nhịp tam suất = roundup(tổng canh × số nhịp chuẩn ÷ tổng canh chuẩn); hệ số se = 1,97 nếu có sợi dọc tick Se, ngược lại 1. Cone = SL cone × khoản mục, khoản mục = đơn giá/phút "CONE" × 9.000.000 ÷ (tốc độ × số cọc × chi số chuyển đổi theo BR-81 (sửa 2026-11-23)); SL cone 1 mặc định = tổng SL Se ngang. (sửa 2026-11-26: Cone = Σ các dòng bảng cone 4.14a, mỗi dòng có SL > 0 = SL × khoản mục theo chi số của dòng, tên dòng chi phí "Cone <n>" (n = thứ tự dòng trong bảng cone); dòng có SL > 0 mà trống chi số -> cảnh báo chặn "Cone dòng <n>: có <SL> kg sợi cone, vui lòng nhập chi số."; không có dòng cone -> Cone = 0. Trước đây chỉ Cone 1 + Cone 2, SL cone 1 trống = tổng SL Se ngang.) Dệt = Số mét mộc × DinhMucDet[round(mật độ ngang mộc ÷ 10)]. Kiểm = Số mét mộc × đơn giá/phút KIEM HANG_1 (Mộc) hoặc KIEM HANG_2 (khác) ÷ tốc độ kiểm. Gia công Dệt, khác = Số mét mộc × đơn giá. (sửa 2026-11-25: Gia công nhuộm -> toàn bộ = 0 như Vải Nhuộm; Gia công dệt tính đủ) | Định mức <công đoạn> không có trong bảng tra. Kiểm tra lại thông tin nhập. |
| BR-23 | **Hệ số số lượng** (L = Số mét mộc): Vải Nhuộm -> không dùng; Thí Nghiệm -> trial_quantity_factor (2); L < 5.000 -> 1,1; L = 5.000 -> 1,05; 5.000 < L < 10.000 -> 1,05 − 0,05 × (L − 5.000) ÷ 5.000; 10.000 ≤ L ≤ 20.000 -> 1; 20.000 < L < 50.000 -> 0,95 − 0,03 × (L − 20.000) ÷ 30.000; L = 50.000 -> 0,92; 50.000 < L < 100.000 -> 0,92 − 0,02 × (L − 50.000) ÷ 50.000; L ≥ 100.000 -> 0,9. Chi phí ngành Dệt = Se + Gia công Se + Gia công Hồ + Gia công Dệt + Gia công khác + (Mắc Hồ + Mắc phân băng + Cone + Dệt + Kiểm) × hệ số. (sửa 2026-11-25: hệ số lấy từ bảng discount 4.6.1 ngành Dệt của bộ tham số dùng cho phiếu — Thí Nghiệm dùng dòng "Thí nghiệm", còn lại dòng "Đại trà" có mốc chứa số mét mộc, xét đúng ≥ / > / ≤ / < theo from_inclusive / to_inclusive; theo bậc, không chia đều. Bộ tham số cũ đánh dấu interpolate = Yes thì tính chia đều như công thức Excel nêu trên, để phiếu cũ giữ số; không có dòng nào khớp -> hệ số 1 và cảnh báo "Không có hệ số sản lượng cho <SL> m mộc trong bảng discount Dệt. Liên hệ SO.") (sửa 2026-11-25: Gia công nhuộm -> không dùng, như Vải Nhuộm; Gia công dệt dùng bảng discount Dệt như phiếu thường) | - |
| BR-24 | **Hệ số theo mã hàng:** với mã vải của costsheet, mỗi dòng 4.7 active và effective_from ≤ ngày tính giá: định mức của [công đoạn, khoản mục] = định mức × multiplier + addition, trước khi nhân số lượng (sửa 2026-12-25, BR-224: công đoạn + khoản mục nào đã có hệ số của khách hàng thì dùng hệ số của khách, không dùng dòng 4.7) | - |
| BR-25 | **Nhuộm TCDN** (đ/m TP, khi không phải Mộc). Đặt `co` = độ co (BR-13). Hệ số TCDN h: số mét ≥ 50.000 -> 0,95; ngược lại nếu (đã chọn nguyên liệu và cấp màu) hoặc extra_cost_type = Nhuộm -> (≤ 150 m: 1,2; khác 1); ngược lại (≤ 100 m: 1,5; khác 1) (sửa 2026-11-25: các mốc và hệ số lấy từ bảng discount 4.6.1 ngành Nhuộm TCDN; điều kiện "Nhuộm" khi đã chọn nguyên liệu và cấp màu hoặc extra_cost_type = Nhuộm, còn lại "Partial"; dòng mốc ≥ 50.000 m xét trước). (a) Tiêu chuẩn: mã "Nhuộm tiêu chuẩn-<NL>-<cấp màu>" trong 4.5.10; Blended = Σ tỷ trọng × dòng từng cấp màu (Khăn không có White; Cotton/Nylon, Cotton/Poly không có Special). Hóa chất = (giá phẩm nhuộm đặc biệt nếu có, ngược lại Hóa chất của bảng) ÷ (1 − co) ÷ 250 × g/m mộc; 6 khoản mục khác = bảng ÷ (1 − co). (b) WR: hóa chất = NhuomTCDN_HoaChat[wr_chemical, nhóm 1 nếu g/m2 mộc ≤ 150, ngược lại 2] ÷ 250 × g/m mộc ÷ (1 − co); khoản mục = dòng "WR" ÷ (1 − co) ÷ (1 − tiêu hao). (c) Mỗi công đoạn ngoài quy trình: tiêu hao t từ bảng; với công đoạn xưởng "Phụ trợ" thì không chia (1 − co). Hóa chất: CPB = HoaChat[CPB theo NL] ÷ 250 × g/m mộc; Coating/Bonding/Santa/Soaping = giá sales nhập (chưa nhập = "liên hệ TCDN", tính 0); Suse… = HoaChat[Suse] ÷ 250 × g/m mộc; Mercerzing = HoaChat[Mercerzing] ÷ 250 × g/m mộc; khác = Hóa chất bảng ÷ (1 − co) ÷ 250 × g/m mộc; mọi trường hợp ÷ (1 − t). Khoản mục: CPB lấy dòng CPB theo NL; khác lấy bảng; ÷ (1 − co) ÷ (1 − t). (d) Tính năng đặc biệt = giá sales nhập (chưa có = "liên hệ TCDN", tính 0). (e) Mỗi dòng: chi phí/m = (hóa chất + tổng khoản mục) × h. (f) Chi phí phát sinh (khi có) = Σ 7 khoản mục × h, và khi đó tổng nhuộm chỉ gồm chi phí phát sinh + gia công ngoài. (g) Gia công ngoài = đơn giá × h. Tổng nhuộm/m = Σ dòng. (sửa 2026-11-25: Gia công dệt -> không tính nhuộm, như Mộc) (sửa 2026-12-25: giá hóa chất Santa / Bonding / Coating / Soaping hoặc tính năng đặc biệt **bằng 0** cũng cảnh báo như chưa nhập; 6 khoản sản xuất của công đoạn vẫn tính đủ; cảnh báo không chặn gửi duyệt) | Thiếu giá hóa chất cho <công đoạn>: đang tính 0 (liên hệ TCDN). |
| BR-26 | **Nhuộm HCM** (đ/kg TP, khi không phải Mộc). k = khổ (1, 2, 3); x2 = hcm_small_lot_factor nếu Thí Nghiệm hoặc Kg TP < hcm_small_lot_kg, ngược lại 1 (sửa 2026-11-25: lấy từ bảng discount 4.6.1 ngành Nhuộm HCM: Thí Nghiệm -> dòng "Thí nghiệm", còn lại dòng "Đại trà" có mốc chứa Kg TP). (a) Tiêu chuẩn = NhuomHCM_TieuChuan[loại vải, cấp màu] (Blended = Σ tỷ trọng × từng cấp màu); HCTN và Tiền lương × x2; mọi khoản mục ÷ k. (b) Công đoạn đặc biệt: NhuomHCM_CongDoan[tên]; HCTN, Tiền lương × x2; ÷ k. (c) Tính năng đặc biệt: NhuomHCM_TinhNang[tính năng, loại vải], không có thì [tính năng, rỗng]; HCTN, Tiền lương × x2; ÷ k; không có cả hai -> lỗi. (d) Chi phí đặc biệt = đ/kg sales nhập. (e) Chi phí phát sinh (khi có) = Σ 7 khoản mục, và khi đó tổng nhuộm chỉ gồm chi phí phát sinh + gia công. (f) Gia công = đ/kg. Tổng nhuộm/kg = Σ; Tổng nhuộm/m = Tổng/kg ÷ m/kg TP. (sửa 2026-11-25: Gia công dệt -> không tính nhuộm, như Mộc) | Tính năng <tên> không có định mức cho nguyên liệu <loại vải>. |
| BR-27 | **Tổng chi phí và giá vốn:** Chi phí nhuộm = Số mét TP cần × Tổng nhuộm/m. Thanh lý B/C = Số mét B/C bán được × bc_fabric_price; Số mét B/C bán được = Số mét mộc × %B/C mộc + (Số mét TP cần − order_meters); nếu Vải Nhuộm (không có mộc B/C, BR-18): = Số mét TP cần − order_meters. Phần tiêu hao nhuộm và độ co không bán được nên không trừ. Phiếu Mộc ra số như cũ. (sửa 2026-12-08 theo email sales và file Excel 2026 12 08 ô E15: trước đây Thanh lý B/C = (Số mét mộc − Số mét TP cần) × bc_fabric_price + (Số mét TP cần − order_meters) × bc_fabric_price, trừ luôn tiêu hao nhuộm và độ co) Tổng chi phí = Chi phí sợi + Chi phí ngành Dệt + Chi phí nhuộm − Thanh lý B/C; nếu Vải Nhuộm: = greige_buy_price × Số mét mộc + Chi phí nhuộm − Thanh lý B/C. Đơn giá (đ/m) = Tổng chi phí ÷ order_meters. Giá vốn = Đơn giá + Σ cogs_extra_lines. USD = đ ÷ tỷ giá. (sửa 2026-11-25: Gia công dệt -> Tổng chi phí = Chi phí ngành Dệt (BR-89); Gia công nhuộm -> Tổng chi phí = Chi phí nhuộm (BR-90); cả 2 loại Thanh lý B/C = 0) | - |
| BR-28 | **Lợi nhuận:** Giá bán (đ/m) = sell_price_input × tỷ giá nếu USD. GP = Giá bán − Giá vốn; GP% = GP ÷ Giá bán. S&A = Giá vốn × sa_rate. OP = GP − S&A − commission − freight_insurance − interest_cost; OP% = OP ÷ Giá bán. Giá có VAT = Giá bán × (1 + vat_rate). Cảnh báo (không chặn, tô màu cho người duyệt) khi GP% < gp_threshold hoặc OP% < op_threshold | GP% (<x>%) thấp hơn ngưỡng <y>%. / OP% (<x>%) thấp hơn ngưỡng <y>%. |
| BR-29 | **F&I theo loại giá:** CIF, CIP -> freight_insurance bắt buộc > 0 (F&I); CPT -> bắt buộc > 0 (phí vận chuyển); FOB, EXW, FCA -> freight_insurance = 0 và ô bị ẩn | Loại giá <loại> cần nhập chi phí vận chuyển (và bảo hiểm). |
| BR-30 | **Trạng thái:** Nháp -> Chờ duyệt (UC-20) -> Đã duyệt (UC-21) / Trả lại (UC-22); Trả lại -> Nháp (UC-17) hoặc -> Chờ duyệt (UC-20); Đã duyệt -> Đã chốt đơn (UC-24); Nháp / Chờ duyệt / Trả lại / Đã duyệt -> Hủy (UC-25); Đã duyệt / Đã chốt đơn -> Đã thay thế (khi phiên bản sau được duyệt). Chờ duyệt -> Nháp khi chủ phiếu / SO rút lại (UC-49, BR-104) (sửa 2026-11-30: trước đây Chờ duyệt chỉ đi tới Đã duyệt / Trả lại / Hủy). Chuyển khác bị từ chối | Không thể chuyển costsheet từ "<trạng thái>" sang "<trạng thái>". |
| BR-31 | Chỉ phiếu Nháp / Trả lại sửa được, và chỉ chủ phiếu hoặc người có vai trò SO sửa (sửa 2026-11-23: thêm SO) | Costsheet đang ở trạng thái <trạng thái>, không sửa được. |
| BR-32 | Duyệt chỉ khi Chờ duyệt | Costsheet không ở trạng thái Chờ duyệt. |
| BR-33 | Trả lại bắt buộc lý do (≥ 5 ký tự) | Vui lòng nhập lý do trả lại. |
| BR-34 | Lưu phiếu Trả lại chuyển về Nháp, giữ lý do trả lại để xem | - |
| BR-35 | **Duyệt lại:** phiên bản n ≥ 2 khi gửi duyệt được duyệt tự động nếu so với phiên bản đã duyệt gần nhất: Giá bán (đ/m, làm tròn đến đồng), Giá vốn (làm tròn đến đồng) và GP% (làm tròn 0,01%) đều bằng nhau. Thay đổi chỉ ở OC, ghi chú, ngày giao, style không làm đổi 3 số này | - |
| BR-36 | Hủy bắt buộc lý do; không hủy phiếu Đã chốt đơn / Hủy / Đã thay thế. Chốt đơn chỉ khi Đã duyệt và có OC hợp lệ | Vui lòng nhập lý do hủy. / Costsheet đã chốt đơn không hủy được. / Cần nhập OC trước khi chốt đơn. |
| BR-37 | Mỗi costsheet chỉ có 1 phiên bản ở trạng thái Nháp / Chờ duyệt / Trả lại cùng lúc | Costsheet <số> đang có phiên bản <n> chưa duyệt. Hãy hoàn tất phiên bản đó trước. |
| BR-38 | Phiếu Hủy / Đã thay thế chỉ xem và sao chép | - |
| BR-39 | **Giữ số cũ:** phiếu ở trạng thái Chờ duyệt, Đã duyệt, Đã chốt đơn, Hủy, Đã thay thế không tính lại; luôn hiện kết quả đã lưu (4.20). Thay đổi tỷ giá, định mức, tham số, mã vải sau đó không ảnh hưởng | - |
| BR-40 | **OC:** dạng `KDV` + 2 số + `-` + 2 chữ + `-` + 2 chữ + `-` + 4 số + `-` + số, có thể thêm `.` + số (ví dụ KDV10-SX-LO-0726-6564, KDV10-SX-LO-0726-6564.1); app bỏ khoảng trắng, dấu phẩy thừa ở cuối, phần trong ngoặc. Main OC = phần trước dấu chấm. Một OC chỉ được gắn cho 1 costsheet ở trạng thái Đã chốt đơn (phiên bản mới nhất). (sửa 2026-12-09: từ nay mỗi OC chỉ được ở 1 costsheet ở mọi trạng thái, xem BR-169; chốt đơn tự động theo BR-170) | OC "<OC>" sai định dạng. Ví dụ đúng: KDV10-SX-LO-0726-6564.1 / OC <OC> đã được chốt ở costsheet <số>. |
| BR-41 | Số costsheet `CS-<mã KH>-YYYY-NNNNN`: mã KH của khách hàng lúc tạo; YYYY = năm tạo; NNNNN tăng dần trong năm, chung cho mọi khách hàng, không trùng. Sao chép tạo số mới (theo khách hàng của bản sao); phiên bản mới giữ số; đổi khách hàng hoặc mã KH sau khi tạo không đổi số | - |
| BR-47 | **Sửa thông số vải trên phiếu:** chỉ khi mã vải có nguồn "Nhập tay" và phiếu Nháp / Trả lại. Mã có nguồn Peace / WFX: thông số và sợi chỉ đọc. Thông số đã sửa chỉ lưu trong phiếu, được tô màu cho người duyệt. Khi SO tải file có mã đó (nguồn đổi thành Peace / WFX), lần tính lại kế tiếp của phiếu Nháp / Trả lại bỏ thông số đã sửa và dùng dữ liệu gốc | Mã vải <tcfno> lấy từ dữ liệu gốc Peace / WFX, không được sửa thông số. |
| BR-42 | **Đủ dữ liệu khi gửi duyệt:** khách hàng, thị trường, loại đơn, hình thức bán, ngày tính giá, mã vải, số mét, loại giá, giá bán; giá sợi > 0 cho mọi dòng sợi có ratio > 0; nếu có Hồ thì có nguyên liệu hồ hoặc Mắc phân băng = Có / Không; nếu có Se thì có dòng Se (BR-21); Vải Nhuộm thì có giá mộc mua ngoài; không còn lỗi định mức (BR-20, BR-22, BR-26). (sửa 2026-11-25: Gia công dệt không cần giá sợi; Gia công nhuộm không cần giá sợi, giá mộc, Se, Hồ, Mắc phân băng) (sửa 2026-12-18, BR-194: Vải Nhuộm không cần giá sợi, Se, Hồ, Mắc phân băng, chỉ cần giá mộc mua ngoài; trước đây Vải Nhuộm phải có giá sợi dù màn hình ẩn thẻ Sợi) (sửa 2026-12-30, BR-243: phiếu còn mục cần điều chỉnh thì chưa gửi duyệt được) | Chưa đủ dữ liệu để gửi duyệt: <danh sách mục thiếu>. |
| BR-43 | **Dữ liệu nhuộm khi gửi duyệt** (không phải Mộc): có nguyên liệu + cấp màu, hoặc có chi phí phát sinh; Blended thì tổng tỷ trọng = 100%; HCM có nhuộm tiêu chuẩn thì có tiêu hao nhuộm; chi phí phát sinh thì có tiêu hao (HCM dye_loss_rate, TCDN extra_cost_loss_rate) và (TCDN) loại quy trình; phẩm nhuộm đặc biệt thì có giá hóa chất. Công đoạn "liên hệ TCDN" chưa có giá: cảnh báo, không chặn | Thiếu dữ liệu nhuộm: <mục>. |
| BR-44 | **Giá sợi còn hiệu lực:** khi gửi duyệt, mỗi dòng sợi có giá phải có price_entered_on cách hôm nay < yarn_price_valid_days (5) ngày làm việc. Ngày làm việc = thứ 2-6, trừ ngày lễ 4.8, đếm từ ngày sau price_entered_on đến hết hôm nay. Sửa giá, hoặc bấm "Xác nhận giá sợi hôm nay" -> price_entered_on = hôm nay | Giá sợi <tên sợi> nhập từ dd/mm/yyyy đã quá 5 ngày làm việc. Vui lòng nhập lại hoặc xác nhận giá sợi. |
| BR-45 | Giá sợi / giá bán nhập USD: price_vnd = price_input × tỷ giá của phiếu; đổi tỷ giá (khi tính lại) thì giá VND đổi theo | - |
| BR-46 | **Tham số sửa trên phiếu:** sales sửa được mọi tham số 4.6 trừ các dòng "chỉ SO"; giá trị sửa lưu theo phiếu (4.18), được tô màu và hiện giá trị mặc định bên cạnh; không bắt lý do. (sửa 2026-11-25: trên phiếu, sales sửa được **hệ số discount đang áp dụng** của từng ngành (Dệt, Nhuộm HCM, Nhuộm TCDN), **% B/C mộc / TP** đang áp dụng và 2 giá thanh lý — không sửa cả bảng; ngưỡng GP / OP, độ co tối thiểu, số ngày giá sợi chỉ SO) | - |
| BR-88 | **Bảng discount / % B/C** (thêm 2026-11-25), khi SO lưu bộ tham số: mỗi ngành + điều kiện, các khoảng mốc không chồng lên nhau (xét cả ≥ / > / ≤ / <); hệ số > 0; % B/C trong 0..1 và có đủ 3 hình thức bán (sửa 2026-11-25: 2 dòng Gia công dệt / Gia công nhuộm không bắt buộc; thiếu thì lấy theo BR-16) | Bảng discount <ngành> – <điều kiện>: khoảng <từ>–<đến> chồng lên khoảng khác. / Bảng % B/C thiếu hình thức bán <tên>. |
| BR-89 | **Gia công dệt** (thêm 2026-11-25; khách giao sợi, mình dệt ra mộc giao khách). Số lượng như Mộc: độ co = 0, tiêu hao nhuộm = 0, % B/C lấy dòng "Gia công dệt" của 4.6.2; Số mét mộc = order_meters ÷ (1 − %B/C TP) ÷ (1 − %B/C mộc). Sợi: lượng sợi từng dòng tính như BR-19 và hiện là "Sợi khách cần giao (kg)", thành tiền = 0, không bắt nhập giá sợi. Ngành Dệt tính đủ như BR-20..BR-24 (Se, gia công Se, Mắc Hồ, Mắc phân băng, Cone, Dệt, Kiểm, gia công ngoài; hệ số theo bảng discount Dệt). Nhuộm = 0. Thanh lý B/C = 0 (vải lỗi là của khách). Tổng chi phí = Chi phí ngành Dệt. Giá bán = phí gia công; GP, OP, ngưỡng như BR-28 | - |
| BR-90 | **Gia công nhuộm** (thêm 2026-11-25; khách giao mộc, mình nhuộm). Số lượng như Vải Nhuộm: Số mét mộc = Số mét TP cần ÷ (1 − tiêu hao nhuộm) ÷ (1 − độ co), không chia B/C mộc; hiện là "Mộc khách cần giao (m)". Sợi = 0, ngành Dệt = 0, không có tiền mua mộc, không bắt nhập giá mộc; không dùng hệ số số lượng Dệt. Nhuộm tính đủ như BR-25 (TCDN) / BR-26 (HCM). Thanh lý B/C = 0. Tổng chi phí = Chi phí nhuộm. Giá bán = phí gia công; GP, OP, ngưỡng như BR-28. Mỗi phiếu 1 mã vải; nhiều mã / nhiều OC trình 1 lần thuộc đợt 3 (NGC) | - |
| BR-91 | **Loại đơn khi chọn gia công** (thêm 2026-11-25): khi sales đổi Hình thức bán sang Gia công dệt hoặc Gia công nhuộm, ô Loại đơn hàng tự đặt "Gia Công"; sales sửa lại được và app giữ lựa chọn của sales. Loại đơn "Gia Công" tự nó không đổi cách tính (cách tính theo Hình thức bán) | - |
| BR-92 | **Phiếu gia công nhuộm – chi phí 1 dòng TCDN** (thêm 2026-11-25, theo file NGC). co = độ co sales gõ (4.22). (a) Nhuộm tiêu chuẩn, WR, phẩm nhuộm đặc biệt, tính năng đặc biệt: như BR-25 (a), (b), (d) với co của dòng và g/m của dòng. (b) Công đoạn ngoài quy trình (n = số lần xử lý thêm, không nhập = 0): Hóa chất = CPB -> hóa chất CPB theo nguyên liệu ÷ 250 × g/m; Santa, Bonding, Coating, Soaping -> giá hóa chất sales nhập (không chia độ co, không chia tiêu hao); Mercerizing, Suse 2 -> hóa chất bảng ÷ 250 × g/m ÷ (1 − tiêu hao); công đoạn khác -> 0; khi n > 0 hóa chất lấy từ bảng thì × n (giống file). 6 khoản còn lại = định mức bảng × (1 + n) ÷ (1 − co) ÷ (1 − tiêu hao) ÷ hệ số vận hành (4.24); công đoạn xưởng "Phụ trợ" không chia (1 − co); CPB không chia (1 − tiêu hao). (c) Mỗi dòng chi phí × hệ số chiết khấu / phụ phí h của BR-25 (số mét = số lượng của dòng; "Nhuộm" khi đã chọn nguyên liệu và cấp màu, còn lại "Partial"). (d) Tổng định mức (đ/m) = Σ các dòng chi phí. Thiếu định mức hoặc giá hóa chất: cảnh báo như BR-25 (sửa 2026-12-25: giá hóa chất bằng 0 cũng cảnh báo như BR-25) | Thiếu giá hóa chất cho <công đoạn>: đang tính 0 (liên hệ TCDN). |
| BR-93 | **Hệ số vận hành** (thêm 2026-11-25): chỉ phiếu gia công nhuộm TCDN chia 6 khoản (trừ hóa chất) của công đoạn ngoài quy trình cho hệ số 4.24 của bộ tham số; công đoạn không có trong bảng = 1; hệ số phải > 0 và ≤ 1 khi SO lưu | Hệ số vận hành <công đoạn> phải lớn hơn 0 và không quá 1. |
| BR-94 | **Phiếu gia công nhuộm – dòng HCM** (thêm 2026-11-25): tính như BR-26 với Kg TP = số lượng ÷ (1000 ÷ g/m), đ/m = đ/kg ÷ (1000 ÷ g/m); không dùng hệ số vận hành. **Báo giá riêng** (cả TCDN và HCM): 7 khoản mục quoted_items có tổng > 0 thì Tổng định mức = tổng 7 khoản đó (bỏ phần tự tính, không nhân h) | - |
| BR-95 | **Kết quả dòng và tổng** (thêm 2026-11-25): Tổng định mức – TP = Tổng định mức ÷ (1 − % B/C TP); Thành tiền chi phí = Số lượng × Tổng định mức – TP; Thành tiền giá GC = Số lượng × Đơn giá nhận GC; GP = Giá GC − chi phí; %GP = GP ÷ Thành tiền giá GC (0 khi giá GC = 0). Tổng phiếu = Σ các dòng; %GP phiếu = Σ GP ÷ Σ giá GC. Cảnh báo (không chặn) khi %GP của dòng hoặc của phiếu < gp_threshold | %GP dòng <mã hàng> (<x>%) thấp hơn ngưỡng <y>%. / %GP phiếu (<x>%) thấp hơn ngưỡng <y>%. |
| BR-96 | Số phiếu gia công `GC-<mã KH>-YYYY-NNNNN`, NNNNN tăng dần trong năm, chung mọi khách hàng | - |
| BR-97 | **Dòng hợp lệ khi lưu** (thêm 2026-11-25): mã hàng ≤ 40 ký tự, không để trống nếu dòng có số liệu; g/m, g/m2, số lượng, đơn giá ≥ 0; độ co và % B/C trong 0..< 100%; số lần xử lý thêm 0..9; tối đa 30 dòng | Dòng <n>: <tên ô> không hợp lệ. / Phiếu gia công tối đa 30 dòng. |
| BR-98 | **Đủ dữ liệu khi gửi duyệt** (thêm 2026-11-25): khách hàng, ngày tính giá, ≥ 1 dòng; mỗi dòng có mã hàng, g/m > 0, g/m2 > 0, số lượng > 0, đơn giá nhận GC > 0, và (nguyên liệu + cấp màu, hoặc ít nhất 1 công đoạn / tính năng, hoặc báo giá riêng) | Chưa đủ dữ liệu để gửi duyệt: <danh sách mục thiếu>. |
| BR-99 | **Quyền và trạng thái** (thêm 2026-11-25): phiếu gia công nhuộm dùng cùng trạng thái (Nháp, Chờ duyệt, Đã duyệt, Trả lại, Hủy) và cùng quyền xem / sửa / duyệt như costsheet (BR-30 phần Nháp -> Chờ duyệt -> Đã duyệt / Trả lại, Hủy; BR-31..BR-34, BR-52, BR-53, BR-85); không có phiên bản, OC, chốt đơn. Phiếu đã duyệt chỉ xem, xuất Excel và sao chép. Chờ duyệt -> Nháp khi chủ phiếu / SO rút lại (UC-50, BR-104) (sửa 2026-11-30) | Phiếu gia công đang ở trạng thái <trạng thái>, không sửa được. |
| BR-50 | **Khách hàng:** tên chuẩn hóa (bỏ dấu, in hoa, bỏ ký tự không phải chữ / số, gộp khoảng trắng) không được trùng; mã KH 2-8 ký tự chữ in hoa / số, không trùng. Mã KH tự tạo = 4 chữ cái đầu của tên chuẩn hóa (bỏ khoảng trắng), trùng thì thêm số 2, 3, … (ví dụ ICHI, ICHI2). Gợi ý tên tương tự: các tên có độ giống ≥ 60% hoặc chứa nhau sau chuẩn hóa, tối đa 10 | Khách hàng <tên> đã có. / Mã khách hàng <mã> đã dùng cho <tên>. |
| BR-51 | **Vai trò** (quản trị viên cấp trên `/admin`): SALES, TRUONG_TEAM, TRUONG_DON_VI, SO, PD; team FS1, FS2, DET (Team Dệt, thêm 2026-12-14, BR-188). Người có SALES hoặc TRUONG_TEAM (và không có SO) phải có đúng 1 team (FS1, FS2 hoặc Dệt) mới tạo được costsheet. Người có SO tạo được costsheet không cần team; có cả SO và 1 team FS1 / FS2 thì phiếu thuộc team đó, chỉ có SO thì phiếu thuộc team "SO" (sửa 2026-11-23: thêm SO) (sửa 2026-12-22 (c), BR-209..BR-211: thêm team GCN = Team Gia công nhuộm; người có SALES / TRUONG_TEAM + GCN chỉ lập phiếu gia công nhuộm) (sửa 2026-12-24 (b), BR-222, BR-223: "Kiêm gia công nhuộm" không tính là team; người bị tick 2 team trở lên được báo rõ đang có những team nào) | Tài khoản của bạn chưa được gán team FS1 / FS2 / Dệt. Liên hệ quản trị viên. |
| BR-52 | **Quyền xem:** SALES, TRUONG_TEAM xem phiếu của team mình; TRUONG_DON_VI, SO xem tất cả (kể cả phiếu team "SO"); chỉ PD thì không xem costsheet. Chủ phiếu và SO sửa được (BR-31) (sửa 2026-11-23: trước đây SO không sửa) (sửa 2026-12-14, BR-188: team Dệt như FS1 / FS2 – Sales / Trưởng team chỉ xem phiếu team mình, nên Sales FS1 / FS2 không thấy phiếu team Dệt và ngược lại) (sửa 2026-12-22 (c), BR-209..BR-211: team GCN như các team khác – Sales / Trưởng team GCN chỉ xem phiếu gia công nhuộm team GCN; Sales FS1 / FS2 vẫn xem phiếu gia công cũ của team mình) (sửa 2026-12-24 (b), BR-222: Sales / Trưởng team FS1, FS2 có "Kiêm gia công nhuộm" xem thêm mọi phiếu gia công nhuộm team GCN) | Bạn không có quyền xem costsheet này. |
| BR-53 | **Quyền duyệt:** phiếu team X do người có TRUONG_TEAM + team X, hoặc TRUONG_DON_VI, hoặc SO duyệt. Trưởng team, trưởng đơn vị, SO được tự duyệt phiếu do chính mình lập. Sales không duyệt. Phiếu team "SO" do SO hoặc TRUONG_DON_VI duyệt (sửa 2026-11-23: thêm SO) (sửa 2026-12-14, BR-188: phiếu team Dệt do Trưởng team + Team Dệt, Trưởng đơn vị hoặc SO duyệt) (sửa 2026-12-22 (c), BR-209..BR-211: phiếu gia công team GCN do Trưởng team + GCN, Trưởng đơn vị hoặc SO duyệt; email chờ duyệt E-03 gửi những người này như BR-148) (sửa 2026-12-22 (e), BR-217: Trưởng team + GCN duyệt mọi phiếu gia công nhuộm, kể cả phiếu do Sales FS1 / FS2 lập) | Bạn không có quyền duyệt costsheet này. |
| BR-85 | **SO toàn quyền** (thêm 2026-11-23): người có vai trò SO được làm mọi thao tác trên mọi costsheet như chủ phiếu (Tính lại, Lưu nháp, Gửi duyệt, Duyệt, Trả lại, Sao chép, Tạo phiên bản mới, Lưu OC, Chốt đơn, Hủy, In nhãn, Xác nhận giá sợi, Sửa thông số vải theo BR-47); vẫn theo luồng trạng thái BR-30 | - |
| BR-60 | Tỷ giá theo (tháng, năm) duy nhất, > 0 | Tỷ giá phải lớn hơn 0. |
| BR-61 | Tỷ giá của phiếu = tỷ giá tháng / năm của ngày tính giá; không có thì không tính được | Chưa có tỷ giá tháng MM/YYYY. Liên hệ SO cập nhật. |
| BR-62 | **Bộ định mức / tham số dùng:** bộ có effective_from ≤ ngày tính giá, gần nhất | Chưa có bộ định mức / tham số hiệu lực cho ngày dd/mm/yyyy. Liên hệ SO. |
| BR-63 | File định mức: đủ 12 sheet (sheet `Spandex` không bắt buộc; nếu có thì loại spandex là số nguyên > 0, không trùng, cộng thêm ≥ 0 (sửa 2026-11-23)), đúng cột, số ≥ 0, khóa không trùng; các khóa mà công thức cần (mọi công đoạn ở 4.5.1, mọi dòng 4.5.2-4.5.3) phải có | Sheet <sheet> dòng <n>: <lỗi>. |
| BR-64 | Ngày hiệu lực của bộ định mức / tham số không trùng bộ đã có | Đã có bộ hiệu lực từ dd/mm/yyyy. Chọn ngày khác. |
| BR-65 | Tham số tỷ lệ trong khoảng 0 ≤ x < 1; ngưỡng GP / OP trong −100%..100% | <Tham số> không hợp lệ. |
| BR-70 | File nhập: .xlsx / .xls, ≤ 20 MB, ≤ 50.000 dòng, đủ cột bắt buộc | File <tên> không đúng mẫu: thiếu cột <cột>. / File quá lớn (tối đa 20 MB, 50.000 dòng). |
| BR-71 | Lưu dữ liệu vải chỉ lưu mã hợp lệ; mã lỗi được báo lại, không chặn các mã khác | - |
| BR-72 | Mã nhập tay phải có ít nhất 1 dòng sợi WARP và 1 dòng WEFT | Cần ít nhất 1 sợi dọc và 1 sợi ngang. |
| BR-75 | **Nhãn:** theo sheet PRINT: luôn dùng thông số thành phẩm của dữ liệu gốc (khổ, g/m2, g/m, mật độ dọc / ngang), tên vải, và tối đa 6 sợi dọc + 6 sợi ngang với tỷ lệ = rate ÷ 100 × raw_rate ÷ 100. Thông số TP trống thì in trống | - |
| BR-80 | **Danh sách cảnh báo** trên phiếu: BR-05, BR-14, BR-21, BR-25 (liên hệ TCDN), BR-28, BR-44, định mức không tìm thấy, Hồ được tick nhưng chưa chọn nguyên liệu hồ / Mắc phân băng, BR-81, BR-82, BR-84 (thêm 2026-11-23; chặn gửi duyệt) | - |
| BR-81 | **Chi số chuyển đổi** (thêm 2026-11-23). Chi số (bỏ khoảng trắng thừa, in hoa) có trong danh sách 4.5.6 của bộ định mức -> lấy số của danh sách. Ngược lại tách chi số theo dấu "+" thành các phần, chi số chuyển đổi = tổng các phần: "nD" hoặc "nD/k" (filament) = n × k (không có "/k" thì k = 1); "N" hoặc "N/k" (spun, không có chữ D) = 5.316 ÷ (N ÷ k); "CB" = 20; "SP m" = số cộng thêm của spandex m (4.5.13, BR-84). n, N, m là số (cho phép số thập phân), k là số nguyên 1-9. Ví dụ: "75D/2 + CB" = 170; "20/2" = 531,6; "30 + 150D + 300D" = 627,2; "45 + 75D + SP 70" = 215,13. Phần không đúng dạng nào -> lỗi | Chi số "<chi số>" không đúng dạng. Ví dụ đúng: 75D/2 + CB, 30/2, 45 + 75D + SP 70. |
| BR-82 | **Độ săn** (thêm 2026-11-23): số nguyên từ 50 đến 3.000 T/M | Độ săn <số> không hợp lệ: phải là số nguyên từ 50 đến 3.000 T/M. |
| BR-83 | **Hệ sợi** (thêm 2026-11-23): gợi ý sẵn — chi số có chữ "D" (sau khi bỏ "SP m" và "CB") -> Filament; không có -> Spun. Sales chọn lại được; hệ sợi trên dòng (gợi ý hoặc sales chọn) dùng chọn dòng "SE - FILAMENT" / "SE - XƠ NGẮN" và tham số Se (BR-20). Gợi ý được điền khi chi số thay đổi và ô hệ sợi đang trống hoặc đang là gợi ý cũ | - |
| BR-86 | **Gợi ý dòng Se** (thêm 2026-11-23): khi phiếu chưa có dòng Se nào và có dòng sợi tick Se (bước Tính lại / tạo phiếu), app tạo sẵn 1 dòng Se cho mỗi nhóm (hướng, chi số, độ săn) của các dòng sợi tick Se: Hướng = Dọc (WARP) / Ngang (WEFT); Độ săn = số trước "T/M" của sợi; Chi số đọc từ tên sợi: mỗi phần filament "…<n>D/…/<k>" -> "nD" (thêm "/k" khi k ≥ 2), spun "<N>/<k>" -> "N/k", có "CACBON" / "CARBON" / "C.TRANG" / "C.DEN" / "C TRANG" -> thêm "+ CB"; Hệ sợi theo BR-83; SL = sản lượng Se ước tính của các dòng sợi trong nhóm (BR-19). Đọc không ra chi số thì để trống ô Chi số. (sửa 2026-12-03 theo người dùng, chọn 1a và 2a sau khi so với file Excel của Sales: trước đây sợi carbon luôn thành dòng Se riêng và chi số lấy đúng tên sợi mua) **Sợi carbon** (tên theo BR-100 a) tick Se được se chung với 1 dòng sợi chính cùng hướng, cùng độ săn: chọn dòng có SL Se ước tính × (chi số chuyển đổi sợi carbon ÷ chi số chuyển đổi sợi chính) gần SL sợi carbon nhất (2 sợi se chung dài bằng nhau, giống BR-100 c); dòng sợi chính đó thành dòng Se riêng chi số "<chi số> + CB", SL = SL sợi chính + SL sợi carbon (ví dụ "75D + CB"); không có sợi chính cùng hướng, cùng độ săn thì sợi carbon thành dòng Se riêng như trước. **Sợi spun se đôi:** phần chi số spun không có số sợi ("60") lấy số sợi trong tên sợi của mã vải ("TR 60/2 (65/35) COMPACT - 800T/M" -> "60/2"); các dòng cùng hướng, chi số, độ săn gộp làm 1 dòng (ví dụ 45/1 và 45/2 -> 1 dòng "45/2"). Sợi filament giữ chi số theo tên sợi. Sales sửa / xóa / thêm dòng tự do; đã có dòng Se thì không tạo lại. (sửa 2026-11-23) Mỗi dòng Se ghi nhận "do app gợi ý" hay "sales đã sửa": khi tính, các dòng còn là gợi ý được tạo lại theo tick Se và sản lượng Se ước tính hiện tại (đổi tick Se, đổi số mét, đổi tỷ lệ… đều cập nhật); dòng sales đã sửa hoặc tự thêm giữ nguyên; dòng sales đã xóa không tạo lại. Phiếu có dòng Se lưu trước 2026-11-23 coi như "sales đã sửa". (sửa 2026-12-04: trước đây các dòng sợi Ngang cùng chi số, cùng độ săn luôn gộp thành 1 dòng giữ chi số 1 sợi, ví dụ EC 75D + EY 75D -> "75D") **Sợi Ngang se chung nhiều sợi:** theo BR-159 (ví dụ EC 75D + EY 75D -> "75D/2") | - |
| BR-87 | (bỏ từ 2026-11-26, thay bằng BR-100) **Gợi ý cone** (thêm 2026-11-23): SL cone 1 điền sẵn = tổng SL các dòng Se Ngang; chi số cone 1 điền sẵn = chi số của dòng Se Ngang nếu các dòng Se Ngang chỉ có 1 chi số (nhiều chi số thì để trống để sales nhập). Giá trị gợi ý hiện ngay trong ô và tự cập nhật khi dòng Se Ngang đổi, tới khi sales tự sửa ô đó; sales sửa thì giữ số của sales. Không có Se Ngang thì để trống | - |
| BR-100 | **Gợi ý bảng cone – sợi se chung / se riêng** (thêm 2026-11-26, thay BR-87). Dựa trên các dòng Se Ngang (4.13). (a) Dòng Se Ngang là **sợi phụ** khi các dòng sợi Ngang tick Se có cùng chi số và độ săn với nó có tên chứa BR1, WHITE C, BLACK C, CARBON, CACBON, C.TRANG, C.DEN, C TRANG (carbon) hoặc SPANDEX (spandex), hoặc khi chi số của dòng chỉ là "CB" hay "SP m"; các dòng khác là **sợi chính**. (b) Mỗi sợi chính = 1 cone; các dòng Se Ngang cùng chi số và độ săn gộp làm 1 (cộng SL). (sửa 2026-12-04) Dòng Se Ngang se chung nhiều sợi (BR-159, chi số "nD/2") là 1 sợi chính, cone dùng đúng chi số đó ("75D/2"; có sợi carbon đi kèm -> "75D/2 + CB"); trước đây cone ghi chi số 1 sợi ("75D"). (c) Mỗi sợi phụ se chung với 1 sợi chính: chọn trong các sợi chính cùng độ săn (không có thì xét mọi sợi chính) sợi có SL × (chi số chuyển đổi sợi phụ ÷ chi số chuyển đổi sợi chính) gần SL sợi phụ nhất (2 sợi se chung dài bằng nhau); không có sợi chính nào thì sợi phụ thành 1 cone riêng. (d) Cone se chung: SL = SL sợi chính + SL các sợi phụ đi kèm; chi số = chi số sợi chính, nối " + " với phần của từng sợi phụ: carbon -> "CB" (sửa 2026-12-02 theo người dùng: mọi sợi carbon, kể cả tên BR1 / WHITE C / BLACK C; trước đây chỉ khi chi số có "CB", còn lại ghi chi số như "150D + 30D"), spandex -> "SP m" (m = số D của spandex), còn lại -> chi số sợi phụ. Ví dụ "150D + CB" (BR1 30D/6F/1 se chung với 150D), "75D/2 + CB", "40/2 + SP 40". (e) Thứ tự dòng = thứ tự sợi chính trong bảng Se. (f) Có từ 2 sợi chính cùng độ săn với một sợi phụ -> cảnh báo không chặn. (g) Dòng gợi ý được tạo lại mỗi lần tính theo dòng Se Ngang hiện tại; dòng sales đã sửa hoặc tự thêm giữ nguyên; dòng gợi ý sales đã xóa không tạo lại; một cone gợi ý trùng chi số với dòng sales đã sửa thì không tạo thêm; costsheet lưu trước 2026-11-26 có cone sales đã gõ thì giữ nguyên các dòng cone, không gợi ý thêm (giống dòng Se lưu trước, BR-86). (h) Không có dòng Se Ngang -> không có dòng gợi ý; bảng cone ẩn trừ khi phiếu đã có dòng cone (giữ để không mất số) | Kiểm tra lại cone: sợi <sợi phụ> có thể se chung với <sợi chính 1> hoặc <sợi chính 2>. |
| BR-101 | **Cần chú ý** (thêm 2026-11-27, Màn hình 3): mỗi phiếu chờ duyệt có 1 ô chữ ngắn, các mục nối bằng " · ", không có mục nào thì để trống. Costsheet: "GP dưới ngưỡng <y>%" khi GP% < gp_threshold; "OP dưới ngưỡng <y>%" khi OP% < op_threshold; "Độ co <x>%" khi độ co ≤ 5% (BR-14) hoặc có lý do ngoại lệ độ co; "Sửa <n> tham số" khi sales sửa n tham số (4.18); "Sửa thông số vải" khi fabric_overridden; "Sửa chi phí phát sinh" khi phiếu có chi phí phát sinh do ngành báo giá. Phiếu gia công nhuộm: "%GP phiếu dưới ngưỡng <y>%"; "<n> dòng %GP dưới ngưỡng"; "<n> dòng báo giá riêng". GP% / OP% (và %GP) dưới ngưỡng tô đỏ trong bảng | - |
| BR-102 | **Duyệt nhiều phiếu** (thêm 2026-11-27): mỗi phiếu được kiểm tra riêng như khi duyệt một phiếu (đang Chờ duyệt, người duyệt có quyền theo BR-53 / BR-99); phiếu không đạt thì không duyệt và báo lý do, không làm hỏng việc duyệt các phiếu khác. Phiếu có "Cần chú ý" vẫn duyệt được, chỉ được liệt kê riêng trong hộp xác nhận | Không duyệt được <số>: Costsheet không ở trạng thái Chờ duyệt. / Không duyệt được <số>: Bạn không có quyền duyệt costsheet này. |
| BR-103 | **So với phiên bản đã duyệt** (thêm 2026-11-27, Màn hình 3): costsheet phiên bản n ≥ 2 hiện "Giá bán trước → nay" và "GP% trước → nay", "trước" = phiên bản gần nhất có trạng thái Đã duyệt, Đã chốt đơn hoặc Đã thay thế; không có phiên bản như vậy (v1, hoặc chưa bản nào được duyệt) thì 2 ô để trống | - |
| BR-104 | **Rút lại** (thêm 2026-11-30, UC-49, UC-50): chỉ khi phiếu đang Chờ duyệt; chỉ chủ phiếu hoặc người có vai trò SO; phiếu chuyển Nháp, giữ số phiếu, phiên bản, mọi ô và lý do trả lại cũ (nếu có); lý do rút lại không bắt buộc (≤ 300 ký tự). Phiếu đã được duyệt / trả lại / hủy trước khi bấm thì không rút được, phiếu giữ nguyên. Không có "gỡ duyệt": phiếu đã duyệt muốn sửa thì Tạo phiên bản mới (UC-23) | Costsheet không ở trạng thái Chờ duyệt, không rút lại được. / Phiếu gia công không ở trạng thái Chờ duyệt, không rút lại được. / Chỉ người lập phiếu hoặc Phòng SO được rút lại. |
| BR-84 | **Spandex** (thêm 2026-11-23): "SP m" phải có trong bảng 4.5.13 của bộ định mức dùng cho phiếu | Chưa có số cộng thêm cho spandex SP <m>. Liên hệ SO bổ sung. |
| BR-105 | **Quy trình chuẩn hiển thị** (thêm 2026-11-30, UC-29, UC-41, UC-51, chỉ xem, không đổi số tiền): nhà máy TCDN, đã chọn Nguyên liệu nhuộm -> hiện cột "Quy trình chuẩn" (4.5.10) của dòng `Nhuộm tiêu chuẩn-<nguyên liệu>-<cấp màu>` trong bộ định mức của phiếu (BR-62), giữ nguyên chữ như file; chuỗi chỉ phụ thuộc nguyên liệu nên Blended / mọi cấp màu hiện **một dòng** (lấy dòng đầu tiên có chữ của nguyên liệu đó). Ô trong bộ định mức trống mà nguyên liệu là Yarn dyed -> "Chuẩn Bị-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói". Chưa chọn nguyên liệu -> không hiện. Nhà máy HCM -> hiện nhãn "Quy trình chuẩn" với giá trị trống ("—"). Không cảnh báo khi công đoạn ngoài quy trình trùng một công đoạn trong chuỗi | - |
| BR-106 | **File quy trình ngành** (thêm 2026-11-30, UC-52, UC-53): đọc mọi sheet có cột `ArticleName` và `Proces` / `Process` (so tên cột như mục 5); dòng thiếu mã hàng hoặc quy trình bị bỏ qua và đếm; giữ nguyên chữ quy trình (bỏ khoảng trắng thừa). Không sheet nào đủ cột thì từ chối cả file | File quy trình ngành không có sheet nào đủ cột ArticleName và Proces. |
| BR-107 | **Tìm Process reference** (thêm 2026-11-30, UC-54): chỉ nhà máy TCDN; dùng lần tải mới nhất. Costsheet: mã vải = ArticleName, hoặc mã vải = 10 ký tự đầu của ArticleName. Phiếu gia công: Mã hàng của dòng = ArticleName. So không phân biệt hoa thường, bỏ khoảng trắng. Phiếu / dòng có Số OC trùng OCNo của mã đó -> chỉ hiện quy trình của OC đó (dòng mới nhất). Không có OC trùng -> hiện các quy trình khác nhau của mã, mới nhất trước, tối đa 5, mỗi quy trình kèm số lần dùng, OC và ngày gần nhất. Không tìm thấy -> "Chưa có quy trình của ngành cho mã này." (sửa 2026-12-02: phiếu TCDN tìm trong lần tải F-10 mới nhất và mọi dòng file OC ngành Nhuộm TCDN có quy trình; cùng quy trình chỉ hiện 1 lần, số lần = tổng số dòng) | Chưa có quy trình của ngành cho mã này. |
| BR-108 | **Đổi tên công đoạn của ngành sang tên trong app** (thêm 2026-11-30): theo sheet "Tên Công Đoạn" của file TCDN (cột Stage -> cột Công đoạn QTSX): Pretreatment -> Chuẩn Bị; Singeing; Enzyming / Enzym -> Enzyming; CPB; Ageing -> Ageing room, Ageing 2 -> Ageing room 2; Suse -> Suse 1, Suse 2 / Suse 3 giữ số; Mercerizing / Mercerzing -> Mercerzing; Peach / Peaching -> Peach; Kuster / Kuster dyeing -> Kuster; High Pressure Dyeing / Low pressure dyeing / Rapid (máy nhuộm cao áp nói chung) -> Dyeing; Towel dyeing -> Nhuộm Khăn; L-Box; Dehydrator / Squeezing -> Vắt khô; Scutchar -> Xếp Vải; Open cutting -> Mở khổ; Dry / Drying -> Dry; Mid-inspection -> Kiểm Trung Gian; Tenter -> Dry (bước Dry của Quy trình chuẩn; sửa 2026-12-01: trước đây Tenter -> Setting); Pre-Setting -> Setting; W/R, WR, DWR -> WR; Curing / Curring -> Curing; Shearing; Cire; Bonding; Raising / Kimo -> Raising; Brush / Brushing -> Brush; Buffing; Print -> In Truyền Nhiệt; Coating; Santa; Soaping; Inspection, Packing -> Kiểm Hàng-Đóng Gói. Số ở cuối các công đoạn khác (Coating 2, Cire 3, Scutchar 2) = làm thêm lần nữa. Wicking -> tính năng đặc biệt "Wicking". Laminating -> gia công ngoài "Laminating". Tên khác giữ nguyên và ghi "chưa ghép được" | - |
| BR-109 | **Lấy công đoạn từ Process reference** (thêm 2026-11-30, UC-55): chỉ khi phiếu sửa được, nhà máy TCDN, đã chọn Nguyên liệu nhuộm và có Process reference. Lấy quy trình hiện đầu tiên (BR-107), đổi tên (BR-108), trừ từng công đoạn có trong Quy trình chuẩn của nguyên liệu (mỗi lần có trong chuỗi chuẩn trừ một lần). Phần còn lại: công đoạn có dòng riêng trong 4.5.10 (danh sách chọn của bảng Công đoạn ngoài quy trình) được thêm vào bảng nếu bảng chưa đủ số lần đó (costsheet: mỗi lần một dòng; phiếu gia công: một dòng, lần thứ hai trở đi tăng "Số lần xử lý thêm"); Wicking thêm vào Tính năng đặc biệt nếu chưa có; Laminating thêm một dòng "Laminating" vào bảng Gia công ngoài (đơn giá, tiêu hao để trống cho Sales nhập; phiếu gia công không có bảng này nên chỉ liệt kê trong thông báo) nếu chưa có; tối đa 13 công đoạn / 6 tính năng, phần vượt bỏ và báo. Công đoạn không có định mức riêng (Dyeing, Kuster, Ageing room…) và tên chưa ghép được chỉ liệt kê trong thông báo; riêng một bước của Quy trình chuẩn lặp lại mà không có định mức riêng (ví dụ Drying và Tenter cùng là Dry) thì bỏ qua, không báo. Không xóa dòng Sales đã nhập; không tự lưu | Đã thêm <n> công đoạn từ Process reference: <tên>. Kiểm tra lại trước khi lưu. / Không có công đoạn nào cần thêm. / Không thêm được (không có định mức riêng hoặc chưa ghép được tên): <tên>. |
| BR-110 | **Ai kiểm phần nào** (thêm 2026-12-02): vai trò `NGANH_NHUOM_HCM` thấy và kiểm phiếu có nhà máy nhuộm / đơn vị gia công HCM; `NGANH_NHUOM_TCDN` thấy phiếu TCDN; SO làm được mọi việc của cả 2 ngành (như BR-85). Phiếu cần kiểm: costsheet hình thức bán Vải Thành Phẩm / Vải Nhuộm / Gia công nhuộm (không Mộc, không Gia công dệt), trạng thái Chờ duyệt / Đã duyệt / Đã chốt đơn, phiên bản đang dùng (không Đã thay thế); phiếu gia công nhuộm cùng các trạng thái đó, mỗi dòng mã hàng kiểm riêng. Ngành chỉ xem, không sửa phiếu. Ngành Dệt làm đợt sau | Bạn không có quyền kiểm phiếu của ngành <ngành>. |
| BR-111 | **Trạng thái ngành** (thêm 2026-12-02): Chờ kiểm khi chưa có kết quả 4.27 nào cho phiếu / dòng này, hoặc kết quả mới nhất có trước lần gửi duyệt gần nhất của phiếu (Sales gửi duyệt lại sau khi sửa -> kiểm lại); còn lại = kết quả mới nhất (Đã duyệt / Từ chối). Phiên bản mới (UC-23) là phiếu mới, bắt đầu Chờ kiểm khi tới Chờ duyệt. Phiếu gia công (chưa lưu lịch sử gửi duyệt): dòng về Chờ kiểm khi phần nhuộm hoặc Số OC của dòng đã đổi so với lúc ngành kiểm, hoặc ngành đã từ chối lúc phiếu Chờ duyệt và phiếu đã được gửi duyệt lại. Kiểm của ngành không chặn Duyệt / Chốt đơn của Sales (người dùng chọn 3a) | - |
| BR-112 | **Chỗ lệch (gap)** (thêm 2026-12-02), chỉ so phần ô có dữ liệu ở quy trình thật (BR-114): (a) Nguyên liệu: chữ ngành ghi khác Nguyên liệu nhuộm trên phiếu (so không dấu, không phân biệt hoa thường) -> "Nguyên liệu: ngành <x>, Sales <y>"; (b) Cấp màu: tương tự; TCDN coi Middle = Medium; (c) chỉ TCDN, khi có Quy trình: các công đoạn / tính năng / gia công ngoài cần thêm theo BR-108, BR-109 (quy trình trừ quy trình chuẩn của nguyên liệu trên phiếu) so với công đoạn ngoài quy trình (đếm cả số lần xử lý thêm), tính năng đặc biệt, gia công ngoài Sales đã nhập: có trong quy trình mà Sales không có -> "Thiếu: <tên>"; Sales có mà quy trình không có -> "Dư: <tên>"; tên chưa ghép được -> "Chưa ghép được: <tên>"; (d) HCM: chưa so công đoạn (chưa có bảng đổi tên), hiện nguyên văn quy trình để ngành tự đối chiếu. Không có quy trình thật hoặc các ô để trống -> không so, hiện "Không có dữ liệu để so, ngành tự kiểm theo số Sales nhập." | - |
| BR-113 | **Từ chối** (thêm 2026-12-02): bắt buộc lý do ≥ 5 ký tự. Phiếu Chờ duyệt -> chuyển Trả lại như UC-22 với lý do "Ngành <ngành> từ chối: <lý do>", lịch sử ghi "Trả lại" kèm lý do trên; Sales sửa ngay trên phiếu rồi gửi duyệt lại. Phiếu gia công: từ chối 1 dòng -> cả phiếu Trả lại. Phiếu Đã duyệt / Đã chốt đơn -> giữ nguyên trạng thái, Sales thấy ở Việc chờ tôi "Ngành yêu cầu" để tạo phiên bản mới (UC-23) | Vui lòng nhập lý do từ chối (ít nhất 5 ký tự). |
| BR-114 | **Ghép OC** (thêm 2026-12-02): Số OC so không phân biệt hoa thường, bỏ khoảng trắng, phải trùng nguyên chuỗi (kể cả đuôi ".1"). Costsheet: Số OC đầu phiếu; phiếu gia công: Số OC của dòng. Nhiều phiếu cùng OC -> lấy phiên bản đang dùng mới nhất. Quy trình thật của 1 phiếu: dòng của ngành có OC trùng (file OC mới nhất trước, rồi quy trình ngành 4.25); phiếu chưa có OC -> không có quy trình thật (ngành có thể yêu cầu Sales nhập OC, BR-115) | - |
| BR-115 | **Yêu cầu Sales** (thêm 2026-12-02): (a) "Tính giá cho OC": OC chưa có phiếu Chờ duyệt trở đi; tự chuyển "Sales đã hoàn thiện" khi có costsheet / dòng phiếu gia công mang OC đó tới Chờ duyệt; (b) "Nhập OC cho phiếu": phiếu chưa có OC; tự "Sales đã hoàn thiện" khi phiếu (hoặc phiên bản mới của nó) có Số OC. Yêu cầu "Sales đã hoàn thiện" hiện cho ngành ở Màn hình 9 với nút "Mở phiếu"; ngành kiểm xong thì yêu cầu thành "Đã đóng"; ngành tự đóng được. Không gửi email (ngoài khả năng của app): báo trong app + xuất Excel F-12 để ngành tự gửi (sửa 2026-12-03: app gửi email E-06 cho Sales nhận yêu cầu, BR-148; báo trong app và F-12 giữ nguyên). Một OC chỉ có 1 yêu cầu đang mở mỗi ngành | OC <số> đã có yêu cầu đang chờ Sales (<số yêu cầu>). |
| BR-116 | **File OC ngành** (thêm 2026-12-02): F-11; thiếu cột OC -> "File OC không có cột OC."; dòng không có OC bỏ qua; OC trùng trong file giữ dòng cuối; quá 2.000 dòng -> từ chối cả file | File OC không có cột OC. / File OC quá 2.000 dòng, vui lòng chia nhỏ. |
| BR-117 | **Duyệt hàng loạt** (thêm 2026-12-02): chỉ các dòng ghép được của 1 lần tải, đang Chờ kiểm; dòng đã Đã duyệt / Từ chối trước đó không đổi; dòng có chỗ lệch nhưng ngành không đánh Từ chối cũng được duyệt (người dùng chọn 3a); hỏi lại 1 lần trước khi làm | Dòng <n>: vui lòng nhập lý do từ chối. |
| BR-118 | **Gợi ý Sales** (thêm 2026-12-02): theo khách hàng (cột Buyer của file OC hoặc ngành chọn): Sales lập costsheet / phiếu gia công gần nhất cho khách đó (so tên không dấu, không phân biệt hoa thường); không có -> để trống, ngành chọn từ danh sách người có vai trò Sales / Trưởng team / SO. (sửa 2026-12-02 theo người dùng: không gợi ý và không đưa vào ô chọn người lập phiếu team SO; OC đã có phiếu Nháp thì vẫn ghi đúng người lập phiếu đó) | - |
| BR-119 | **Ai lập báo cáo doanh thu** (thêm 2026-12-02): vai trò ngành lập / xem / chốt báo cáo của ngành mình (Ngành Nhuộm HCM -> Nhuộm HCM, Ngành Nhuộm TCDN -> Nhuộm TCDN, `NGANH_DET_HCM` -> Dệt HCM); SO mọi ngành. Ngành Dệt HCM chỉ có báo cáo (chưa có duyệt giá ngành) | Bạn không có quyền xem báo cáo của ngành <ngành>. |
| BR-120 | **Ghép OC và đơn giá đ/m** (thêm 2026-12-02): OC so như BR-114. (sửa 2026-12-09: thứ tự chọn costsheet theo BR-171; trước đây Đã duyệt và Đã chốt đơn ngang nhau) Ưu tiên phiếu có OC trùng: costsheet phiên bản đang dùng ở Đã duyệt / Đã chốt đơn (không có thì Chờ duyệt) và dòng phiếu gia công nhuộm của phiếu đã duyệt; nhiều phiếu cùng OC lấy phiếu duyệt gần nhất. Ngành và nhà máy phải khớp (Nhuộm HCM / TCDN theo nhà máy nhuộm; Dệt HCM = phiếu có phần dệt: không phải Vải Nhuộm / Gia công nhuộm). Đơn giá đ/m 7 khoản lấy từ kết quả tính đã lưu của phiếu: Nhuộm = dòng "Nhuộm" (phiếu gia công: khoản mục của dòng); Dệt = dòng "Se" + dòng "Dệt" (đ/m mộc); GC ngoài = gia công ngoài của phần đó. OC không có phiếu: dùng 8 cột đ/m trong file nếu có (nguồn "File ngành"), không có thì đơn giá 0, dòng ghi "Chưa có đơn giá" và vào bảng OC chưa có đơn giá. File thiếu cột OC / Sản lượng hoặc sản lượng không phải số > 0 (sửa 2026-12-21, BR-195: OC không có phiếu chỉ dùng 8 cột đ/m của file cho dòng Loại hàng "HT"; dòng khác "Chưa có đơn giá". Trạng thái phiếu được lấy giữ như trên: Đã chốt đơn, Đã duyệt, Chờ duyệt) | File sản lượng thiếu cột OC hoặc Sản lượng. / Dòng <n>: sản lượng phải là số lớn hơn 0.  |
| BR-121 | **Loại hàng** (thêm 2026-12-02, người dùng chọn 3a): phiếu trong app: team + hình thức bán -> FS1 / FS2 (team; phiếu team SO ghi "SO") + "-GC" khi Gia công nhuộm / Gia công dệt hoặc phiếu gia công nhuộm, "-FOB" còn lại cho FS2 (như file mẫu: FS1, FS2-FOB, FS2-GC); Dệt HCM ghi "Hàng CTY" / "Hàng GC". OC không có phiếu: theo cột "Loại hàng" của file (trống = "Khác") (sửa 2026-12-14, BR-188: phiếu team Dệt ghi "DET", thêm "-GC" khi gia công: "DET-GC"; báo cáo ngành Dệt HCM vẫn "Hàng CTY" / "Hàng GC") (sửa 2026-12-22 (d), BR-212: báo cáo Dệt HCM ghi "Hàng CTY" / "Hàng NGC" / "NGC se"; trước đây "Hàng GC") | - |
| BR-122 | **Tính tiền** (thêm 2026-12-02): thành tiền từng khoản = Sản lượng × đ/m; Tổng doanh thu = tổng 8 khoản. Chênh lệch nhận gia công (chỉ hàng GC) = Sản lượng × (giá nhận gia công đ/m − tổng đ/m của ngành): costsheet Gia công nhuộm / Gia công dệt dùng giá bán đ/m; phiếu gia công nhuộm dùng đơn giá nhận GC của dòng. Tổng hợp BCDT_SO: Sản lượng; Doanh thu hàng công ty (không phải GC); Doanh thu hàng nhận gia công; Chênh lệch DT nhận gia công; Tổng doanh thu; tổng từng khoản; GC ngoài; mỗi số kèm USD (BR-123) (sửa 2026-12-21, người dùng chọn 4a: Tổng doanh thu = Doanh thu hàng công ty + Doanh thu hàng nhận gia công + Chênh lệch DT nhận gia công, cả VND và USD; trước đây không cộng chênh lệch. Dòng HT và dòng đơn giá file là hàng công ty. GC ngoài tách 2 dòng "GC ngoài – toàn quy trình" (GC? = full) và "GC ngoài – công đoạn" (còn lại), BR-199) | -  |
| BR-123 | **Đổi USD** (thêm 2026-12-02, người dùng chọn 4a): chia cho tỷ giá tháng báo cáo (4.4); chưa có tỷ giá tháng đó -> cột USD để trống và báo "Chưa có tỷ giá tháng <MM>/<YYYY>." (sửa 2026-12-21, BR-200: chia cho tỷ giá báo cáo ngành của năm báo cáo (4.41), không dùng tỷ giá tháng) | Chưa có tỷ giá tháng <MM>/<YYYY>.  |
| BR-124 | **Chốt tháng** (thêm 2026-12-02, người dùng chọn 6a): báo cáo Đã chốt giữ nguyên số (không tính lại khi phiếu đổi), không tải lại file được; chỉ xem và xuất Excel | Báo cáo tháng <MM>/<YYYY> đã chốt, không tính lại được. |
| BR-127 | **Nhận mẫu file costsheet Excel** (thêm 2026-12-02, người dùng chọn 1a, 4a): file phải có sheet `CostSheet` với tiêu đề "BẢNG TÍNH GIÁ ĐƠN HÀNG VẢI DỆT" (sửa 2026-12-03, người dùng chọn 4a, 5a: trước đây chỉ nhận đúng tên sheet `CostSheet`, mẫu khác chỉ báo chung: app tìm trang có tiêu đề "BẢNG TÍNH GIÁ ĐƠN HÀNG VẢI DỆT" ở dòng đầu, tên trang tùy ý; có 1 trang -> đọc trang đó; có từ 2 trang -> Sales chọn trang trong ô "Trang tính giá" rồi kiểm tra lại; không có trang nào thì đọc sheet `CostSheet` nếu có. File gia công nhuộm (tiêu đề có "GIA CÔNG NHUỘM") và mẫu cũ (ô B3 "CẬP NHẬT: <ngày>" trước năm 2025) báo rõ là chưa nhận; tải file gia công nhuộm để sau). Nhà máy nhuộm nhận theo mẫu: phần nhuộm có nhãn "Nguyên liệu Nhuộm:" và "Ngoài QT tiêu chuẩn" -> TCDN; có nhãn "Công đoạn đặc biệt" và "Chọn loại khổ" -> HCM. Mỗi lần 1 file (sửa 2026-12-10: nay 1–30 file mỗi lần, mỗi file kiểm riêng theo quy tắc này, BR-183) | File không đúng mẫu tính giá vải dệt (không có sheet CostSheet). / Không nhận ra file là mẫu HCM hay TCDN. / File có <n> trang tính giá: <tên các trang>. Chọn trang cần tải rồi bấm Kiểm tra file. / File là mẫu tính giá gia công nhuộm, chưa nhận ở đây. Chức năng này chỉ nhận mẫu tính giá vải dệt HCM / TCDN năm 2025–2026; phiếu gia công nhuộm nhập ở trang Gia công nhuộm. / File dùng mẫu tính giá cũ (cập nhật <ngày>), chưa nhận. App chỉ nhận mẫu tính giá năm 2025–2026: hãy chép số sang mẫu mới rồi tải lại. |
| BR-128 | **Các ô đọc từ file** (thêm 2026-12-02, người dùng chọn 2a, 5a; vòng 2 "ok"): chỉ đọc ô Sales điền, app tính lại mọi giá theo định mức / tham số / tỷ giá của app (BR-61, BR-62). (a) Đầu phiếu: Khách hàng, Thị trường, Loại đơn hàng, Số PO# (ghi vào Ghi chú "PO: <số>"), Style, Hình thức bán, Ngày giao hàng, Giá vải mộc (đ/m), Ngày tính giá (trống = hôm nay), Mặt hàng (mã vải), Số lượng (m); Loại giá do Sales chọn trên màn hình tải; người lập = người tải (ô "Nhân viên Sales" không dùng). (b) Dòng sợi: app lấy dòng sợi theo mã vải như UC-15; với từng dòng app, dòng file cùng hướng (WARP / WEFT) và cùng tên sợi (bỏ khoảng trắng, không phân biệt hoa thường) cho: giá (đ/kg, đơn vị VND, ngày nhập giá = ngày tính giá), tỷ lệ sợi cặn (cột Sợi cặn), thuế (%) (cột N "Thuế (%)", thêm 2026-12-08 theo mẫu 2026 12 08 của cả TCDN và HCM; ô trống hoặc file mẫu cũ không có cột này -> 0%; số ngoài 0 ≤ x < 100% -> lỗi BR-129 "Ô N<dòng>: thuế (%) của sợi <tên> phải từ 0 đến dưới 100."). (c) (sửa 2026-12-02 vòng 3, người dùng "ok": trước đây lấy đúng như file) Tick Se, tick Hồ, bảng Se và bảng cone: app tự xác định như phiếu tạo tay (BR-06..BR-09, BR-86, BR-100), phiếu dùng số của app; số trong file chỉ để so (BR-131). Nguyên liệu hồ, mắc phân băng, gia công Se / Hồ / Dệt / khác: lấy theo file. (d) Tham số trong file khác bộ tham số của app (tiêu hao nhuộm, độ co, % mộc B/C, % TP B/C, giá thanh lý sợi cặn / TP B/C, hệ số lượng, S&A, VAT) -> giữ số của file, ghi như Sales sửa tham số (4.18), và ghi vào điểm bất thường (BR-131). (e) Nhuộm TCDN: nguyên liệu, cấp màu (+ tỷ trọng khi Blended), phẩm nhuộm đặc biệt + giá, hóa chất WR, công đoạn ngoài quy trình + giá hóa chất, tính năng đặc biệt + giá, chi phí phát sinh, gia công ngoài (tên, đ/m, tiêu hao). Nhuộm HCM: nguyên liệu, cấp màu (+ tỷ trọng), khổ, tiêu hao quy trình, công đoạn đặc biệt, tính năng đặc biệt, chi phí đặc biệt, chi phí phát sinh, gia công. (f) Giá bán: ô USD có số -> USD, không thì ô VND; chi phí phát sinh vào giá vốn (tên, đ/m, ghi chú); Commission, vận chuyển & bảo hiểm, lãi vay (ô USD đổi ra đ/m theo tỷ giá của app). Ô trống = để trống như phiếu tạo tay | - |
| BR-129 | **Lỗi không tạo phiếu** (sửa 2026-12-30, BR-242: phần lớn lỗi nay vẫn tạo phiếu nháp kèm mục cần điều chỉnh; chỉ còn 3 nhóm lỗi không tạo được; phần dưới là quy tắc trước đó, vẫn dùng để nhận ra lỗi) (thêm 2026-12-02, người dùng chọn 6b; vòng 2 "ok"): có bất kỳ lỗi nào thì không tạo phiếu, hiện hết lỗi, mỗi lỗi ghi ô / dòng trong file. Lỗi (sửa 2026-12-08, BR-161: trước đây thiếu Khách hàng, khách hàng không có trong danh mục hoặc khớp nhiều tên cũng là lỗi; nay Sales chọn khách hàng trên khung tải): thiếu Thị trường / Loại đơn hàng / Hình thức bán / Mặt hàng / Số lượng; khách hàng không có trong danh mục (4.9) (sửa 2026-12-03, người dùng chọn 3a: tên trong file không trùng tên danh mục nhưng nằm trong đúng 1 tên của danh mục, không phân biệt hoa thường, dấu, thì app lấy tên danh mục và ghi điểm bất thường nhóm "Khách hàng"; nằm trong nhiều tên thì báo lỗi; trước đây phải trùng tên); giá trị không có trong danh sách (thị trường, loại đơn, hình thức bán, nguyên liệu, cấp màu, công đoạn, tính năng, hóa chất WR…); mã vải không có (BR-03); dòng sợi trong file khác dòng sợi của mã vải (thiếu, dư hoặc khác tên); dòng sợi có tỷ lệ > 0 mà không có giá (sửa 2026-12-18, BR-194: chỉ với Mộc / Vải Thành Phẩm; Gia công dệt không bắt giá; Vải Nhuộm / Gia công nhuộm không kiểm bảng sợi; trước đây mọi hình thức bán); ô số không phải số (sửa 2026-12-02 vòng 3: bỏ lỗi chi số / độ săn của bảng Se, cone vì app tự xác định, chỗ khác thành điểm bất thường BR-131); chưa có tỷ giá / bộ định mức (BR-61, BR-62) (sửa 2026-12-30, BR-234: sợi trong file được so với cả WFX và Peace trước khi báo lỗi) (sửa 2026-12-30, BR-235: tên sợi tương đương được coi là một) | Ô <ô> (<nhãn>): vui lòng nhập <tên>. / Ô <ô>: khách hàng "<tên>" chưa có trong danh mục khách hàng. / Ô E4: khách hàng "<tên>" khớp nhiều tên trong danh mục (<các tên>). Hãy ghi đúng tên khách hàng. / Ô <ô>: "<giá trị>" không có trong danh sách <tên danh sách>. / Dòng sợi <WARP/WEFT>: file có "<tên>" nhưng mã vải <mã> không có sợi này. / Dòng sợi <WARP/WEFT>: mã vải <mã> có sợi "<tên>" nhưng file không có. / Ô <ô>: sợi "<tên>" chưa có giá. / Ô <ô>: "<giá trị>" không phải số. |
| BR-130 | **So sánh Excel – App** (thêm 2026-12-02, người dùng chọn 3a; vòng 2 "ok"): các phần: Sợi + tiêu hao (Excel ô "CP Sợi + Tiêu Hao" dòng VND = tiền sợi ÷ (mét mộc × (1 − % mộc B, C)), sửa 2026-12-02 sau khi thử file thật: trước đây chia số mét đặt), Se ("Chi phí Se Ngành Dệt" VND), Dệt ("CM Dệt" VND), Nhuộm (đơn giá nhuộm đ/m), Giá vốn (VND), Giá bán (VND), GP % — so với kết quả app vừa tính. Chênh lệch = App − Excel; % = chênh lệch ÷ Excel. Dòng lệch quá 1% tô màu để Sales chú ý; không chặn việc tạo phiếu. Bảng lưu cùng 4.31, không tính lại khi phiếu sửa sau đó | - |
| BR-131 | **Điểm bất thường của file** (thêm 2026-12-02, vòng 3 người dùng "ok": 1a 2a 3a 4a): app so file với cách app tự xác định, mỗi chỗ khác là 1 dòng 4.31b; không chặn tạo phiếu (lỗi thật vẫn theo BR-129). Kiểm: (a) tick Se / tick Hồ từng sợi: file khác app; (b) bảng Se: dòng có trong file mà app không có / app có mà file không có (theo hướng, chi số, độ săn), cùng dòng mà số kg lệch quá 1%; (c) bảng cone: chi số khác hoặc số kg lệch quá 1%; (d) tỷ lệ sợi trong file khác tỷ lệ của mã vải quá 0,1 điểm %; (e) tỷ giá trong file khác tỷ giá app dùng (BR-61); (f) tham số trong file khác bộ tham số chung (BR-128 d); (g) công đoạn nhuộm TCDN: công đoạn ngoài quy trình trong file thiếu / dư so với quy trình ngành của mã hàng (BR-107, như nút "Lấy công đoạn"); không có quy trình ngành thì không so; (h) phần giá lệch quá 1% trong bảng so sánh (BR-130). Danh sách hiện lúc kiểm tra file và lưu cùng phiếu | - |
| BR-132 | **Bảng đơn giá hóa chất** (thêm 2026-12-03, người dùng chọn: SO tải, 6a): F-16 đọc từ dòng tiêu đề có "Material Name"; dòng tên trống bỏ qua; dòng đơn giá trống hoặc 0 bỏ qua kèm cảnh báo (file hiện có 26 dòng như vậy); đơn giá không phải số -> lỗi. Loại tiền trống -> **USD khi đơn giá gốc < 500, ngược lại VND** (như công thức ô D của sheet "Don gia HC"); file mẫu app xuất có cột Loại tiền đã điền để SO sửa về sau. Đơn giá đ/kg = đơn giá gốc (VND) hoặc đơn giá gốc × tỷ giá của bảng (USD). Tên trùng: dùng dòng đầu tiên (như VLOOKUP của file) và cảnh báo. Hóa chất pha (4.32b) tính theo số phần. Báo giá dùng bảng có ngày hiệu lực ≤ ngày tính, mới nhất. Hóa chất trong toa không có trong bảng: tính 0, cảnh báo, không gửi duyệt được | Dòng <n>: đơn giá của <tên> phải là số. / Dòng <n>: <tên> chưa có đơn giá, không lưu dòng này. / Dòng <n>: loại tiền phải là VND hoặc USD. / Hóa chất <tên> có <k> dòng, app dùng dòng <n>. / Đã có bảng đơn giá hóa chất hiệu lực từ <ngày>. / Chưa có bảng đơn giá hóa chất hiệu lực vào ngày <ngày>. / Hóa chất <tên> chưa có trong bảng đơn giá hóa chất: đang tính 0. |
| BR-133 | **Giá Coating** (thêm 2026-12-03, theo trang Coating; người dùng chọn 1a): mỗi lớp keo: gam hóa chất i / m = phần i ÷ Σ phần của lớp × G/Y keo ÷ 0,9144 × 1,03 (hao 3%); giá lớp = Σ gam i × đơn giá i (đ/kg) ÷ 1.000. Giá mã (đ/m) = Σ các lớp (không giới hạn số lớp; file cộng tối đa 4). **Mọi hóa chất trong toa đều được tính** (sửa so với file: công thức ô CA của file dừng ở cột EJ nên bỏ sót NEOSEED NR-8800 và JS-177T; CT-306, CT-385, CT-390 vì vậy cao hơn file). USD/m = đ/m ÷ tỷ giá tháng của ngày tính (4.4) | Lớp <n>: G/Y keo phải lớn hơn 0. / Lớp <n>: chưa có hóa chất. |
| BR-134 | **Giá Bonding** (thêm 2026-12-03, người dùng chọn 3a): gam keo / m = gam keo / m2 × khổ (inch) × 0,0254 (khổ mặc định 60 inch -> × 1,524, như cột R của file); gam hóa chất i = phần i ÷ Σ phần × gam keo / m × 1,03; giá = Σ gam i × đơn giá i ÷ 1.000 | Gam keo / m2 phải lớn hơn 0. |
| BR-135 | **Giá Santa** (thêm 2026-12-03, người dùng chọn 2a): gam hóa chất i / m = 100 × nồng độ i (g/l) ÷ số yard vải cho 100 lít ÷ 0,9144 × 1,03; giá = Σ gam i × đơn giá i ÷ 1.000. Thiếu số yard vải cho 100 lít -> trạng thái giá **"Chưa đủ toa"** (không phải 0): Sales không chọn được, không gửi duyệt được | Santa <mã>: chưa có số yard vải cho 100 lít. |
| BR-136 | **Tính năng đặc biệt và đổi đơn vị** (thêm 2026-12-03): Tính năng đặc biệt = đơn giá đ/m gõ tay (> 0). Mọi loại: USD/m = đ/m ÷ tỷ giá; đ/yard = đ/m × 0,9144; USD/yard = đ/yard ÷ tỷ giá (như sheet "Báo giá") | Vui lòng nhập đơn giá tính năng đặc biệt. |
| BR-137 | **Mã dòng giá và phiên bản** (thêm 2026-12-03, người dùng chọn 5a): dòng từ file F-17 giữ mã của file (cột Mã SO; trống thì đánh như công thức của file: theo thứ tự các dòng có giá); dòng mới = số lớn nhất của loại + 1 (ít nhất 3 chữ số). Sửa dòng Đã duyệt tạo phiên bản mới cùng mã; Sales dùng phiên bản Đã duyệt mới nhất; mọi phiên bản giữ lại. Cùng loại + tên SY + khách hàng + gia công + quy trình đã có dòng đang dùng -> cảnh báo (vẫn lưu được) | Đã có <mã> cùng tên SY, khách hàng, gia công, quy trình. |
| BR-138 | **Trạng thái báo giá hóa chất** (thêm 2026-12-03, người dùng chọn 7a): Nháp -> Chờ duyệt (người lập / SO) -> Đã duyệt hoặc Trả lại (Trưởng ngành TCDN / SO; trưởng ngành duyệt được cả báo giá mình lập); Trả lại -> sửa -> Chờ duyệt; Đã duyệt -> Ngưng dùng (Trưởng ngành / SO). Chỉ dòng Đã duyệt hiện cho Sales | Chỉ Trưởng ngành TCDN được duyệt báo giá. / Vui lòng nhập lý do trả lại. |
| BR-139 | **Giá hóa chất đổi** (thêm 2026-12-03, người dùng chọn 2a vòng 2): bảng đơn giá mới không đổi báo giá Đã duyệt; "Tính lại theo giá mới" (UC-79) tạo phiên bản mới Chờ duyệt. Phiếu của Sales giữ giá đã chọn (quote_price); khi mã có phiên bản Đã duyệt mới khác giá và phiếu còn sửa được thì hiện nhắc kèm nút "Dùng giá mới" | <mã> có giá mới <x> đ/m (cập nhật <ngày>). Bấm "Dùng giá mới" để cập nhật. |
| BR-140 | **Tính báo giá từng mặt hàng** (thêm 2026-12-03, người dùng chọn 4a: như cách tính costsheet của Sales): co = 1 − mật độ ngang mộc ÷ mật độ ngang TP (< 0 thì 0). Mỗi công đoạn: tiêu hao t mặc định = tiêu hao (%) của dòng "công đoạn costsheet" (4.5.14) trong 4.5.10 của bộ định mức theo ngày tính (không có -> 0); chia co mặc định **Có**, trừ xưởng Phụ trợ (như BR-25 c); người báo giá sửa được cả hai. 6 khoản k (đ/m) = đơn giá phút k × thời gian ÷ sản lượng ÷ (1 − co nếu chia co) ÷ (1 − t). Hóa chất (đ/m): bảng 4.34b = Σ (lượng ÷ sản lượng × đơn giá đ/kg) ÷ (1 − co nếu chia co) ÷ (1 − t); hoặc mã dòng giá = giá đ/m của mã ÷ (1 − t) (như Coating / Bonding / Santa ở BR-25 c). Tổng = Σ công đoạn; USD = ÷ tỷ giá tháng. (Khác file: file gõ tay tiêu hao từng dòng – thường 4% công đoạn nhuộm, 1% còn lại – và chia hóa chất theo tiêu hao chung; tiêu hao nhuộm chung được costsheet tính ở số mét khi dùng báo giá làm chi phí phát sinh) | Mật độ ngang thành phẩm phải lớn hơn 0. / Công đoạn <tên> chưa có đơn giá theo phút trong bộ định mức. / Dòng <n>: thời gian và sản lượng phải lớn hơn 0. |
| BR-141 | **Báo giá từng mặt hàng – số, phiên bản, trạng thái** (thêm 2026-12-03): số `BGMH-YYYY-NNNNN` tăng dần trong năm; trạng thái như BR-138; gửi duyệt cần ≥ 1 công đoạn và không còn hóa chất tính 0 (BR-132) hay mã dòng giá chưa duyệt; sửa bản Đã duyệt tạo phiên bản mới, phiên bản cũ vẫn dùng đến khi bản mới được duyệt; kết quả 4.34c lưu cùng phiên bản (không tự tính lại khi định mức đổi) | Báo giá chưa có công đoạn nào. / Còn hóa chất chưa có đơn giá: <tên>. |
| BR-142 | **Sales chọn giá hóa chất** (thêm 2026-12-03, người dùng chọn 3a vòng 1): chỉ phiếu TCDN; công đoạn Coating -> mã CT, Santa -> SA, Bonding -> BD, dòng tính năng đặc biệt -> DB; chỉ dòng Đã duyệt (Santa "Chưa đủ toa" không hiện). Gợi ý tên SY theo thứ tự: tên SY đã chọn trước đây cho mã vải này (app nhớ cặp mã vải – tên SY mỗi lần chọn), tên hàng SY của mã vải (4.1), mã vải. Khách hàng: dòng của khách hàng trên phiếu và dòng "Tất cả khách hàng". Chọn xong: giá hóa chất = giá đ/m của mã, lưu quote_code / quote_price / quote_date. Sales sửa giá khác quote_price -> bắt buộc lý do; người duyệt phiếu thấy "Sửa giá hóa chất: <mã> <giá cũ> -> <giá mới> (<lý do>)". Dòng gõ tay không có mã vẫn tính như trước (BR-25) | Chưa có giá cho tên hàng <SY>. Bấm "Yêu cầu báo giá" để gửi ngành TCDN. / Vui lòng nhập lý do sửa giá hóa chất. |
| BR-143 | **Sales chọn báo giá từng mặt hàng** (thêm 2026-12-03): costsheet TCDN – phần Chi phí phát sinh: 7 khoản = tổng 7 khoản của báo giá (4.34c) Đã duyệt, tên chi phí = "<số báo giá> <mã hàng>", loại quy trình và tiêu hao vẫn do Sales chọn như trước (BR-25 f); phiếu gia công nhuộm TCDN – "Báo giá riêng từng mặt hàng" của dòng = 7 khoản đó (BR-93). Sửa số khác báo giá -> lý do (extra_cost_reason). Báo giá cùng mã vải / OC hiện trước | Vui lòng nhập lý do sửa chi phí phát sinh. |
| BR-144 | **Yêu cầu báo giá** (thêm 2026-12-03, người dùng chọn 4a vòng 1, 7a vòng 2): loại Hóa chất (từ dòng công đoạn / tính năng) -> người báo giá hóa chất; loại Quy trình (từ Chi phí phát sinh / báo giá riêng) -> người báo giá quy trình. Trạng thái: Mới -> Đang báo giá (người nhận) -> Chờ duyệt (khi báo giá trả lời được gửi duyệt) -> Đã có giá (trưởng ngành duyệt, hoặc ngành chọn giá Đã duyệt có sẵn) / Từ chối (lý do); Sales hủy được khi chưa Đã có giá. Đã có giá: nếu phiếu ở Nháp / Trả lại và dòng còn đó, app tự điền giá (BR-142 / BR-143), tính lại, lưu, ghi lịch sử "Ngành TCDN báo giá <mã>"; ngược lại Sales thấy ở Việc chờ tôi. Phiếu còn yêu cầu Mới / Đang báo giá / Chờ duyệt thì **lưu nháp được, không gửi duyệt được** | Phiếu còn yêu cầu báo giá <số> chưa có giá. Chờ ngành TCDN báo giá hoặc hủy yêu cầu. / Vui lòng nhập lý do từ chối. |
| BR-145 | **Quyền đợt 2** (thêm 2026-12-03): SO: mọi việc. `TCDN_BAO_GIA_HC`: UC-75, UC-76, UC-77, UC-79, UC-81, UC-88 (loại Hóa chất). `TCDN_BAO_GIA_QT`: UC-77, UC-79, UC-82, UC-83, UC-88 (loại Quy trình). `TRUONG_NGANH_TCDN`: UC-78 và xem mọi báo giá, yêu cầu. 3 vai trò TCDN xem bảng đơn giá hóa chất. Sales, Trưởng team, Trưởng đơn vị: xem báo giá Đã duyệt, UC-85..UC-87, UC-89 | Bạn không có quyền <việc>. |
| BR-146 | **Khách hàng trong báo giá** (thêm 2026-12-03, người dùng chọn 7a vòng 1): khi tải F-17 tên khách hàng ghép với danh mục 4.9: trùng (không phân biệt hoa thường, dấu cách, dấu gạch) -> lấy; đúng 1 tên trong danh mục chứa tên trong file (hoặc ngược lại) -> lấy; còn lại hiện bảng "Khách hàng chưa ghép được" để người tải chọn khách hàng hoặc "Tất cả khách hàng" trước khi lưu. Ô trống = Tất cả khách hàng. (sửa 2026-12-03 khi thử file thật có 107 tên không có trong danh mục: chữ "TẤT CẢ KHÁCH HÀNG" / "TAT CA K.HANG"… = Tất cả khách hàng; có ô "Giữ nguyên tên như trong file cho các tên không chọn" – dòng giá giữ tên khách hàng như file, Sales chỉ thấy khi khách hàng của phiếu trùng tên) | Còn <n> tên khách hàng chưa ghép được. Chọn khách hàng cho từng tên rồi lưu lại. |
| BR-147 | **Thuốc nhuộm đặc biệt (Cation / AK)** (thêm 2026-12-03, người dùng chọn 8a vòng giao diện; theo trang `Cation&AK`): loại báo giá hóa chất thứ 5, mã `TN-001…`, gồm mã hàng, màu, số bài thuốc (BT no.), quy trình chuẩn "Nhuộm tiêu chuẩn-<NL>-<cấp màu>" (4.5.10), g/m tính (mặc định 250) và các dòng (công đoạn Nhuộm cao áp / Nhuộm Kuster, hóa chất, nồng độ, đơn vị % hoặc g/l). Mỗi dòng: nước (lít / m) = g/m × tỷ lệ nước ÷ 1.000 × độ ép (cao áp: 10 và 100%; Kuster: 1 và 60%); lượng (kg / m) = (cao áp và đơn vị % : nồng độ ÷ 100 × g/m; còn lại: nồng độ × nước) ÷ 1.000 × 1,1; tiền = lượng × đơn giá đ/kg. Cộng 1 lần cho bài thuốc: hóa chất CPB theo nguyên liệu (4.5.11) × số lần "CPB" trong quy trình chuẩn, hóa chất Mercerzing (4.5.11) × số lần "Mercerzing", Suse = g/m × 10 ÷ 1.000 × 0,15 ÷ 1.000 × đơn giá ACETIC ACID (CH3COOH) 98% × số lần "Suse". Giá = Σ (đ/m cho vải g/m tính). Trạng thái, phiên bản, duyệt như BR-137, BR-138. Tải sẵn 2 bài thuốc đủ của file (EF23700219 Navy/White 2409052-00-0-A-00; EM25640020); dòng thiếu mã hàng bỏ qua kèm cảnh báo. Sales (phiếu TCDN chọn Phẩm nhuộm đặc biệt) bấm "Chọn giá" ở ô Giá hóa chất thuốc nhuộm: lọc theo mã vải và màu, chỉ dòng Đã duyệt; điền giá như BR-142 (giá này là đ/m cho vải 250 g/m như ô hiện có, BR-25 a) | Chưa có giá thuốc nhuộm đặc biệt cho mã <mã vải>. Bấm "Yêu cầu báo giá" để gửi ngành TCDN. |
| BR-148 | **Các loại email và người nhận** (thêm 2026-12-03, người dùng chọn 1a..e vòng 1): E-01 costsheet chờ duyệt (UC-20, không gửi khi Duyệt tự động BR-35) -> người duyệt theo BR-53 trừ SO: trưởng team của team phiếu + trưởng đơn vị (phiếu team "SO": trưởng đơn vị); thêm 2026-12-14: người bấm gửi duyệt nhận một bản nếu đã tick "Nhận bản sao khi tôi gửi duyệt" (BR-191); team Dệt: trưởng team Dệt. E-02 costsheet đã duyệt / bị trả lại (UC-21, UC-22, UC-47) -> người lập; trả lại kèm lý do. E-03 phiếu gia công chờ duyệt (UC-43) -> như E-01 (kể cả bản cho người gửi duyệt, BR-191). E-04 phiếu gia công đã duyệt / bị trả lại (UC-43, UC-48) -> người lập. E-05 ngành từ chối (UC-58, UC-63) -> người lập phiếu, kèm ngành và lý do (phiếu Chờ duyệt chuyển Trả lại thì chỉ gửi E-05, không gửi thêm E-02). E-06 ngành gửi yêu cầu Sales (UC-60) -> Sales nhận. E-07 yêu cầu báo giá mới (UC-87) -> mọi người có vai trò báo giá đúng loại (BR-144). E-08 yêu cầu báo giá có kết quả "Đã có giá" / "Từ chối" (UC-88, BR-144) -> Sales gửi yêu cầu. E-09 báo giá hóa chất / báo giá từng mặt hàng chờ duyệt (UC-77, UC-79) -> mọi Trưởng ngành TCDN; 1 lần gửi duyệt nhiều dòng = 1 email. E-10 báo giá đã duyệt / trả lại (UC-78) -> người lập; 1 lần duyệt nhiều dòng = 1 email cho mỗi người lập. E-11 bảng đơn giá hóa chất mới (UC-73) -> người báo giá hóa chất + Trưởng ngành TCDN, kèm số báo giá Đã duyệt sẽ đổi giá nếu tính lại (như UC-79 xem trước). E-12 báo cáo doanh thu ngành (BR-155). E-13 Việc chờ tôi buổi sáng (BR-154). E-14 gửi bằng tay (BR-156). Người nhận trùng nhau chỉ nhận 1 email | - |
| BR-149 | **Bỏ qua người nhận** (thêm 2026-12-03, người dùng chọn 7a vòng 1 và vòng 2): không gửi cho chính người làm việc dẫn tới email; người chưa có email (4.36) và người đã tắt loại email đó (4.37) bị bỏ qua, ghi vào 4.38 skipped. Sau khi bỏ không còn ai -> không gửi, 4.38 trạng thái "Không có người nhận". E-14 không áp dụng công tắc 4.37 (người gửi tự chọn) (sửa 2026-12-14: trừ BR-191 – E-01 / E-03 gửi cả người bấm gửi duyệt khi người đó đã tick nhận bản sao) (sửa 2026-12-28, BR-227: email báo cáo doanh thu gửi cả người bấm khi người đó để tick dòng của mình) | - |
| BR-150 | **Hộp thư gửi** (thêm 2026-12-03, người dùng chọn 4a vòng 1): mọi email gửi từ **hộp thư chung của ứng dụng** (quản trị viên điền trên trang quản trị, thẻ "Email ứng dụng"). Chưa có hộp thư chung: email gửi khi có việc và email gửi bằng tay đi bằng email riêng của người đang bấm (người đó tự điền ở "Email của tôi", menu trái dưới tên mình); email theo lịch (E-13) không có người bấm nên không gửi được (BR-152). Mọi email tự có dòng cuối "Email tự động từ app <đường dẫn ứng dụng>" | Chưa có hộp thư để gửi email: nhờ quản trị viên điền hộp thư chung của ứng dụng, hoặc tự điền email của bạn ở "Email của tôi". |
| BR-151 | **Nội dung email** (thêm 2026-12-03, người dùng chọn 5a vòng 1): tiêu đề `[Tính giá vải dệt] <việc> <số phiếu / số báo giá / ngành tháng>` (ví dụ "[Tính giá vải dệt] Costsheet CS-ICHI-2026-00130 v1 chờ duyệt"). Nội dung ngắn: lời chào "Kính gửi anh/chị <họ tên>," (nhiều người nhận: "Kính gửi anh/chị,"), 1 câu nói việc gì, bảng thông tin chính (phiếu: số phiếu, phiên bản, mã vải, khách hàng, người lập, đơn giá đ/m, GP%; phiếu gia công: số phiếu, khách hàng, số dòng, tổng giá GC, %GP; yêu cầu: số yêu cầu, loại, mã vải, tên SY, khách hàng, lời nhắn; báo giá: mã, tên SY, khách hàng, giá đ/m), lý do (trả lại / từ chối), đường dẫn mở đúng trang và phiếu đó (người không có quyền xem phiếu thấy thông báo không có quyền như hiện nay). Bảng nhiều dòng tối đa 200 dòng, nhiều hơn thì ghi "còn <n> dòng, xem trong app" (sửa 2026-12-14: E-03 phiếu gia công chờ duyệt có thêm bảng giá chi tiết từng mã hàng BR-192 và phần ký tên BR-193; trước đây chỉ có bảng thông tin chính; sửa 2026-12-22: E-01 costsheet chờ duyệt có thêm Số lượng, Doanh thu cả đơn, GP cả đơn, bảng Chi phí từng ngành, Chi tiết sợi, Giá bán và lợi nhuận BR-205 và ký tên BR-206; sửa 2026-12-22 (b): đơn giá bán Sales nhập bằng USD ghi 2 số lẻ, ví dụ "2,26 USD", ở mọi email có dòng đơn giá, kể cả E-02 đã duyệt / bị trả lại) | - |
| BR-152 | **Email không gửi được** (thêm 2026-12-03, người dùng chọn 5a vòng 2): email gửi khi có việc không làm hỏng việc chính: việc chính vẫn lưu xong, thông báo vàng "Đã lưu, nhưng chưa gửi được email: <lý do>. Xem ở Lịch sử email." 4.38 trạng thái "Không gửi được" kèm lý do bằng lời; không tự gửi lại (UC-96 gửi lại bằng tay) | Đã lưu, nhưng chưa gửi được email: <lý do>. Xem ở Lịch sử email. |
| BR-153 | **Email người nhận hợp lệ** (thêm 2026-12-03): đúng dạng `ten@ten-mien.xx`, không dấu cách, ≤ 254 ký tự; mỗi người 1 địa chỉ; người dùng chỉ sửa email của mình, SO sửa của mọi người | Email "<giá trị>" không đúng dạng. Ví dụ đúng: ten@thanhcong.com.vn |
| BR-154 | **Email "Việc chờ tôi" buổi sáng** (thêm 2026-12-03, người dùng chọn 2a vòng 1, sửa vòng 2: thứ Hai..thứ Sáu): 7:30 giờ Việt Nam, thứ Hai đến thứ Sáu, không gửi ngày lễ (4.8); chỉ chạy khi ứng dụng đặt trên máy chủ công ty và quản trị viên đã bật (thẻ "Tác vụ tự động"); mỗi ngày 1 lần; máy chủ tắt đúng giờ thì gửi bù trong ngày, không bù ngày cũ. Mỗi người có ≥ 1 việc trong các nhóm của Màn hình 3 nhận 1 email: tiêu đề "[Tính giá vải dệt] Việc chờ bạn ngày <dd/mm/yyyy>: <n> việc", bảng số việc theo nhóm, bảng các việc (tối đa 200 dòng), đường dẫn mở Việc chờ tôi. Chỉ gửi bằng hộp thư chung (BR-150) | - |
| BR-155 | **Email báo cáo doanh thu ngành** (thêm 2026-12-03, người dùng sửa vòng 2: không gửi theo lịch): gửi khi ngành (hoặc SO) bấm **"Lưu báo cáo"** (UC-65) – không gửi ở bước "Kiểm tra", không gửi khi "Chốt tháng". Người nhận: người có vai trò của ngành đó (`NGANH_NHUOM_HCM` / `NGANH_NHUOM_TCDN` / `NGANH_DET_HCM`), Trưởng đơn vị, SO. Nội dung: ngành, tháng; 5 ô tổng (Sản lượng, DT hàng công ty, DT nhận gia công, Chênh lệch GC, Tổng doanh thu, VND và USD); bảng tổng 8 khoản; bảng "OC chưa có đơn giá" (tối đa 200 dòng); đính kèm F-14. Lưu lại báo cáo cùng tháng (khi chưa chốt) -> gửi email mới, tiêu đề thêm "– cập nhật lần <n>" (n = số email E-12 đã gửi cho ngành, tháng đó + 1) (sửa 2026-12-28, BR-226, BR-227, BR-229: người nhận theo danh sách cài cho từng ngành, chưa cài thì theo vai trò như trên; người bấm kiểm tra và bớt người nhận trước khi gửi; "Chốt tháng" nay cũng gửi email bản chính thức; trước đây gửi ngay cho tất cả và chốt tháng không gửi) | - |
| BR-156 | **Gửi email bằng tay** (thêm 2026-12-03, người dùng chọn 6a vòng 1, 4a vòng 2): ≥ 1 người nhận; tổng người nhận (To + CC) ≤ 100; mỗi địa chỉ gõ thêm đúng dạng BR-153; file đính kèm ≤ 20 MB; lời nhắn ≤ 1.000 ký tự | Vui lòng chọn ít nhất 1 người nhận. / Email "<giá trị>" không đúng dạng. Ví dụ đúng: ten@thanhcong.com.vn / Tối đa 100 người nhận mỗi email. / Lời nhắn tối đa 1.000 ký tự. |
| BR-157 | **Lịch sử email và gửi lại** (thêm 2026-12-03, người dùng chọn 6a vòng 2): mọi email (kể cả không gửi được, không có người nhận) có 1 dòng 4.38, lưu mãi; "Gửi lại" soạn lại theo số liệu hiện tại, cùng loại và người nhận tính lại theo BR-149, tiêu đề thêm "(gửi lại)"; E-14 gửi lại đúng người nhận, tiêu đề, lời nhắn cũ với file tạo lại (sửa 2026-12-28: "Gửi lại" email báo cáo doanh thu gửi lại đúng Người nhận và CC của lần đó, không lấy danh sách mặc định hiện tại) | - |
| BR-158 | **Quyền phần email** (thêm 2026-12-03): UC-90: SO. UC-91: mọi người có vai trò của app (chỉ của mình). UC-94: người tải được file đó. UC-95: SO xem tất cả; người khác xem dòng có mình là người nhận hoặc người gửi. UC-96: SO; người gửi của dòng E-14 | Bạn không có quyền xem / sửa email của người khác. |
| BR-159 | **Sợi Ngang se chung nhiều sợi** (thêm 2026-12-04, người dùng chọn 1a 2a 3a 4a). Chỉ xét **sợi Ngang** tick Se (sợi Dọc giữ như BR-86). (a) Một nhóm se chung = từ 2 dòng sợi Ngang tick Se trở lên mà: mỗi dòng dùng trọn 1 sợi (tỷ lệ trong dòng 100%, không phải 1 sợi chia làm 2 dòng 50% như TC 45/2 hay AC 24/2); cùng chi số đọc từ tên sợi (theo BR-86) và chi số đó chỉ có 1 phần, chưa có "/k", không phải sợi carbon / spandex (BR-100 a), tên sợi không có dấu "+" (sợi ghép như "TENCEL 45 + P75" không tính); cùng độ săn; tỷ lệ gần bằng nhau = tỷ lệ lớn nhất không quá 1,1 lần tỷ lệ nhỏ nhất (chênh dưới 10%). Tên sợi khác nhau (EC 75D + EY 75D) hay giống nhau (EY 150D hai dòng) đều tính. (b) Nhóm se chung thành **1 dòng Se Ngang**, chi số = chi số 1 sợi + "/n" với n = số dòng (2 dòng -> "75D/2", "150D/2"; 3 dòng -> "75D/3"), SL = tổng SL Se ước tính các dòng; sợi carbon se chung với dòng này theo BR-86 -> "75D/2 + CB". (c) Cone theo BR-100 b. (d) Các dòng không đủ điều kiện (a) giữ như BR-86 (tỷ lệ chênh từ 10% trở lên; sợi chia 2 dòng 50%). (e) 2 dòng trở lên có tên sợi (sợi mua hoặc tên sợi trong dữ liệu mã vải) đã chứa "/k" (ví dụ DTY 75D/36F/2 + HICOOL 75D/48F/2), cùng độ săn, tỷ lệ gần bằng nhau: dòng Se giữ như BR-86 và hiện nhắc không chặn "Kiểm tra se chung: sợi ngang <tên 1>, <tên 2> cùng chi số, cùng độ săn, tỷ lệ gần bằng nhau. Sửa dòng Se nếu các sợi này se chung." (f) Khi app gộp theo (b), hiện nhắc không chặn ở đầu thẻ Ngành Dệt "Sợi ngang <tên 1>, <tên 2> được coi là se chung thành 1 sợi <chi số>. Sửa dòng Se / cone nếu không đúng." (g) Chỉ áp dụng cho dòng Se / cone còn là gợi ý của app (BR-86, BR-100 g): phiếu Chờ duyệt / Đã duyệt / Hủy giữ số đã lưu; dòng sales đã sửa hoặc tự thêm giữ nguyên; phiếu Nháp / Trả lại cập nhật ở lần tính tiếp theo; dòng Se gợi ý trùng hướng, chi số, độ săn với dòng sales đã gõ (ví dụ sales đã tự sửa thành "75D/2") thì không tạo thêm, để không tính trùng kg (thêm khi triển khai 2026-12-04, thử phiên bản 2 của CS-TOYO-2026-00013) | - |
| BR-160 | **Thuế (%) từng dòng sợi** (thêm 2026-12-08, email sales + file Excel 2026 12 08 cột N; người dùng "ok" câu 4-6). Mỗi dòng sợi có tax_rate do Sales nhập (thuế nhập khẩu sợi cho đơn KDND, thuế chống bán phá giá…; app không tự tra mức thuế, không có ô xuất xứ): 0 ≤ tax_rate < 1, ô trống = 0. Tiền thuế dòng = Lượng sợi (BR-19, toàn bộ kg phải mua gồm tiêu hao và sợi cặn) × price_vnd × tax_rate; Thành tiền dòng (BR-19) cộng tiền thuế; tiền bán sợi cặn không nhân thuế. Tổng tiền thuế sợi = Σ tiền thuế dòng (đã nằm trong Tổng chi phí sợi). Gia công dệt: thành tiền sợi = 0 nên thuế = 0 (BR-89). Sao chép (UC-19) và phiên bản mới (UC-23) giữ thuế; dòng sợi lưu trước 2026-12-08 có thuế = 0 | Thuế (%) của sợi <tên sợi> phải từ 0 đến dưới 100. |
| BR-161 | **Khách hàng khi tải file Excel** (thêm 2026-12-08, người dùng "ok" 1a 2a). Áp dụng cho F-15 (UC-69, UC-70) và F-20 (UC-97, UC-98). Ô khách hàng của file (F-15: E4, F-20: C4) trùng tên danh mục 4.9, hoặc nằm trong đúng 1 tên của danh mục (như BR-129) -> dùng tên đó, không hỏi. Ô trống, tên không có trong danh mục hoặc khớp nhiều tên -> không phải lỗi: khung tải hiện ô "Khách hàng" chọn từ danh mục (có nút "Thêm khách hàng" như khi tạo tay); nút tạo phiếu chỉ bấm được khi đã chọn. Khách hàng Sales chọn luôn được ưu tiên hơn tên trong file. Tên trong file không dùng được -> điểm bất thường nhóm "Khách hàng", nội dung "Tên khách hàng trong file chưa có trong danh mục" (hoặc "Tên khách hàng trong file khớp nhiều tên trong danh mục"), Trong file = tên, App dùng = khách Sales chọn | Vui lòng chọn khách hàng trước khi tạo phiếu. |
| BR-162 | **Mở phiếu từ bảng duyệt giá ngành** (thêm 2026-12-08, người dùng "ok" 3a + A a). Bảng "Chờ kiểm" / "Đã kiểm" / bảng ghép được của "Từ file OC" (Màn hình 9) có cột "Mở" đầu mỗi dòng; tick -> mở ngay trong trang: dòng costsheet -> Màn hình 2 của phiếu đó; dòng gia công -> Màn hình 8 của phiếu đó, chọn sẵn dòng mã hàng đã bấm. Các ô tick Duyệt / Từ chối chưa "Lưu kết quả kiểm" không được giữ. Ô "Phiếu" chỉ còn dùng cho nút "Yêu cầu Sales nhập OC" (bỏ nút "Mở phiếu") | - |
| BR-163 | **Khung duyệt ngành trên phiếu** (thêm 2026-12-08, người dùng "ok" A a, B a). Khung "Duyệt giá ngành <ngành>" hiện ở đầu Màn hình 2 / Màn hình 8 khi người đang xem có vai trò ngành (hoặc SO, chọn ngành như Màn hình 9) và phiếu có phần đang chờ ngành đó kiểm (như dòng "Chờ kiểm" của Màn hình 9), dù mở từ đâu. Costsheet: 1 khung cho mỗi ngành đang chờ. Phiếu gia công: mỗi dòng mã hàng kiểm riêng; khung có ô chọn dòng (chỉ các dòng đang chờ), mặc định dòng đã bấm "Mở" (hoặc dòng chờ đầu tiên). Khung có: chỗ lệch (BR-112) của phiếu / dòng, ô "Lý do", nút "Duyệt", "Từ chối", và "Quay lại danh sách duyệt" khi mở từ Màn hình 9. Không có phần chờ kiểm (Sales, ngành khác, đã kiểm xong) -> không hiện khung | Vui lòng nhập lý do từ chối (ít nhất 5 ký tự). |
| BR-164 | **"Không duyệt" phiếu gia công** (thêm 2026-12-08, người dùng "ok" 4a). Phiếu gia công Chờ duyệt: người duyệt (BR-53) thấy nút "Không duyệt" ngay cạnh "Duyệt"; bấm -> hộp hỏi "Không duyệt phiếu gia công <số>?" với ô "Lý do không duyệt" (bắt buộc, ít nhất 5 ký tự), nút "Không duyệt" / "Đóng". Xác nhận = trả lại phiếu như UC-43 (trạng thái Trả lại, lưu lý do, Sales thấy lý do, email như cũ). Khung gập "Trả lại / Hủy phiếu" đổi thành "Hủy phiếu" và chỉ còn ô lý do + nút "Hủy phiếu". Costsheet thường giữ nút "Trả lại" như cũ | Vui lòng nhập lý do không duyệt (ít nhất 5 ký tự). |
| BR-165 | **Nhận mẫu file phiếu gia công nhuộm F-20** (thêm 2026-12-08, người dùng "ok" 5a). File phải có sheet `Input` với ô B1 có chữ "GIA CÔNG NHUỘM" (mẫu "BẢNG NHẬP THÔNG TIN ĐƠN HÀNG GIA CÔNG NHUỘM - HOÀN TẤT"). Ô C5 "Đơn vị Gia công" phải là TCDN (trống = TCDN); HCM -> chưa nhận. Phải có ít nhất 1 dòng 11–25 có Mã vải (cột C). Mỗi lần 1 file | File không đúng mẫu phiếu gia công nhuộm (không có sheet Input với tiêu đề "BẢNG NHẬP THÔNG TIN ĐƠN HÀNG GIA CÔNG NHUỘM"). / File là phiếu gia công đơn vị HCM, app chưa nhận mẫu này: hãy nhập tay ở trang Gia công nhuộm. / File chưa có dòng mã hàng nào (dòng 11–25, cột Mã vải). |
| BR-166 | **Các ô đọc từ file F-20** (thêm 2026-12-08, người dùng "ok" 6a). Đầu phiếu: C3 Số hợp đồng, C4 Khách hàng (BR-161), C5 Đơn vị gia công (= TCDN), C6 tỷ giá (chỉ để so, app dùng tỷ giá BR-61 của ngày tính giá; khác quá 0,5 đ -> điểm bất thường nhóm "Tỷ giá"), C7 Hình thức gia công (chỉ lưu ở 4.39). Ngày tính giá = hôm nay. Mỗi dòng 11–25 có Mã vải -> 1 dòng 4.22 theo thứ tự: B % TP B/C, C Mã hàng, D Style, E Số PO -> Số OC, F ODNO, G g/m, H g/m2, I Độ co, J Nguyên liệu nhuộm, K Cấp màu, L Phẩm nhuộm đặc biệt, M Giá hóa chất thuốc nhuộm, O loại WR, P Số lượng (m), Q Đơn giá nhận GC (đ/m); R..AR tick công đoạn (đúng tên dòng 10; ô TRUE hoặc có số > 0 = có công đoạn; với Santa, Bonding, Coating, Soaping số trong ô = giá hóa chất đ/m); AS..BS số lần xử lý thêm của công đoạn cùng tên (trống = 0); BT/BU, BV/BW tính năng đặc biệt 1, 2 (tên, đơn giá); CA..CG báo giá riêng 7 khoản (Hóa chất, Nhân công, Khấu hao, Điện, Nhiên liệu, Vật tư, CPQL). Cột N (quy trình chuẩn) không đọc: app tự xác định như phiếu tạo tay (BR-105). Ô % trong Excel là số lẻ (5% = 0,05). Tỷ trọng màu (Blended) không có trong file: để trống, Sales nhập trên app (sửa 2026-12-25, đúng như file NGC: ở Santa, Bonding, Coating, Soaping ô nhập **0** = có làm công đoạn, hóa chất 0 đ; chỉ ô trống mới là không làm; trước đây ô 0 bị bỏ công đoạn) | - |
| BR-167 | **Lỗi không tạo phiếu gia công từ file** (thêm 2026-12-08). Có bất kỳ lỗi nào thì không tạo phiếu, hiện hết lỗi, mỗi lỗi ghi ô. Lỗi: giá trị không có trong danh sách của app (nguyên liệu, cấp màu, phẩm nhuộm đặc biệt, WR, tính năng đặc biệt, tên công đoạn); ô số không phải số; % B/C hoặc độ co ngoài 0 ≤ x < 100%; số lần xử lý thêm ngoài 0..9; dòng thiếu dữ liệu BR-97 (g/m, g/m2, số lượng, đơn giá > 0); chưa có tỷ giá / bộ định mức (BR-61, BR-62) | Ô <ô>: "<giá trị>" không có trong danh sách <tên danh sách>. / Ô <ô>: "<giá trị>" không phải số. / Ô <ô> (dòng <n>): vui lòng nhập <tên>. / Ô <ô>: <tên> phải từ 0 đến dưới 100%. / Ô <ô>: số lần xử lý thêm phải từ 0 đến 9. |
| BR-168 | **So sánh phiếu gia công với file** (thêm 2026-12-08, người dùng "ok" 7a). Mỗi dòng: Tổng định mức (đ/m) = sheet `Output` cột K, Định mức TP = cột L, %GP = cột Q (dòng Output = dòng Input − 1); App = kết quả 4.23 của dòng. Chênh lệch = App − Excel; Chênh lệch % = chênh lệch ÷ Excel; tổng định mức lệch quá 1% -> tô màu. Không chặn tạo phiếu; lưu cùng phiếu (4.39) | - |
| BR-169 | **Mỗi OC chỉ ở 1 costsheet** (thêm 2026-12-09, người dùng chọn 2a): khi lưu OC (UC-24, UC-15, Lưu nháp / Gửi duyệt có ô OC), OC (so như BR-114) không được có ở phiên bản mới nhất của **costsheet khác số** đang ở Nháp / Trả lại / Chờ duyệt / Đã duyệt / Đã chốt đơn. Các phiên bản của cùng một costsheet dùng chung OC được; costsheet Hủy (và phiên bản Đã thay thế) không tính. Sao chép (UC-19) để trống OC như cũ. Dòng phiếu gia công nhuộm không thuộc quy tắc này. Phiếu đang trùng từ trước giữ nguyên tới khi có người lưu lại OC (BR-176) | OC <OC> đang thuộc costsheet <số> (<trạng thái>, Sales <tên>). Mỗi OC chỉ được ở 1 costsheet. |
| BR-170 | **Lưu OC = chốt đơn** (thêm 2026-12-09, người dùng chọn 1a, 3a): bỏ nút "Chốt đơn". (a) Phiếu Đã duyệt bấm "Lưu OC" (OC hợp lệ) -> hỏi lại -> Đã chốt đơn, lịch sử ghi "Chốt đơn". (b) Phiếu có OC được duyệt (UC-21) hoặc duyệt tự động (BR-35) -> tự Đã chốt đơn, lịch sử ghi "Duyệt" rồi "Chốt đơn". (c) Nếu OC đó đã chốt ở costsheet khác (dữ liệu trước 2026-12-09) -> phiếu dừng ở Đã duyệt, đầu phiếu hiện dòng nhắc cho Sales. (d) Đã chốt đơn: sửa OC được, không để trống, không hủy được (BR-36). Phiếu Đã duyệt có OC lưu trước 2026-12-09 giữ nguyên tới lần "Lưu OC" kế tiếp | Lưu OC và chốt đơn costsheet <số> v<n> với OC <OC>? Sau khi chốt, phiếu không hủy được. / OC <OC> đã được chốt ở costsheet <số>, hãy sửa OC. / Cần nhập OC trước khi chốt đơn. |
| BR-171 | **Báo cáo doanh thu chọn costsheet** (thêm 2026-12-09, người dùng chọn 4a; sửa BR-120): trong các costsheet đúng ngành mang OC: (1) Đã chốt đơn; (2) Đã duyệt, phiếu duyệt gần nhất; (3) Chờ duyệt, phiên bản lớn nhất. Khi OC có từ 2 costsheet khác số (phiên bản mới nhất, trừ Hủy) thì cột Ghi chú của dòng thêm "OC có <n> phiếu: <các số costsheet>". Phiếu gia công nhuộm và đơn giá file ngành giữ như BR-120 | - |
| BR-172 | **Gửi yêu cầu Sales từ báo cáo** (thêm 2026-12-09, người dùng chọn 6a): bảng "OC chưa có đơn giá" có cột "Sales nhận" (ô chọn trong danh sách người có vai trò Sales / Trưởng team / SO, hiện họ tên) điền sẵn: người lập costsheet Nháp / Trả lại mang OC đó; không có thì Sales gợi ý theo khách hàng (BR-118, cột Khách hàng của file F-13); không có thì để trống. Tick nhiều dòng + "Gửi yêu cầu Sales" -> mỗi dòng 1 yêu cầu "Tính giá cho OC" (4.28) cho Sales của dòng, lời nhắn "Báo cáo doanh thu tháng <MM>/<YYYY>: OC chưa có đơn giá". Dòng tick mà chưa chọn Sales -> không gửi dòng đó. Cả 3 ngành gửi được (Dệt HCM: 4.28 ngành "Dệt HCM", số YC-DET-…); OC đã có yêu cầu "Chờ Sales" cùng ngành thì cột Trạng thái ghi "Đã gửi <số yêu cầu>" và không gửi trùng | Dòng <OC>: vui lòng chọn Sales nhận yêu cầu. / OC <OC> đã có yêu cầu <số yêu cầu> đang chờ Sales. |
| BR-173 | **Nhắc tính lại báo cáo** (thêm 2026-12-09, người dùng chọn 7a): mở báo cáo Nháp, nếu trong các dòng "Chưa có đơn giá" có OC nay ghép được phiếu (BR-120, BR-171) -> dòng nhắc vàng phía trên ô tổng. Báo cáo Đã chốt không nhắc, không tính lại (BR-124). 8 cột đ/m của file ngành giữ như BR-120 (người dùng chọn 5a) | Đã có giá cho <n> OC trước đây chưa có đơn giá. Bấm "Tính lại báo cáo" để cập nhật. |
| BR-174 | **Đánh dấu ô bắt buộc** (thêm 2026-12-09, người dùng chọn 9a): trên mọi trang có ô nhập của Sales và ngành (Màn hình 2 Costsheet, 8 Gia công nhuộm, 10 Yêu cầu Sales, 11 Báo cáo doanh thu, Yêu cầu báo giá, các trang báo giá TCDN, khung tạo costsheet / tải file ở Màn hình 1): (a) ô bắt buộc có dấu * đỏ sau tên ô; (b) bảng nhập nhiều dòng: dấu * ở tiêu đề cột bắt buộc (tiêu đề cột không tô màu được); (c) ô chỉ bắt buộc trong một số trường hợp thì dấu * chỉ hiện khi trường hợp đó đúng (ví dụ Giá mộc mua ngoài khi Vải Nhuộm, Lý do độ co thấp khi độ co thấp, Lý do khi Từ chối); (d) đầu trang có dòng nhỏ "Ô có dấu * là bắt buộc."; (e) bấm Lưu / Tạo / Gửi duyệt / Gửi mà còn thiếu -> 1 thông báo liệt kê mọi ô còn thiếu, và chữ đỏ "Chưa nhập" ngay dưới từng ô lẻ còn thiếu. Ô nào bắt buộc lấy đúng theo tài liệu này (cột Required của mục 4, BR-42, BR-43, BR-99 và lỗi "Vui lòng nhập…" của từng UC), không thêm quy tắc mới | Ô có dấu * là bắt buộc. / Chưa nhập đủ: <danh sách ô>. |
| BR-175 | **Giá mộc mua ngoài** (thêm 2026-12-09, người dùng chọn 10a, 11a): (a) khối Thông tin đơn luôn hiện ô "Giá mộc mua ngoài" ở hàng ô chính cạnh Hình thức bán, Loại giá, kể cả khi phiếu chỉ xem; hình thức bán khác Vải Nhuộm thì ô mờ, không nhập được, ghi chú "Chỉ dùng khi Vải Nhuộm"; (b) nút chọn VND / USD cạnh ô (cả ở khung tạo costsheet); USD -> greige_buy_price = greige_buy_input × exchange_rate của phiếu, dưới ô hiện "≈ <số> VND/m"; (c) phiếu đã lưu trước 2026-12-09 hiện VND với số cũ; (d) Màn hình 1 và F-08 thêm cột "Giá mộc mua ngoài (VND/m)"; (e) file F-15 (BR-128) đọc giá mộc là VND như cũ. Chỉ ô này có VND / USD (các ô giá khác giữ nguyên) | Chỉ dùng khi Vải Nhuộm. |
| BR-176 | **Lọc OC trùng** (thêm 2026-12-09, người dùng chọn 8a): Màn hình 1 có ô "OC trùng" (tắt); bật -> chỉ hiện costsheet (phiên bản mới nhất, trừ Hủy) có OC cũng đang ở costsheet khác số, sắp theo OC. App không tự sửa OC của phiếu nào | - |
| BR-177 | **Ngôn ngữ hiển thị** (thêm 2026-12-09, người dùng chọn 1a, 2a, 3a, 5a): ngôn ngữ theo 4.40 của người đang xem (chưa chọn = Tiếng Việt). English đổi trên **cả 17 màn hình** của app vải: tiêu đề, tên khối / thẻ / ô / cột / nút, dòng hướng dẫn, giá trị danh sách hiện trên màn hình (trạng thái, hình thức bán, thị trường, loại đơn, ngành, vai trò…) và mọi câu báo (thành công, cảnh báo, lỗi, câu hỏi lại, thông báo của các BR, kể cả câu báo lỗi khi tải file lên). **Không đổi:** dữ liệu người dùng nhập hoặc lưu (tên khách hàng, ghi chú, lý do, tên sợi, tên công đoạn, tên hóa chất, tên trong danh mục / bộ định mức…), số phiếu, mã, OC; giá trị lưu trong cơ sở dữ liệu (chỉ chữ hiện ra đổi); màn hình đăng nhập, khung chung bên trái và trang quản trị (phần chung của hệ thống); nhãn F-07; file tải lên và file mẫu (5. Ngôn ngữ của file). Ngôn ngữ chỉ đổi cách hiện, không đổi quy tắc, công thức, quyền hay trạng thái nào | - |
| BR-178 | **Số và ngày khi English** (thêm 2026-12-09, người dùng chọn 1b, 2a): English hiện số theo kiểu tiếng Anh — dấu phẩy ngăn hàng nghìn, dấu chấm thập phân (25,860.50; 18.46%); Tiếng Việt giữ như cũ (25.860,50; 18,46%). Ô gõ số (ô có nút − +) giữ cách gõ như hiện nay ở cả hai ngôn ngữ (dấu chấm thập phân, không dấu ngăn nghìn). Ngày giữ dạng 09/12/2026 ở cả hai ngôn ngữ. Đơn vị tiền "đ" hiện là "VND" khi English | - |
| BR-179 | **File Excel xuất theo người bấm** (thêm 2026-12-09, người dùng chọn 3a): xem mục 5 "Ngôn ngữ của file". Hai người xuất cùng một danh sách có thể được 2 file khác ngôn ngữ, cùng số liệu. File gửi kèm email tự động (ví dụ báo cáo doanh thu E-12) dùng Tiếng Việt như hiện nay | - |
| BR-180 | **Email duyệt hai thứ tiếng** (thêm 2026-12-09, người dùng chọn 4 = gửi 2 thứ tiếng, 4b-a): email E-01, E-02, E-03, E-04, E-05 (gửi duyệt, đã duyệt, trả lại / không duyệt, ngành từ chối — costsheet và phiếu gia công nhuộm; gửi trong UC-92 khi chạy UC-20, UC-21, UC-22, UC-43, UC-47, UC-48, UC-58, UC-63): tiêu đề "<tiêu đề tiếng Anh> / <tiêu đề tiếng Việt>"; thân email phần tiếng Anh trước, một đường kẻ, rồi phần tiếng Việt như hiện nay; cùng người nhận, cùng một email (không gửi 2 lần). Lý do, ghi chú, tên khách do người dùng gõ hiện nguyên văn ở cả hai phần. Các email khác (E-06..E-14) giữ tiếng Việt như cũ | - |
| BR-181 | **Menu theo ngôn ngữ đang chọn** (thêm 2026-12-09, người dùng chọn 6b; **sửa 2026-12-10** theo yêu cầu người dùng vì ghi hai thứ tiếng quá dài): tên các mục và tên nhóm (Sales, Phòng SO, Ngành, Báo giá TCDN) của app vải ở menu bên trái chỉ ghi theo ngôn ngữ người xem đã chọn (ví dụ "Việc chờ tôi" / "My tasks"), đổi ngay khi bấm nút. Tiêu đề lớn ở đầu mỗi trang cũng vậy | - |
| BR-182 | **Từ điển Việt – Anh** (thêm 2026-12-09, người dùng chọn 7a): mọi chữ tiếng Anh lấy từ file từ điển "Từ điển Việt – Anh app Tính giá vải dệt" đã được người dùng duyệt (cột "English (dùng)"), không dịch tự động qua mạng. Chữ nào chưa có bản tiếng Anh thì hiện tiếng Việt (không để trống, không báo lỗi). Đổi một chữ tiếng Anh sau này = sửa từ điển qua bước sửa lỗi / mở rộng | - |
| BR-183 | **Số file mỗi lần tải** (thêm 2026-12-10, người dùng chọn Cách 1, 30 file): khung "Tải costsheet từ Excel" nhận 1–30 file F-15 một lần. 1 file -> chạy như UC-69 / UC-70 (tạo xong mở Màn hình 2 của phiếu). 2–30 file -> UC-103 / UC-104. Trên 30 file -> không kiểm file nào | Chọn tối đa 30 file mỗi lần (đang chọn <n> file). Bỏ bớt file rồi kiểm tra lại. |
| BR-184 | **Trạng thái từng file** (sửa 2026-12-30: các trạng thái theo BR-244) (thêm 2026-12-10, người dùng "ok" 3a, 4a): ✅ "Sẵn sàng" (không lỗi, đã có khách hàng); ⚠️ "Cần chọn khách hàng" (BR-161); ⚠️ "Cần chọn trang tính giá" (file có từ 2 trang, BR-127); ⛔ "Lỗi" + lý do (các lỗi BR-127 / BR-129; nhiều lỗi thì ghi lỗi đầu + "và <k> lỗi khác", bấm dòng để xem hết). Cột của bảng: Tạo (ô tích), Tên file, Trạng thái, Mã vải, Khách hàng, Số lượng (m), Nhà máy, Loại giá, Giá bán App (VND/m), Giá bán Excel (VND/m), Chênh lệch %, GP % App, GP % Excel, Điểm bất thường (số), Ghi chú. Dòng ⛔ hoặc còn ⚠️ chưa chọn thì không tích được | - |
| BR-185 | **Loại giá lấy từ file** (thêm 2026-12-10, người dùng sửa câu 1: "loại giá bạn tự check đi, nếu trống F&I thì là FOB thôi, cái này bạn cứ hiển thị ra, xong rồi cho sales chọn lại nếu sai"): app đọc ô F của dòng "Chi phí vận chuyển và bảo hiểm" (TCDN F125, HCM F123): trống hoặc 0 -> FOB; lớn hơn 0 -> CIF. Loại giá này hiện ở cột Loại giá của dòng (tải nhiều file) hoặc điền sẵn ô Loại giá (tải 1 file, sửa UC-69: trước đây Sales tự chọn); Sales đổi được sang loại khác trước khi tạo phiếu (đổi xong app kiểm lại riêng file đó). Phiếu tạo ra dùng Loại giá đang chọn và vẫn theo BR-29 (ví dụ đổi sang CIF khi file có F&I = 0 thì phiếu nhắc nhập F&I lúc gửi duyệt) | - |
| BR-186 | **File trùng** (thêm 2026-12-10, người dùng "ok" 5a): file có cùng tên với một file đã tạo phiếu (4.31 của phiếu chưa Hủy) hoặc trùng tên với dòng khác trong cùng đợt -> vẫn kiểm bình thường, thêm cảnh báo ở cột Ghi chú, ô Tạo mặc định không tích; Sales tích thì vẫn tạo phiếu mới | File này đã tạo costsheet <số> ngày <dd/mm/yyyy>. / Trùng tên file với dòng <n>. |
| BR-187 | **Tạo nhiều phiếu** (sửa 2026-12-30, BR-244: dòng 🟡 cũng tạo được) (thêm 2026-12-10, người dùng "ok" 2a, 3a, 6a): chỉ dòng được tích và đang ✅ được tạo; mỗi file tạo riêng (file sau vẫn tạo khi file trước không tạo được); không dòng nào được tích -> nút "Tạo các phiếu nháp" mờ. Sau khi tạo: bảng kết quả + F-21; bảng kiểm tra của đợt đã tạo được xóa để không tạo trùng khi bấm lại | Đã tạo <n> costsheet nháp từ <n> file. / <k> file không tạo được: xem cột Lý do. |
| BR-188 | **Team Dệt** (thêm 2026-12-14, người dùng chọn 1c, 3a, 5a): vai trò mới `DET` ("Team Dệt") cạnh Team FS1 / FS2 trên trang quản trị. Người có SALES hoặc TRUONG_TEAM + DET lập costsheet thuộc team "DET" (hiện "Dệt"), mọi hình thức bán như Sales; có từ 2 team (FS1 / FS2 / Dệt) thì không lập được phiếu (BR-51). Xem, sửa, sao chép, gửi duyệt, duyệt như các team khác: Sales / Trưởng team chỉ thấy phiếu team mình (BR-52); phiếu team Dệt do Trưởng team + DET, Trưởng đơn vị hoặc SO duyệt (BR-53). Màn hình 1 lọc Team có thêm "Dệt" | Tài khoản của bạn chưa được gán team FS1 / FS2 / Dệt. Liên hệ quản trị viên. |
| BR-189 | **Phiếu team Dệt không qua ngành Dệt kiểm** (thêm 2026-12-14, người dùng chọn 2a; vòng 2 câu 2a): costsheet team Dệt không có trong danh sách chờ / đã kiểm của ngành Dệt HCM (UC-56, BR-125), không ghép được ở "Tìm OC" / file OC của ngành Dệt; trên phiếu, trạng thái ngành Dệt hiện "Không cần (team Dệt)". Phần nhuộm của phiếu team Dệt (Vải Thành Phẩm / Vải Nhuộm / Gia công nhuộm) vẫn qua ngành Nhuộm HCM / TCDN như cũ (BR-110). Ngành Dệt vẫn xem (chỉ xem) phiếu team Dệt; báo cáo doanh thu ngành Dệt vẫn lấy đơn giá từ phiếu team Dệt như mọi phiếu (BR-120, BR-171) | - |
| BR-190 | **Team Dệt không lập phiếu gia công nhuộm** (thêm 2026-12-14, người dùng chọn 6a): người có team Dệt (không có SO) không tạo / sao chép / tải từ file phiếu gia công nhuộm (UC-40, UC-45, UC-97, UC-98) (sửa 2026-12-22 (c), BR-209..BR-211: team GCN thì ngược lại: chỉ lập phiếu gia công nhuộm; FS1 / FS2 không lập phiếu mới, BR-210) | Team Dệt không lập phiếu gia công nhuộm. |
| BR-191 | **Bản sao cho người gửi duyệt, mỗi người tự bật** (thêm 2026-12-14, người dùng chọn 4a "kèm mail của member gửi duyệt"; khi làm, người dùng chọn "Mỗi người tự bật" để Sales FS1 / FS2 giữ như cũ): ô "Email của tôi" (UC-91) có thêm ô tick "Nhận bản sao khi tôi gửi duyệt", mặc định không tick. Người đã tick bấm gửi duyệt costsheet (E-01) hoặc phiếu gia công (E-03) -> chính họ cũng là người nhận email đó (chung 1 email với người duyệt); không tick -> như trước, người gửi không nhận. Vẫn bỏ qua khi người đó chưa có email (4.36) hoặc đã tắt loại email đó (4.37) (BR-149). Người gửi duyệt cũng là người duyệt (trưởng team tự gửi) có tick thì nhận 1 email, không tick thì không nhận (như trước). Áp dụng mọi team | - |
| BR-192 | **Bảng giá chi tiết từng mã hàng trong email phiếu gia công chờ duyệt** (thêm 2026-12-14, người dùng duyệt mẫu PDF "Mẫu email phiếu gia công chờ duyệt - 14-12-2026", chọn 3a): email E-03 có thêm, ngay sau bảng thông tin chính (BR-151), bảng tiêu đề "Bảng giá chi tiết từng mã hàng" (phần tiếng Anh BR-180: "Price details by item"). Mỗi dòng mã hàng của phiếu (4.22) là một hàng, theo thứ tự trên phiếu, 9 cột: STT, Mã hàng, Style, OC, Số lượng (m), Giá gia công (đ/m), Giá vốn (đ/m), Thành tiền (đ), %GP (tiếng Anh: No., Item code, Style, OC, Quantity (m), Job price (VND/m), Cost (VND/m), Amount (VND), %GP). Số lấy từ phiếu đã lưu: Giá gia công = giá gia công của dòng (4.22), Giá vốn = tổng định mức đ/m của dòng, Thành tiền = giá GC của dòng, %GP của dòng (4.23); chưa có số thì để trống. Cuối bảng dòng "Tổng" (Total): tổng số lượng, tổng thành tiền, %GP cả phiếu (bằng số ở bảng thông tin chính). Số viết theo từng phần: tiếng Việt 12.000 / 18,5%, tiếng Anh 12,000 / 18.5%. Phiếu quá 200 dòng: theo BR-151 (200 dòng đầu, rồi "còn <n> dòng, xem trong app"), dòng Tổng vẫn tính cả phiếu. Các email khác (E-01, E-02, E-04..E-14) giữ như cũ | - |
| BR-193 | **Ký tên cuối email phiếu gia công chờ duyệt** (thêm 2026-12-14, người dùng chọn 1a, 2a): email E-03 kết thúc bằng phần ký tên, sau đường dẫn mở phiếu: dòng "Best regards / Trân trọng,", dòng họ tên người bấm gửi duyệt (như tên hiện trên phiếu), dòng email của người đó đã lưu trong app (4.36); người đó chưa có email trong app thì chỉ ghi họ tên. Ký một lần ở cuối email (sau phần tiếng Việt). Gửi lại email (BR-157) giữ nguyên phần ký tên của lần gửi đầu. Các email khác giữ như cũ, không ký tên (sửa 2026-12-22: E-01 cũng ký tên, BR-206) | - |
| BR-194 | **Giá sợi theo hình thức bán** (thêm 2026-12-18, người dùng chọn 1a, 2a, 3a, 4a): giá sợi chỉ cần cho hình thức bán có tính tiền sợi. (a) Mộc, Vải Thành Phẩm: như cũ - tải file (BR-129) và gửi duyệt (BR-42) bắt mọi dòng sợi có tỷ lệ > 0 phải có giá. (b) Gia công dệt (khách giao sợi, BR-89): tải file vẫn kiểm dòng sợi trong file khớp sợi của mã vải (thiếu / dư / khác tên là lỗi, vì app tính số kg sợi khách cần giao) nhưng không bắt giá; gửi duyệt không bắt giá. (c) Vải Nhuộm (Sales mua mộc về nhuộm), Gia công nhuộm (khách giao mộc, BR-90): tải file bỏ qua bảng sợi của file - không kiểm tên, không bắt giá, bảng sợi để trống vẫn tải được; phiếu lấy dòng sợi theo mã vải như phiếu tạo tay; gửi duyệt không bắt giá sợi (Vải Nhuộm vẫn bắt giá mộc mua ngoài) và không kiểm hạn giá sợi (BR-44). (d) (thêm 2026-12-18, người dùng "Sửa luôn"): Vải Nhuộm gửi duyệt cũng không đòi dòng Se, nguyên liệu hồ / Mắc phân băng (như Gia công nhuộm), vì màn hình Vải Nhuộm ẩn thẻ Dệt và chi phí Dệt = 0. Phiếu đã lưu giữ nguyên (giá sợi nếu có vẫn lưu, không dùng để tính) | - |
| BR-195 | **Nguồn đơn giá báo cáo doanh thu** (thêm 2026-12-21, người dùng chọn 1a, 3b, 5a; sửa BR-120): đơn giá của ngành luôn lấy từ phiếu trong app ghép theo OC (costsheet Vải Thành Phẩm / Vải Nhuộm / Mộc, costsheet Gia công dệt / Gia công nhuộm, dòng phiếu gia công nhuộm), số VND đã lưu trong kết quả tính của phiếu; phiếu chọn theo BR-120 / BR-171. OC không có phiếu: (a) dòng có cột Loại hàng = "HT" (không phân biệt hoa thường, bỏ khoảng trắng) -> dùng 8 cột đ/m của file, nguồn "File ngành"; HT không có đơn giá trong file -> "Chưa có đơn giá", lý do "Hàng HT: nhập đơn giá trong file sản lượng", không gửi được yêu cầu Sales (ô Sales nhận khóa); (b) dòng khác -> "Chưa có đơn giá" như BR-120, đơn giá trong file (nếu có) không dùng, cột Ghi chú thêm "Đơn giá trong file không dùng (chỉ dùng cho hàng HT)". OC có phiếu thì luôn lấy theo phiếu, kể cả dòng HT | - |
| BR-196 | **Hàng nhận gia công** (thêm 2026-12-21, làm rõ BR-121, BR-122): dòng là hàng nhận gia công khi phiếu ghép được là costsheet Gia công nhuộm / Gia công dệt hoặc dòng phiếu gia công nhuộm; giá nhận gia công lấy trên phiếu (giá bán đ/m của costsheet, đơn giá nhận GC của dòng phiếu gia công). Dòng nguồn "File ngành" (HT) và dòng chưa có đơn giá là hàng công ty, chênh lệch = 0, dù cột Loại hàng của file ghi "…-GC" | - |
| BR-197 | **Trạng thái và duyệt trên báo cáo doanh thu** (thêm 2026-12-21, người dùng chọn 2c + cột trạng thái, vòng 2: 1a, 2a): bảng chi tiết có cột "Trạng thái phiếu" (Chờ duyệt / Đã duyệt / Đã chốt đơn; trống khi không có phiếu) và "Ngành kiểm" (Chờ kiểm / Đã duyệt / Từ chối theo BR-111; "Không kiểm" khi phiếu không thuộc ngành kiểm, ví dụ costsheet team Dệt ở báo cáo Dệt HCM, BR-189). Hai cột luôn hiện trạng thái lúc mở báo cáo (cả báo cáo Đã chốt). Ngành duyệt / từ chối trên bảng (UC-105): chỉ dòng có phiếu ngành được kiểm, đang Chờ kiểm hoặc Từ chối; từ chối cần lý do ≥ 5 ký tự và làm như BR-113 (phiếu Chờ duyệt -> Trả lại). Duyệt / từ chối không đổi số tiền báo cáo (đơn giá vẫn theo phiếu); phiếu bị Trả lại thì lần "Tính lại báo cáo" sau không còn ghép được (Nháp / Trả lại không được lấy, BR-120) | Dòng <OC>: vui lòng nhập lý do từ chối (ít nhất 5 ký tự). / Dòng <OC>: chọn Duyệt hoặc Từ chối, không chọn cả hai. / Dòng <OC>: phiếu không thuộc ngành <ngành> kiểm. |
| BR-198 | **Chỗ lệch trên báo cáo doanh thu** (thêm 2026-12-21, người dùng chọn 4a): với dòng có phiếu, so Quy trình / Nguyên liệu / Cấp màu ngành ghi trong file sản lượng với phiếu theo đúng cách của BR-112 (Nhuộm TCDN: nguyên liệu, cấp màu, công đoạn / tính năng / gia công ngoài thiếu – dư; Nhuộm HCM: nguyên liệu, cấp màu; ô trống không so); ghi vào cột "Chỗ lệch", nhiều chỗ cách nhau "; ". Không có chỗ lệch -> trống. Dòng không có phiếu -> trống. Chỗ lệch không đổi số tiền. Báo cáo Dệt HCM: chưa so ở lần này (xem lại khi làm ngành Dệt) (sửa 2026-12-22 (d), BR-215: báo cáo Dệt HCM so như BR-126) | - |
| BR-199 | **Cột Nhuộm? và GC?** (thêm 2026-12-21, người dùng chọn 5a, 6a): Nhuộm? = "X" khi Quy trình của dòng (file; trống thì công đoạn của phiếu) có công đoạn High Pressure Dyeing, Kuster hoặc Rapid (so không phân biệt hoa thường, bỏ số thứ tự lần như "Kuster 2"); ngược lại "GC NGOÀI" khi đơn giá chỉ có GC ngoài (và CPQL), các khoản Nhân công, Khấu hao, Điện, Vật tư, Hóa chất, Nhiên liệu đều 0; còn lại "0". GC? = "full" khi đơn giá chỉ có GC ngoài (và CPQL) như trên; "công đoạn" khi GC ngoài > 0 và có khoản khác; trống khi GC ngoài = 0. Chỉ báo cáo Nhuộm TCDN / Nhuộm HCM; báo cáo Dệt HCM để trống (giữ nguyên 2026-12-22 (d): file Dệt không có 2 cột này, BR-216) | - |
| BR-200 | **Tỷ giá báo cáo ngành theo năm** (thêm 2026-12-21, người dùng chọn 3a; sửa BR-123): cột USD của báo cáo doanh thu ngành = VND / tỷ giá 4.41 của năm báo cáo; SO nhập ở Màn hình 6 (UC-106), năm 2026 điền sẵn 24.200. Năm chưa có tỷ giá -> cột USD trống và báo "Chưa có tỷ giá báo cáo ngành năm <YYYY>. Phòng SO nhập ở màn hình Tỷ giá." Số VND của đơn giá lấy nguyên từ phiếu (không đổi qua tỷ giá) | Tỷ giá phải lớn hơn 0. / Chưa có tỷ giá báo cáo ngành năm <YYYY>. Phòng SO nhập ở màn hình Tỷ giá. |
| BR-201 | **File Excel báo cáo doanh thu** (thêm 2026-12-21, người dùng chọn 8a; sửa F-14): như file mẫu của ngành (`BCDT NN TCDN - Tháng 10_2026.xlsx`): sheet `Details_T<MM>.<YY>`: dòng 1 "BÁO CÁO DOANH THU NGÀNH <NHUỘM DN / NHUỘM HCM / DỆT HCM>", dòng 2 "THÁNG <MM> NĂM <YYYY>", dòng 4–5 tiêu đề 2 tầng: STT, Loại hàng, Số PO, Mặt hàng, Quy trình, Nhuộm?, Nguyên liệu, Cấp màu, Khách hàng, Số met, "Chi phí sản xuất" (8 khoản + Tổng cộng, đ/m), "Tổng doanh thu" (8 khoản + Tổng cộng, đồng), Chênh lệch nhận gia công (GP amount), GC?; sau đó thêm Số kg, Nguồn đơn giá, Trạng thái phiếu, Ngành kiểm, Chỗ lệch, Ghi chú. Tổng cộng đ/m, 8 khoản thành tiền và tổng là công thức Excel (=SUM, =Số met × đ/m) như mẫu. Sheet `BCDT_SO`: tiêu đề "BÁO CÁO DOANH THU - THÁNG <MM> NĂM <YYYY>"; các dòng Sản lượng, Doanh thu hàng công ty, Doanh thu hàng nhận gia công, Chênh lệch DT nhận gia công, Tổng doanh thu, 7 khoản, "GC ngoài _ toàn quy trình", "GC ngoài _ công đoạn": cột VND là công thức SUMIFS trên sheet chi tiết như mẫu, cột USD = VND / tỷ giá báo cáo ngành (BR-200), ghi rõ tỷ giá dùng | - |
| BR-202 | **Bảng gửi yêu cầu Sales dưới bảng chi tiết** (thêm 2026-12-21, người dùng: "làm 1 bảng phía dưới tổng hợp các OC rồi ngành có chỗ chọn tên Sales xong bấm nút gửi yêu cầu để hệ thống gửi email cho sales"; sửa BR-172): ngay dưới bảng chi tiết của báo cáo (Thực tế và Kế hoạch) có bảng "OC chưa có đơn giá – gửi Sales" gồm mọi dòng Chưa có đơn giá trừ hàng HT (BR-195): tick, Số OC, Mặt hàng, Khách hàng, Sản lượng, Lý do, **Loại yêu cầu** (ô chọn: "Tính giá cho OC" / "Nhập OC cho phiếu"), **Sales nhận** (ô chọn họ tên), Trạng thái yêu cầu; nút "Gửi yêu cầu Sales (<n>)" (hỏi lại). Gợi ý: app tìm phiếu chưa ghi OC của đúng ngành / nhà máy (costsheet hoặc dòng phiếu gia công, trạng thái Chờ duyệt / Đã duyệt), cùng mã hàng và (khi file có) cùng khách hàng; tìm được 1 hoặc nhiều phiếu -> Lý do ghi "Có thể là phiếu <số> v<n> (<trạng thái>, chưa ghi OC)" (tối đa 3 phiếu, phiếu duyệt gần nhất trước), Loại yêu cầu điền sẵn "Nhập OC cho phiếu" với phiếu đầu tiên và Sales nhận = người lập phiếu đó; không tìm được -> "Tính giá cho OC", Sales nhận theo BR-172. Ngành đổi được cả hai ô. Gửi -> mỗi dòng 1 yêu cầu 4.28 ("Nhập OC cho phiếu" ghi cả OC ngành đề nghị và số phiếu), Sales nhận email E-06 và việc ở Việc chờ tôi như hiện nay; không gửi trùng yêu cầu đang Chờ Sales cùng ngành, cùng OC. Thẻ "OC chưa có đơn giá" cũ giữ để xem riêng. Sales làm xong -> dải nhắc BR-173 và "Tính lại báo cáo" (báo cáo Thực tế) / "Lưu kế hoạch" lần mới (Kế hoạch) | Dòng <OC>: vui lòng chọn Sales nhận yêu cầu. / OC <OC> đã có yêu cầu <số yêu cầu> đang chờ Sales. / Dòng <OC>: loại "Nhập OC cho phiếu" cần chọn phiếu. |
| BR-203 | **Báo cáo kế hoạch** (thêm 2026-12-21, người dùng "ok" 1a, 4a, 6a, 7a): mỗi ngành × tháng có 1 báo cáo Thực tế (như cũ: Nháp ghi đè, Chốt tháng, email E-12) và nhiều bản Kế hoạch. Mỗi lần "Lưu kế hoạch" tạo bản mới "Kế hoạch lần <n>" (ghi người, lúc lưu), bản cũ giữ nguyên số (cả đơn giá tại lúc lưu), chỉ xem, xuất Excel F-14 được, không tính lại, không chốt; không gửi email E-12. File kế hoạch dùng mẫu F-13, Sản lượng hiểu là sản lượng dự kiến. Duyệt trên báo cáo (UC-105) làm được ở cả bản Kế hoạch (cùng kết quả kiểm chung). Báo cáo đã lưu trước 2026-12-21 là Thực tế | - |
| BR-204 | **So sánh 2 bản** (thêm 2026-12-21, người dùng "ok" 2a, 3a, 5a): chọn 2 bản bất kỳ của cùng ngành × tháng (Kế hoạch lần n / Thực tế), dùng số đã lưu của mỗi bản. Tổng: Sản lượng, DT hàng công ty, DT nhận gia công, Chênh lệch GC, Tổng doanh thu, 8 khoản; mỗi dòng Bản A, Bản B, Chênh lệch = B − A, % = chênh lệch / A (trống khi A = 0). Chi tiết theo OC (ghép như BR-114): sản lượng, tổng đ/m, doanh thu của A và B, chênh lệch, %; Ghi chú "Chỉ có ở bản A" / "Chỉ có ở bản B" / "Đổi đơn giá" (tổng đ/m khác nhau quá 0,5 đ/m) / "Đổi phiếu" (nguồn đơn giá khác). Ô lọc: Chỉ có ở A, Chỉ có ở B, Đổi đơn giá, Lệch sản lượng trên <x>% (mặc định 10). Xuất F-22 | Chọn 2 bản khác nhau để so sánh. / Tháng <MM>/<YYYY> chỉ có 1 bản báo cáo, chưa có gì để so sánh. |
| BR-205 | **Email costsheet chờ duyệt có chi phí, chi tiết sợi, giá bán và lợi nhuận** (thêm 2026-12-22, người dùng duyệt mẫu PDF "Mẫu email costsheet chờ duyệt - 14-12-2026", chọn 1a, 2a, 3a): email E-01 (phần tiếng Anh và tiếng Việt, BR-180) gồm, theo thứ tự: (1) bảng thông tin chính: Số phiếu, Phiên bản, Mã vải, Khách hàng, Người lập, **Số lượng (m)** (số lượng đặt), Đơn giá bán (/m) (giá và đơn vị tiền Sales nhập), **Doanh thu cả đơn (đ)** = giá bán đ/m × số lượng, **GP cả đơn (đ)** = GP đ/m × số lượng, GP%; (2) bảng "Chi phí từng ngành" (Cost breakdown by department), cột Khoản, đ/m, Cả đơn (đ), Tỷ trọng: dòng Sợi (tổng tiền sợi, gồm thuế BR-160), Dệt (gồm Se, Hồ), Mộc mua (chỉ Vải Nhuộm: giá mộc mua × số mét mộc), Nhuộm, Thanh lý B/C (trừ) (số âm), Chi phí phát sinh, Giá vốn; đ/m = cả đơn / số lượng đặt (Chi phí phát sinh: số đ/m đã nhập, cả đơn = đ/m × số lượng); Giá vốn = giá vốn đ/m của phiếu; Tỷ trọng = khoản / Giá vốn; dòng không thuộc hình thức bán thì bỏ: Mộc = Sợi, Dệt, Thanh lý B/C, Chi phí phát sinh, Giá vốn; Vải Thành Phẩm = Sợi, Dệt, Nhuộm, Thanh lý B/C, Chi phí phát sinh, Giá vốn; Vải Nhuộm = Mộc mua, Nhuộm, Thanh lý B/C, Chi phí phát sinh, Giá vốn; Gia công dệt = Dệt, Chi phí phát sinh, Giá vốn; Gia công nhuộm = Nhuộm, Chi phí phát sinh, Giá vốn (BR-89, BR-90, BR-194); Thanh lý B/C và Chi phí phát sinh vẫn hiện khi bằng 0; (3) bảng "Chi tiết sợi" (Yarn details), chỉ phiếu Mộc và Vải Thành Phẩm có dòng sợi:STT, Hướng (Dọc / Ngang), Tên sợi, Tỷ lệ, Giá nhập (số và đơn vị Sales nhập), Giá (đ/kg), Sợi cặn, Thuế, Số kg, Thành tiền (đ), đ/m, rồi dòng Tổng (tỷ lệ, số kg, thành tiền, đ/m); (4) bảng "Giá bán và lợi nhuận" (Price and profit), cột Khoản, đ/m, USD/m (= đ/m / tỷ giá của phiếu, 4 số lẻ): Giá bán, Giá vốn, GP, GP%, S&A, Commission, F&I, Lãi vay, OP, OP%, Giá có VAT; (5) đường dẫn mở phiếu; (6) ký tên theo BR-206. Số lấy từ kết quả tính đã lưu của phiếu lúc gửi duyệt; phiếu chưa tính thì các bảng (2)–(4) bỏ, các ô số để trống. Số viết theo từng phần như BR-192 (tiếng Việt 12.000 / 18,5%, tiếng Anh 12,000 / 18.5%). Email E-02 (đã duyệt / bị trả lại) giữ như cũ (sửa 2026-12-22 (b): phần tiếng Anh ghi tiền bằng USD theo BR-207, phần tiếng Việt giữ như trên) | - |
| BR-206 | **Ký tên cuối email costsheet chờ duyệt** (thêm 2026-12-22, người dùng chọn 4a): email E-01 kết thúc bằng phần ký tên như BR-193: "Best regards / Trân trọng,", họ tên người bấm Gửi duyệt, email của người đó đã lưu trong app (4.36); chưa có email thì chỉ ghi họ tên. Gửi lại email (BR-157) giữ nguyên nội dung lần đầu | - |
| BR-207 | **Phần tiếng Anh của email costsheet chờ duyệt ghi tiền bằng USD** (thêm 2026-12-22, người dùng chọn 2a, 3b): trong email E-01, phần tiếng Anh đổi mọi số tiền đồng sang USD = số đồng / tỷ giá của phiếu (tỷ giá đã lưu trong kết quả tính của phiếu), **2 số lẻ** (ví dụ 2.26, 60,545.00 → 2.26); phần tiếng Việt giữ nguyên bằng đồng như BR-205. Cụ thể phần tiếng Anh: (1) bảng thông tin: thêm dòng **Exchange rate** = "26,790 VND/USD" ngay sau Unit price; Unit price (/m) ghi USD (giá Sales nhập USD thì ghi đúng số đó, nhập đồng thì đổi ra USD); **Order revenue (USD)**, **Order GP (USD)**; (2) bảng Cost breakdown by department: cột Item, USD/m, Whole order (USD), Proportion (tỷ trọng giữ nguyên); (3) bảng Yarn details: Entered price giữ đúng số và đơn vị Sales nhập; Price (USD/kg), Amount (USD), USD/m; (4) bảng Price and profit: cột Item, USD/m (bỏ cột đồng); GP%, OP% giữ %. Phiếu chưa tính hoặc tỷ giá bằng 0 thì các ô tiền USD để trống | - |
| BR-208 | **Số trong bảng của email canh phải** (thêm 2026-12-22, người dùng chọn 1a): trong mọi email của app (chờ duyệt, đã duyệt / trả lại, phiếu gia công, yêu cầu, báo giá, báo cáo...), ở cả phần tiếng Anh và tiếng Việt, cột nào chỉ có số (số tiền, số lượng, %, số có kèm đơn vị như "2,26 USD", "26,790 VND/USD") thì cả tên cột và các ô canh phải; cột có chữ (tên khoản, tên sợi, hướng, khách hàng...) canh trái như cũ. Dòng "Tổng" / "Total" không làm đổi cách canh của cột. Bảng thông tin chính (Thông tin / Giá trị) có cả chữ và số trong cùng cột Giá trị nên ô nào là số thì canh phải, ô chữ canh trái. Nội dung chữ và số không đổi | - |
| BR-209 | **Team Gia công nhuộm** (thêm 2026-12-22, người dùng "ok" theo đề xuất 1a, 2a, 5a): vai trò mới `GCN` ("Team Gia công nhuộm") cạnh Team FS1 / FS2 / Dệt trên trang quản trị. Người có SALES hoặc TRUONG_TEAM + GCN lập phiếu gia công nhuộm thuộc team "GCN" (lập mới UC-40, sao chép UC-45, tải từ file UC-97 / UC-98), sửa, tính, gửi duyệt, rút lại phiếu của mình như Sales hiện nay. Có từ 2 team (FS1 / FS2 / Dệt / GCN) thì không lập được phiếu (BR-51). Xem: Sales / Trưởng team GCN thấy phiếu gia công team GCN (BR-52). Duyệt: Trưởng team + GCN, Trưởng đơn vị, SO (BR-53); email E-03 chờ duyệt gửi những người này (BR-148). Phần nhuộm của phiếu vẫn qua ngành Nhuộm kiểm như cũ (BR-110). Người có SO + GCN lập costsheet thì costsheet thuộc team "SO" | Tài khoản của bạn chưa được gán team. Liên hệ quản trị viên. |
| BR-210 | **Team FS1 / FS2 không lập phiếu gia công nhuộm mới** (thêm 2026-12-22, người dùng chọn 3a, 4a): **bắt đầu từ lúc quản trị viên đã gán vai trò GCN cho ít nhất 1 tài khoản đang dùng** (trước đó FS vẫn lập như cũ, để lúc chuyển giao không có lúc nào không ai lập được phiếu), Sales / Trưởng team FS1, FS2 (không có SO) không tạo, sao chép, tải từ file phiếu gia công nhuộm. Phiếu gia công FS đã lập giữ nguyên team FS (không chuyển sang GCN): FS vẫn xem; người lập vẫn sửa, tính, gửi duyệt, rút lại phiếu cũ đang Nháp / Bị trả lại / Chờ duyệt; Trưởng team FS vẫn duyệt phiếu FS đang chờ; mọi thao tác khác (hủy, xuất Excel) như cũ. Costsheet hình thức bán "Gia công nhuộm" của FS giữ nguyên (6a) (sửa 2026-12-24 (b), BR-222: trừ người FS1 / FS2 có "Kiêm gia công nhuộm") | Từ 22/12/2026 phiếu gia công nhuộm do team Gia công nhuộm lập. Liên hệ quản trị viên nếu bạn cần lập phiếu. |
| BR-211 | **Team Gia công nhuộm không lập costsheet** (thêm 2026-12-22, người dùng chọn 2a): người có team GCN (không có SO) không tạo, sao chép, tải từ file costsheet; không có costsheet nào thuộc team GCN | Team Gia công nhuộm chỉ lập phiếu gia công nhuộm. |
| BR-212 | **Loại hàng báo cáo Dệt HCM** (thêm 2026-12-22 (d), người dùng chọn 1a; sửa BR-121): dòng ghép được costsheet Gia công dệt ghi "Hàng NGC" (trước đây "Hàng GC"); costsheet khác ghi "Hàng CTY"; dòng hàng gia công se của file ghi "NGC se" (BR-213); dòng không có phiếu giữ Loại hàng của file như BR-121. Báo cáo Dệt đã chốt giữ chữ cũ; báo cáo Nháp đổi khi "Tính lại báo cáo" | - |
| BR-213 | **Hàng gia công se (NGC se)** (thêm 2026-12-22 (d), người dùng chọn 2a): chỉ ở báo cáo Dệt HCM. Dòng file F-13 có Loại hàng "NGC se" (không phân biệt hoa thường, bỏ khoảng trắng thừa) không cần Số OC; Mặt hàng (tên sợi) bắt buộc; Sản lượng là kg (> 0); 8 cột đơn giá là đ/kg; cột "Giá nhận GC" (hoặc "Giá vốn") là giá nhận gia công đ/kg. Mỗi dòng giữ riêng (không cộng như OC trùng). Nguồn đơn giá "File ngành"; là hàng nhận gia công: thành tiền từng khoản = kg × đ/kg, vào Doanh thu hàng nhận gia công; Chênh lệch nhận gia công = kg × (Giá nhận GC − tổng đ/kg). Không có Giá nhận GC -> chênh lệch 0, Ghi chú "Chưa có giá nhận GC". 8 cột đơn giá đều trống -> "Chưa có đơn giá", lý do "Hàng NGC se: nhập đơn giá trong file sản lượng", không gửi được yêu cầu Sales (như hàng HT, BR-195). Dòng NGC se không ghép phiếu, không có Trạng thái phiếu / Ngành kiểm, Chỗ lệch trống. Báo cáo Nhuộm HCM / Nhuộm TCDN: dòng NGC se bị bỏ qua (như dòng không có OC trước đây). Dòng NGC se có Số OC: vẫn là NGC se, không ghép phiếu | Dòng <n>: hàng NGC se cần ghi tên sợi ở cột Mặt hàng. / Dòng <n>: sản lượng phải là số lớn hơn 0. |
| BR-214 | **Đơn vị tính và sản lượng tổng** (thêm 2026-12-22 (d), người dùng chọn 4a): mỗi dòng báo cáo có ĐVT: "kg" cho dòng NGC se (BR-213), "mét" cho mọi dòng khác (cả báo cáo Nhuộm). Ô tổng và sheet BCDT_SO báo cáo Dệt HCM: "Sản lượng dệt" = tổng Sản lượng các dòng mét (đơn vị mét); "Sản lượng GC công đoạn" = tổng Sản lượng các dòng kg (đơn vị kg). Báo cáo Nhuộm giữ 1 ô Sản lượng (mét) như cũ. Tổng doanh thu báo cáo Dệt tính như BR-122 (sửa 2026-12-21, người dùng chọn 3a): Doanh thu hàng công ty + Doanh thu hàng nhận gia công + Chênh lệch DT nhận gia công, kể cả dòng NGC se; USD theo tỷ giá báo cáo ngành của năm (BR-200, người dùng chọn 7a) | - |
| BR-215 | **Chỗ lệch và quy trình báo cáo Dệt HCM** (thêm 2026-12-22 (d), người dùng chọn 5a; sửa BR-198): dòng ghép được costsheet: cột "Chỗ lệch" ghi như màn hình Duyệt giá ngành Dệt (BR-126): (a) khi file có Quy trình: so các bước Se, Hồ, Cone, Gia công của Quy trình với phiếu -> "Thiếu: <bước>" / "Dư: <bước>"; (b) luôn so thông số vải trên phiếu với dữ liệu mã vải hiện tại -> "Thông số vải khác dữ liệu mã vải: …". File để trống Quy trình -> cột Quy trình ghi quy trình ngắn theo phiếu: "Se" (phiếu có dòng Se), rồi "Hồ" (có Hồ) hoặc "Mắc" (không có Hồ), "Cone" (có dòng cone), "Dệt", "Kiểm", thêm "Gia công" khi phiếu có giá gia công; nối bằng " - ", ví dụ "Se - Mắc - Cone - Dệt - Kiểm"; khi đó không so (a). Chỗ lệch không đổi số tiền; dòng không có phiếu -> trống | - |
| BR-216 | **File Excel báo cáo Dệt HCM** (thêm 2026-12-22 (d), người dùng chọn 6a; sửa BR-201 cho ngành Dệt): như file mẫu `BCDT Ngành Dệt HCM -T.10.2026.xlsx`: sheet `Details_T<MM>.<YY>` dòng 1 "BÁO CÁO DOANH THU NGÀNH DỆT HCM", dòng 2 "THÁNG <MM> NĂM <YYYY>", dòng 4–5 tiêu đề 2 tầng: STT, Loại hàng, Số PO, Mặt hàng, Quy trình, Khách hàng, Sản lượng, ĐVT, "Chi phí sản xuất" (8 khoản + Tổng cộng, đ/ĐVT), "Tổng doanh thu" (8 khoản + Tổng cộng, đồng), Chênh lệch nhận gia công (GP amount, công thức = (Giá nhận GC − Tổng đ/ĐVT) × Sản lượng), Giá nhận GC; sau đó các cột của app: Số kg, Nguồn đơn giá, Trạng thái phiếu, Ngành kiểm, Chỗ lệch, Ghi chú. Không có các cột Nhuộm?, Nguyên liệu, Cấp màu, GC?. Sheet `BCDT_SO`: Sản lượng dệt (mét), Sản lượng GC công đoạn (kg), Doanh thu hàng công ty, Doanh thu hàng nhận gia công, Chênh lệch DT nhận gia công, Tổng doanh thu, 7 khoản, GC ngoài; cột VND là công thức trên sheet chi tiết, cột USD = VND / tỷ giá báo cáo ngành (BR-200), ghi rõ tỷ giá. Báo cáo Nhuộm giữ bố cục BR-201 | - |
| BR-217 | **Trưởng team Gia công nhuộm duyệt mọi phiếu gia công nhuộm** (thêm 2026-12-22 (e), người dùng "Đồng ý, sửa"): người có Trưởng team + Team Gia công nhuộm xem và duyệt / trả lại mọi phiếu gia công nhuộm (mọi team, kể cả phiếu cũ do Sales FS1 / FS2 lập); các phiếu này hiện trong "Việc chờ tôi" và email chờ duyệt. Không thấy, không duyệt costsheet vải dệt (trừ khi có thêm vai trò khác). Trưởng team FS1 / FS2, Trưởng đơn vị, SO vẫn duyệt như BR-53 | - |
| BR-218 | **Bộ lọc bảng chờ duyệt** (thêm 2026-12-24): bảng "Chờ tôi duyệt" có 4 ô lọc: Sales (chọn nhiều), Team (chọn nhiều), Số OC (gõ một phần), Tên vải (gõ một phần; tìm trong cả mã vải và tên vải). Bảng "Phiếu gia công chờ tôi duyệt": Sales, Team (chọn nhiều), Số OC và Tên hàng (gõ một phần; phiếu khớp khi có ít nhất 1 dòng mã hàng khớp). Không phân biệt hoa thường, bỏ khoảng trắng đầu cuối; các ô khác nhau phải cùng khớp; ô trống = không lọc; danh sách Sales, Team chỉ gồm người / team có trong bảng. Đổi bộ lọc hoặc danh sách phiếu trong bảng thay đổi (vừa duyệt xong, có phiếu mới) thì bỏ hết tick, nên chỉ duyệt đúng phiếu người dùng đã tick | Không có phiếu nào khớp bộ lọc. |
| BR-219 | **Số trung bình của nhóm phiếu đang tick** (thêm 2026-12-24, người dùng chọn 1a, 2a, 3c, 6a): chỉ hiện khi tick ≥ 1 phiếu, tiền là USD/m. Mỗi phiếu đổi đồng sang USD theo tỷ giá của chính phiếu đó. Costsheet, m = Số lượng đặt (m): Avg FOB = Σ(Giá bán chưa VAT × m) ÷ Σm (giữ nguyên giá bán, không trừ phí vận chuyển và bảo hiểm, mọi Loại giá); Avg COGS = Σ(Giá vốn × m) ÷ Σm; Avg GP = Σ(GP × m) ÷ Σm; Avg OP = Σ(OP × m) ÷ Σm; GP% nhóm = Σ(GP × m) ÷ Σ(Giá bán × m); OP% nhóm = Σ(OP × m) ÷ Σ(Giá bán × m). Hiện thêm số phiếu và tổng số mét. Phiếu gia công nhuộm: số phiếu, tổng số mét, Doanh thu trung bình = Σdoanh thu ÷ Σm, GP trung bình = ΣGP ÷ Σm, GP% nhóm = ΣGP ÷ Σdoanh thu. Tiền 4 số lẻ, % 2 số lẻ. Phiếu chưa có kết quả tính, không có tỷ giá hoặc số mét = 0 thì không cộng và được nêu dưới dòng số | <n> phiếu chưa đủ số để tính trung bình: <số phiếu>. |
| BR-220 | **Kiểm GP trước khi duyệt** (thêm 2026-12-24, người dùng chọn 4a, 6a; sửa BR-28, BR-102): áp dụng cho duyệt một phiếu và nhiều phiếu, costsheet và phiếu gia công nhuộm. Phiếu dưới ngưỡng khi GP% < ngưỡng GP% của chính phiếu (bằng ngưỡng là đạt); phiếu gia công xét %GP cả phiếu. Có ≥ 1 phiếu dưới ngưỡng thì phải bấm "Xác nhận duyệt" trong cửa sổ cảnh báo mới duyệt; bất kỳ ai có quyền duyệt phiếu đều xác nhận được. Phiếu dưới ngưỡng mà người duyệt chưa được cảnh báo (số của phiếu vừa đổi) thì không duyệt, các phiếu khác vẫn duyệt. Chỉ OP% dưới ngưỡng thì không hiện cửa sổ này, vẫn nhắc như trước. Duyệt tự động (BR-35) không đổi | Không duyệt được <số>: GP% (<x>%) thấp hơn ngưỡng <y>%, cần xác nhận duyệt. |
| BR-221 | **Ghi nhận xác nhận duyệt GP dưới ngưỡng** (thêm 2026-12-24, người dùng chọn 5a): mỗi phiếu dưới ngưỡng được duyệt lưu 4.19a (lý do ghi 1 lần dùng cho mọi phiếu dưới ngưỡng của lần duyệt đó). Lịch sử costsheet, dòng "Duyệt", cột ghi chú: "Xác nhận duyệt GP dưới ngưỡng: GP% <x>% < <y>%." và thêm " Lý do: <lý do>" khi có. Costsheet và phiếu gia công đã duyệt hiện dòng "Đã xác nhận duyệt GP dưới ngưỡng: <người>, <lúc>, GP% <x>% (ngưỡng <y>%)." kèm lý do; ai xem được phiếu thì thấy dòng này. Phiên bản mới, phiếu sao chép không mang theo ghi nhận | - |
| BR-222 | **Kiêm gia công nhuộm** (thêm 2026-12-24 (b), người dùng chọn 1a, 2a, 3a, 4a): vai trò mới `KIEM_GCN` ("Kiêm gia công nhuộm") trên trang quản trị, chỉ có tác dụng với người có SALES hoặc TRUONG_TEAM và đúng 1 team là FS1 hoặc FS2. Costsheet người đó lập thuộc team FS1 / FS2 như cũ (BR-51). Phiếu gia công nhuộm người đó lập mới, sao chép (kể cả sao chép phiếu cũ của team FS), tải từ file thuộc team "GCN"; BR-210 không chặn người này. Xem: costsheet và phiếu gia công cũ của team FS mình như cũ, thêm mọi phiếu gia công nhuộm team GCN. Sửa, gửi duyệt, rút lại: chỉ phiếu do mình lập (BR-31). Duyệt phiếu gia công người kiêm lập: Trưởng team + Team Gia công nhuộm, Trưởng đơn vị, SO (BR-53, BR-217). Trưởng team FS1 / FS2 có ô này lập được phiếu gia công, nhưng chỉ duyệt phiếu của team FS mình, không duyệt phiếu team GCN. Ô này không có tác dụng với team Dệt (BR-190 giữ nguyên), với người chưa có team, và với người đã có Team Gia công nhuộm. Phiếu đã lập giữ nguyên team | - |
| BR-223 | **Báo rõ khi tài khoản có 2 team** (thêm 2026-12-24 (b)): người không có SO, bị tick từ 2 team trở lên (FS1 / FS2 / Dệt / Gia công nhuộm), khi lập costsheet hoặc phiếu gia công nhuộm vẫn bị chặn như BR-51 nhưng câu báo nêu tên các team đang tick và cách sửa. Người chưa có team nào: câu báo như cũ | Tài khoản đang được tick <số> team cùng lúc (<tên các team>) nên app coi như chưa có team. Tài khoản của bạn chưa được gán team FS1 / FS2 / Dệt. Liên hệ quản trị viên. Cách sửa: chỉ giữ 1 team; người làm cả costsheet và gia công nhuộm thì giữ Team FS1 hoặc FS2 và tick thêm "Kiêm gia công nhuộm". |
| BR-224 | **Hệ số theo khách hàng** (thêm 2026-12-25, người dùng chọn: chỉ Gia công dệt; ưu tiên hệ số khách rồi mới tới hệ số mã hàng): costsheet có khách hàng và hình thức bán thuộc một bảng 4.7a đang dùng -> lấy bảng có effective_from mới nhất ≤ ngày tính giá. Với từng cặp công đoạn + khoản mục: có dòng của khách và phiếu đủ điều kiện (nguyên liệu hồ, tổng canh BR-22 nhỏ hơn max_ends) -> định mức × multiplier + addition, không nhân thêm hệ số theo mã hàng (BR-24); không có dòng của khách, hoặc không đủ điều kiện -> dùng hệ số theo mã hàng nếu có, không có thì định mức gốc. Tính trước khi nhân số lượng và trước hệ số hóa chất hồ chung (size_chemical_factor), như BR-24. Phiếu có áp dụng thì thẻ ngành Dệt hiện dòng báo, người duyệt cũng thấy; không chặn gửi duyệt. Phiếu Đã duyệt / Đã chốt đơn giữ nguyên số đã tính; phiếu Nháp / Trả lại tính theo bảng mới khi tính lại | Đang áp dụng hệ số của khách <tên khách> (hiệu lực từ <dd/mm/yyyy>): <công đoạn – khoản mục ×hệ số + cộng thêm>; ... |
| BR-225 | **Kiểm tra bảng hệ số theo khách hàng** (thêm 2026-12-25): khách có trong danh sách; ≥ 1 hình thức bán; ≥ 1 dòng; không trùng công đoạn + khoản mục trong một bảng; hệ số > 0; điều kiện nguyên liệu hồ / tổng canh chỉ dùng cho Mắc Hồ, nguyên liệu hồ phải có trong bảng định mức; không trùng ngày hiệu lực với bảng đang dùng khác của cùng khách | Vui lòng chọn khách hàng. / Vui lòng chọn ít nhất 1 hình thức bán. / Vui lòng nhập ít nhất 1 dòng hệ số. / Dòng <n>: trùng <công đoạn> – <khoản mục>. / Dòng <n>: hệ số nhân phải lớn hơn 0. / Dòng <n>: nguyên liệu hồ và tổng canh chỉ dùng cho Mắc Hồ. / Dòng <n>: nguyên liệu hồ "<x>" không có trong bảng định mức. / Khách <tên khách> đã có bảng hệ số hiệu lực từ <dd/mm/yyyy>. |
| BR-226 | **Danh sách nhận báo cáo doanh thu theo ngành** (thêm 2026-12-28): mỗi ngành 1 danh sách mặc định (4.42) gồm Người nhận và CC, chọn từ người dùng của app hoặc gõ địa chỉ. Ngành chưa cài -> Người nhận theo vai trò như BR-155 (người của ngành, Trưởng đơn vị, SO), CC trống. Phải có ≥ 1 người nhận; tổng Người nhận + CC ≤ 100; một người / một địa chỉ chỉ xuất hiện 1 lần (có ở cả hai thì giữ ở Người nhận). Có tên trong danh sách chỉ để nhận email, không thêm quyền nào trong app | Vui lòng chọn ít nhất 1 người nhận. / Email "<giá trị>" không đúng dạng. Ví dụ đúng: ten@thanhcong.com.vn / Tối đa 100 người nhận mỗi email. |
| BR-227 | **Bớt người nhận cho từng lần gửi** (thêm 2026-12-28, người dùng chọn 1a, 2a, 3a): trước khi lưu, tính lại hoặc chốt tháng, app hiện danh sách mặc định của ngành, tick sẵn tất cả. Người bấm chỉ được **bỏ bớt**, không thêm được người ngoài danh sách, trừ chính mình: người bấm luôn có 1 dòng "(tôi)" trong danh sách, tick sẵn khi có tên trong danh sách mặc định đã cài, không thì để trống. "Chỉ gửi cho tôi" = chỉ còn dòng đó. Bỏ tick chỉ có tác dụng cho lần đó, danh sách mặc định giữ nguyên. Người chưa có email hoặc đã tắt loại email này (BR-149) được ghi dưới bảng kèm lý do, không tick được; riêng dòng "(tôi)" chỉ cần có email. Bỏ hết người nhận mà còn CC -> phải chọn ít nhất 1 người nhận hoặc bấm nút không gửi email. Danh sách mặc định đổi trong lúc cửa sổ đang mở -> không gửi cho người không còn trong danh sách, báo mở lại | Vui lòng chọn ít nhất 1 người nhận, hoặc bấm nút không gửi email. / Danh sách người nhận vừa thay đổi. Vui lòng mở lại và kiểm tra. / Bạn chưa có email trong ứng dụng. Điền ở "Email của tôi" (Việc chờ tôi). |
| BR-228 | **Quyền cài danh sách nhận báo cáo** (thêm 2026-12-28): chỉ SO xem và sửa khung "Người nhận báo cáo doanh thu". Người của ngành chỉ thấy danh sách của ngành mình trong cửa sổ UC-113 | Chỉ Phòng SO được sửa danh sách người nhận báo cáo doanh thu. |
| BR-229 | **Bản nháp và bản chính thức** (thêm 2026-12-28, người dùng chọn 1a): email gửi khi "Lưu báo cáo" / "Tính lại báo cáo" có tiêu đề "[Tính giá vải dệt] BẢN NHÁP – Báo cáo doanh thu ngành <ngành> tháng <MM>/<YYYY>" (thêm "– cập nhật lần <n>" như BR-155) và câu "Đây là bản nháp, số liệu còn có thể thay đổi."; email gửi khi "Chốt tháng" có tiêu đề "[Tính giá vải dệt] BẢN CHÍNH THỨC – Báo cáo doanh thu ngành <ngành> tháng <MM>/<YYYY>" và câu "<người chốt> đã chốt báo cáo doanh thu ngành <ngành> tháng <MM>/<YYYY> (tỷ giá <số> đ/USD)." Nội dung còn lại và file F-14 như BR-155. Chốt tháng luôn xong trước, email không gửi được thì báo như BR-152 | - |
| BR-230 | **Lưu riêng WFX và Peace** (thêm 2026-12-30, sửa BR-01): file của nguồn nào chỉ cập nhật bộ thông số và sợi của nguồn đó (4.1a), không trộn thông số nguồn này với sợi nguồn kia, không ghi đè nguồn kia. Mã không có trong file thì giữ nguyên. Mã "Nhập tay" có trong file thì được thay bằng dữ liệu file như trước. Độ co mắc của mã giữ nguyên. Sau khi có bản mới, SO tải lại đủ 4 file một lần để có cả hai nguồn; trước đó app chỉ có một nguồn cho mỗi mã | - |
| BR-231 | **Nguồn để sẵn khi lập phiếu** (sửa 2026-12-30, BR-241: chỉ còn dùng cho mã chưa có nguồn chuẩn) (thêm 2026-12-30, người dùng chọn 1a): ô "Nguồn mã vải" để sẵn **WFX**, Sales chọn Peace được. Chọn WFX mà (a) WFX không có mã, hoặc (b) WFX thiếu số cần cho hình thức bán của phiếu và Peace có đủ -> app dùng **trọn bộ Peace** (cả thông số và sợi) và hiện rõ lý do. Chọn Peace mà Peace không có mã -> dùng WFX và hiện rõ. Cả hai nguồn đều thiếu số -> giữ nguồn đã chọn, báo thiếu như BR-10 và có dải vàng nêu các ô thiếu (cả với mã chỉ có một nguồn). **Thiếu số** = ô trống, bằng 0 hoặc bằng 1 (số ghi tạm), hoặc không có dòng sợi. Số cần: khổ mộc, mật độ dọc / ngang mộc, g/m mộc; thêm g/m thành phẩm, mật độ ngang thành phẩm khi hình thức bán có nhuộm; Vải Nhuộm / Gia công nhuộm không xét dòng sợi. Mã "Nhập tay": không có ô chọn, ghi "Nhập tay" | Đang dùng Peace vì WFX không có mã <mã>. / Đang dùng Peace vì WFX thiếu <các ô>. / Đang dùng WFX vì Peace không có mã <mã>. |
| BR-232 | **Đổi nguồn trên phiếu** (sửa 2026-12-30, BR-241: chỉ với mã chưa có nguồn chuẩn, hoặc để cập nhật theo nguồn chuẩn) (thêm 2026-12-30, người dùng chọn 5a): chỉ chủ phiếu hoặc SO, phiếu Nháp / Trả lại. Cửa sổ so sánh có: thông số hai nguồn (dòng khác nhau tô màu), dòng sợi hai nguồn, độ co, giá vốn và GP% trước / sau. Sợi trùng tên và hướng giữ giá, thuế, sợi cặn, tick Se / Hồ đã nhập (sửa 2026-12-30, người dùng chọn: tên chỉ khác độ săn như "- 600T/M", dấu cách hoặc dấu gạch vẫn là cùng sợi, "WHITE C" / "BLACK C" với "WHITE CACBON" / "BLACK CARBON" cùng chi số cũng là cùng sợi, tên giống hẳn được ghép trước; khác chi số, số sợi chập, tỷ lệ pha, màu hoặc chữ khác là sợi khác; một sợi nằm ở nhiều dòng thì các dòng lấy cùng giá); sợi mới của nguồn kia chưa có giá thì liệt kê để Sales nhập, giá vốn sau khi đổi ghi "chưa đủ giá sợi". Dòng Se và bảng cone app gợi ý lại; dòng Sales tự nhập giữ nguyên. Số Sales nhập khác (giá bán, nhuộm, chi phí…) giữ nguyên. Lịch sử phiếu ghi "Đổi nguồn mã vải: <cũ> -> <mới>. Giá vốn <x> -> <y> đ/m" | Phiếu không ở trạng thái Nháp / Trả lại nên không đổi nguồn được. / Mã vải <mã> chỉ có ở <nguồn>, không có nguồn khác để đổi. |
| BR-233 | **Phiếu giữ nguồn của mình** (thêm 2026-12-30, người dùng chọn 2a, 3a): sau khi lập, app không tự đổi nguồn của phiếu; tính lại, lưu, gửi duyệt, rút lại đều lấy số mới nhất của **chính nguồn đó**. Phiếu Nháp / Trả lại có trước 2026-12-30 giữ nguồn đang dùng. Phiếu Chờ duyệt, Đã duyệt, Đã chốt đơn, Đã thay thế, Hủy giữ nguyên thông số và giá đã lưu (như trước). Sao chép và phiên bản mới giữ nguồn của phiếu gốc. Đổi sang mã vải khác trên phiếu -> chọn lại nguồn theo BR-231. Nguồn đang dùng thiếu số mà nguồn kia đủ -> dòng nhắc, Sales tự đổi | <Nguồn> thiếu <các ô>, <nguồn kia> có đủ. Bấm "Đổi sang <nguồn kia>" nếu muốn dùng. / <Nguồn> thiếu <các ô>. Hãy nhờ Phòng SO kiểm tra mã vải trước khi dùng giá này. |
| BR-234 | **Nguồn khi tải phiếu từ Excel** (sửa 2026-12-30, BR-241, BR-242: mã có nguồn chuẩn thì lấy nguồn chuẩn; sợi không khớp thì tạo nháp, không từ chối) (thêm 2026-12-30, người dùng chọn 4a; sửa BR-129): tải một hay nhiều file đều để sẵn WFX theo BR-231. Riêng khi phải so dòng sợi (BR-129): sợi trong file không khớp WFX nhưng khớp Peace -> dùng Peace, ghi vào điểm bất thường; không khớp cả hai -> báo lỗi như BR-129 (sửa 2026-12-30, BR-235: ghi theo nguồn có ít tên sợi lệch nhất, bằng nhau thì theo nguồn để sẵn, và nêu rõ nguồn; trước đây luôn ghi theo nguồn để sẵn). Đổi nguồn sau đó trên phiếu theo BR-232 | Đang dùng Peace vì sợi trong file khớp Peace, không khớp WFX. |
| BR-235 | **Tên sợi được coi là một** (thêm 2026-12-30, người dùng chọn 1a, 2a; sửa BR-128 b, BR-129): khi so tên sợi của file Excel với mã vải (UC-69, UC-70, UC-103, UC-104) và khi đổi nguồn (BR-232), hai tên cùng hướng là một sợi khi: (1) giống nhau, không phân biệt hoa thường, dấu, khoảng trắng; hoặc (2) chỉ khác độ săn (như "- 800T/M"), dấu gạch; hoặc (3) "WHITE C" / "BLACK C" với "WHITE CACBON" / "BLACK CARBON" cùng chi số; hoặc (4) có cặp "Đang dùng" ở 4.43. Ghép theo thứ tự (1) -> (4). Cặp nối tiếp được: A = B và B = C thì A = C. Áp dụng cho mọi mã vải, mọi file, mọi team. Phiếu đã có không đổi vì thêm hay bỏ cặp | Hai tên này app đã coi là một sợi, không cần ghép. / Cặp tên này đã có trong danh sách (<trạng thái>). / Vui lòng nhập đủ hai tên sợi. |
| BR-236 | **Gợi ý cặp và khác chi số** (thêm 2026-12-30): sau khi so theo BR-235, app lấy các tên còn lại của file và của mã vải cùng hướng, gợi ý cặp khi **các số chi số và số sợi chập giống hệt nhau** (75D/36F/1, 45/2, 65/35…). Khác một số nào thì không gợi ý, vì khác sợi là khác giá. SO tự thêm một cặp khác chi số ở Màn hình 4 thì phải tích ô "Tôi xác nhận đây là cùng một sợi dù khác chi số" | Hai tên khác chi số (<số 1> / <số 2>). Hãy tích xác nhận nếu vẫn là cùng một sợi. |
| BR-237 | **Ai được ghép** (thêm 2026-12-30, người dùng chọn 1a): chỉ SO đưa cặp vào "Đang dùng", từ chối hoặc bỏ. Sales chỉ gửi. Chờ SO xác nhận -> Đang dùng / Từ chối; Đang dùng -> Đã bỏ. Cặp Từ chối hoặc Đã bỏ thì gửi lại được. Trong khung tải file, mỗi cặp hiện trạng thái: "Đang chờ SO", "SO: khác sợi - <lý do>" | Chỉ Phòng SO được ghép hoặc bỏ tên sợi. / Vui lòng nhập lý do (ít nhất 5 ký tự). / Cặp này vừa được người khác trả lời. Vui lòng mở lại. |
| BR-238 | **Hai nguồn khai khác sợi thật** (thêm 2026-12-30): sau khi so theo BR-235 mà WFX và Peace của một mã vẫn có sợi khác nhau thì app không tự ghép và không tự sửa. Mã này là "Chưa chốt" (BR-239) cho đến khi SO / PD chốt; trong lúc đó file Excel khớp trọn sợi của nguồn nào thì dùng nguồn đó (BR-241 b). Mã được liệt kê ở Màn hình 4 (lọc "Hai nguồn khác sợi", xuất Excel). SO sửa trên app thì lần tải file Peace / WFX sau sẽ ghi đè, nên phải sửa ở hệ thống gốc | - |
| BR-239 | **Nguồn chuẩn app tự điền** (thêm 2026-12-30, người dùng đề nghị): chỉ xét mã có ở cả hai nguồn; mã có một nguồn thì nguồn đó là chuẩn; mã Nhập tay giữ như trước. (a) Một nguồn đủ số, nguồn kia thiếu số -> nguồn đủ số (trên phiếu: xét số cần cho hình thức bán của phiếu như BR-231; ở Màn hình 4: xét mọi số). (b) Hai nguồn đủ số, sợi là một (BR-235) và **định mức sợi lệch dưới 1%** -> **WFX**. (c) Đủ số, định mức lệch dưới 1%, sợi chỉ khác tên mà cùng chi số và số sợi chập (BR-236) -> "Chờ xác nhận tên sợi"; SO ghép tên xong thì thành (b). (d) Khác sợi, hoặc định mức lệch từ 1% -> **"Chưa chốt"**. (đ) Cả hai thiếu số -> **"Thiếu số"**. Định mức sợi = tổng kg sợi (gồm tiêu hao, độ co) cho 1 m vải; % lệch = chênh lệch ÷ số nhỏ hơn. App tính lại mỗi khi số liệu mã vải hoặc cặp tên sợi thay đổi | - |
| BR-240 | **SO / PD chốt nguồn** (thêm 2026-12-30, người dùng chốt): SO và PD chốt được mọi mã có hai nguồn, kể cả mã app tự điền; lựa chọn của người luôn thắng app. Đổi nguồn đã chốt phải ghi lý do. Chốt nguồn đang thiếu số trong khi nguồn kia đủ -> hỏi lại trước khi lưu. Tải file WFX / Peace mới không làm mất lựa chọn; số liệu của mã khác lúc chốt -> hiện "Cần xem lại", nguồn đã chốt vẫn dùng cho đến khi SO / PD chốt lại | Chỉ SO hoặc PD được chốt nguồn chuẩn. / Vui lòng nhập lý do đổi nguồn (ít nhất 5 ký tự). / Mã <mã> vừa được người khác chốt. Vui lòng mở lại. |
| BR-241 | **Phiếu dùng nguồn chuẩn** (thêm 2026-12-30, người dùng "đồng ý"; sửa BR-231, BR-232, BR-234): (a) mã có nguồn chuẩn (người chốt hoặc app tự điền): phiếu nhập tay và phiếu tải từ Excel đều lấy nguồn chuẩn; ô Nguồn mã vải chỉ xem, Sales không đổi được, muốn đổi thì SO / PD chốt lại ở Màn hình 4. (b) Mã Chưa chốt, Chờ xác nhận tên sợi, Thiếu số: phiếu nhập tay để sẵn theo BR-231, Sales đổi được theo BR-232; file Excel lấy nguồn khớp trọn sợi trong file, không khớp nguồn nào thì lấy nguồn ít sợi lệch nhất, bằng nhau thì WFX. (c) Phiếu của mã Chưa chốt **vẫn gửi duyệt được**; trên phiếu và ở chỗ duyệt có dải vàng kèm giá vốn và GP% theo cả hai nguồn. (d) Chốt nguồn không tự đổi phiếu nào. Phiếu Nháp / Trả lại đang dùng nguồn khác nguồn chuẩn có dải vàng và nút "Cập nhật theo nguồn chuẩn" (cửa sổ so sánh như BR-232) | Mã <mã> chưa chốt nguồn chuẩn. Giá vốn theo WFX <x>, theo Peace <y> đ/m. / Nguồn chuẩn của mã <mã> là <nguồn>, phiếu đang dùng <nguồn kia>. |
| BR-242 | **File sai vẫn tạo phiếu nháp** (thêm 2026-12-30, người dùng "đồng ý"; thay phần "có lỗi thì không tạo phiếu" của BR-129): app giữ mọi ô đọc được (BR-128), mỗi chỗ sai thành 1 mục 4.45. Sợi khác tên / thiếu / dư: dòng sợi và định mức vẫn theo mã vải trong app, dòng chưa khớp để trống giá, sợi trong file được giữ tên, giá, thuế, sợi cặn trong mục và **chưa tính vào giá**. Sợi chưa có giá, giá trị không có trong danh sách, số / ngày / thuế sai: ô để trống, mục ghi lại nội dung trong file. (thêm 2026-12-31, người dùng "Sửa luôn đi") Dòng sợi còn trống giá để sẵn đơn vị VND như các dòng lấy từ file, kể cả khi mã vải được nhập sau hoặc đổi nguồn; phiếu nhập tay vẫn để sẵn USD. **Phải chọn trên khung tải** mới tạo được (như khách hàng, BR-161): thị trường, loại đơn hàng, hình thức bán, số lượng khi trống hoặc không dùng được. **Vẫn không tạo được:** file sai mẫu hoặc mẫu cũ (BR-127), trống mã vải hoặc mã sai dạng (BR-02), ngày tính giá chưa có tỷ giá / bộ định mức (BR-61, BR-62). **Mã vải chưa có trong app** (theo file thật ES35150126 người dùng gửi 2026-12-30): vẫn tạo nháp, khổ / mật độ / g/m lấy từ ô I9:J13 và dòng sợi, tỷ lệ lấy từ bảng sợi của file; phiếu có mục "Mã vải chưa có", chưa gửi duyệt được; SO / PD nhập mã xong thì lần tính lại sau app lấy số của mã vải và tự đóng mục. BR-194 giữ nguyên (Vải Nhuộm, Gia công nhuộm không xét sợi; Gia công dệt không bắt giá) | Đã tạo costsheet <số> (Nháp) từ file <tên file>. Còn <n> mục cần điều chỉnh. |
| BR-243 | **Xử lý mục cần điều chỉnh** (thêm 2026-12-30): sợi của file: "Dùng giá này cho sợi…" (chọn dòng sợi cùng hướng của phiếu; giá, thuế, sợi cặn chép sang) hoặc "Bỏ"; dòng sợi trống giá: hết khi có giá; ô trống khác: hết khi Sales chọn / nhập, hoặc bấm "Đã xử lý". Còn mục chưa xử lý: giá vốn, giá bán, GP% ghi **"Tạm tính"** và **không gửi duyệt được** (thêm vào BR-42). Sao chép phiếu thì mang theo các mục chưa xử lý. Đổi sang mã vải khác: mục về sợi giữ lại để Sales gán lại hoặc bỏ | Còn <n> mục cần điều chỉnh. Vui lòng xử lý hết trước khi gửi duyệt. |
| BR-244 | **Trạng thái khi tải nhiều file** (thêm 2026-12-30; sửa BR-184, BR-187): ✅ **Sẵn sàng**: tích sẵn. 🟡 **Cần điều chỉnh (<n> mục)**: tích sẵn, tạo được phiếu nháp. ⚠️ **Cần chọn <ô>** (khách hàng, trang tính giá, thị trường, loại đơn, hình thức bán, số lượng): chưa tích được; chọn xong thành ✅ hoặc 🟡. ⛔ **Không tạo được** + lý do: không tích được. Một file có nhiều trường hợp thì hiện theo thứ tự ⛔, ⚠️, 🟡, ✅. File trùng (BR-186) không tích sẵn. Mã Chưa chốt nguồn chỉ ghi ở cột Ghi chú, không đổi trạng thái. File này không làm dừng file khác. **Sau khi tạo, mọi phiếu đều là "Nháp"**, không thêm trạng thái phiếu mới; Màn hình 1 có cột và ô lọc "Cần điều chỉnh" (số mục còn lại) | Đã tạo <n> costsheet nháp: <a> sẵn sàng, <b> cần điều chỉnh. <k> file không tạo được: xem cột Lý do. |
| BR-245 | **Tải file gia công dệt** (thêm 2026-12-30, người dùng chọn "Mẫu tính giá chung"): dùng mẫu F-15 như các hình thức bán khác, tải 1 hay nhiều file. **File ghi Hình thức bán "Mộc" và Loại đơn hàng "Gia Công" -> app hiểu là Gia công dệt** (người dùng: "họ sẽ chọn Mộc và loại tính giá là gia công"), ghi điểm bất thường. Khung tải có ô "Hình thức bán" điền sẵn theo file, Sales đổi được trước khi tạo phiếu (như Loại giá, BR-185), app kiểm lại riêng file đó; đổi khác file thì ghi điểm bất thường. Gia công dệt: không đòi giá sợi (BR-194 b); sợi khác tên / thiếu / dư thành mục cần điều chỉnh, xử lý bằng "Đúng là sợi…" (chọn dòng sợi của phiếu) hoặc "Bỏ", không chép giá; dòng sợi file không có: bấm "Đã kiểm tra". Nguồn mã vải theo BR-241 vì cần tính số kg sợi khách giao | Hình thức bán trong file: <a>, Sales chọn: <b>. |

## 8. Screens (Màn hình)

### Giao diện đã chốt (UI concept)
Chung:
- Mỗi màn hình là một mục riêng trong menu bên trái của ứng dụng, chia 2 nhóm: **Sales** (Màn hình 1, 2, 3) và **Phòng
  SO** (Màn hình 4, 5, 6, 7).
- Bảng danh sách: chỉ xem (lọc, sắp xếp, tìm), chọn 1 dòng để mở / sửa.
- Bảng trong costsheet (sợi, dòng Se, dòng nhuộm, chi phí vào giá vốn): sửa trực tiếp trong ô như Excel, rồi bấm "Tính
  lại" / "Lưu nháp".
- Không có biểu đồ.
- Hỏi lại (hộp thoại xác nhận) trước khi: Gửi duyệt, Duyệt, Trả lại, Chốt đơn, Hủy, Lưu dữ liệu vải, Lưu bộ định mức.
  Không hỏi lại với Lưu nháp, Tính lại.
- Thông báo ngắn sau mỗi thao tác thành công.

Tiếng Việt / English (2026-12-10, người dùng "ok" toàn bộ đề xuất 1a, 2a, 3a, 4a):
- Nút chọn ngôn ngữ ở góc trên bên phải của mọi trang app vải, ngang dòng "Trang chủ › …": hai nút liền "Tiếng Việt |
  English", nút đang chọn tô đậm. Bấm -> trang đổi ngay, không có câu báo.
- Menu bên trái: "<tiếng Việt> · <English>", tên giống nhau ở hai thứ tiếng (ví dụ "Costsheet") chỉ ghi một lần.
- **Sửa 2026-12-10 (người dùng: "đặt nút phía thanh công cụ để những danh mục cũng đồng thời điều chỉnh được ... hiển thị
  như hiện tại thì quá dài"):** nút "Tiếng Việt | English" chuyển xuống thanh bên trái (dưới ô tên người dùng, nhãn
  "Ngôn ngữ · Language"); menu bên trái chỉ ghi tên theo ngôn ngữ đang chọn (ví dụ "Việc chờ tôi" hoặc "My tasks"), đổi
  ngay khi bấm nút. Thay hai dòng trên.

Đợt 2 – báo giá ngành Nhuộm TCDN (2026-12-03, người dùng "ok" toàn bộ đề xuất):
- Menu: nhóm mới **"Báo giá TCDN"** gồm 3 mục "Báo giá hóa chất" (Màn hình 13), "Báo giá từng mặt hàng" (Màn hình 14), "Yêu
  cầu báo giá" (Màn hình 15); mục "Đơn giá hóa chất" (Màn hình 12) nằm trong nhóm "Phòng SO".
- Màn hình 12: ô chọn bảng; 4 ô số (Số hóa chất, Dòng USD, Hiệu lực từ, Tỷ giá); bảng chỉ xem (lọc tên / nhà cung cấp / loại
  tiền); khung "Tải bảng giá mới" (SO): "Tải file mẫu", ô tải file, Ngày hiệu lực, Tỷ giá, "Kiểm tra", "Lưu bảng giá" (hỏi
  lại); bảng "Hóa chất pha" sửa trong ô (SO) + "Lưu hóa chất pha".
- Màn hình 13: 5 thẻ Coating / Santa / Bonding / Tính năng đặc biệt / Thuốc nhuộm đặc biệt; mỗi thẻ: bộ lọc (tên SY / mã hàng,
  khách hàng, gia công, trạng thái, mã); 4 ô số (Đã duyệt, Chờ duyệt, Chưa đủ toa, Nháp); bảng chỉ xem, chọn 1 dòng -> khung
  chi tiết bên dưới để sửa: thông tin dòng; Coating mỗi lớp keo 1 bảng nhỏ (Hóa chất | Số phần, sửa trong ô; chỉ đọc g/m,
  đơn giá, thành tiền) + ô G/Y keo + "+ Thêm lớp" / "Xóa lớp"; Bonding / Santa / Thuốc nhuộm đặc biệt 1 bảng toa; tổng đ/m,
  USD/m; nút "Lưu nháp", "Gửi duyệt", "Duyệt", "Trả lại", "Ngưng dùng" (hỏi lại), "Sao chép"; lịch sử phiên bản. Nút đầu
  trang: "Thêm dòng giá", "Tải từ file" (hỏi lại khi lưu), "Tính lại theo giá mới" (hỏi lại), "Báo giá cho Sales", "Xuất
  Excel"; "Duyệt các dòng đã chọn" cho trưởng ngành (hỏi lại).
- Màn hình 14: danh sách (bộ lọc + bảng chỉ xem, chọn + "Mở", "Tạo báo giá", "Sao chép"); báo giá đang mở: đầu phiếu, bảng
  công đoạn sửa trong ô, chọn 1 công đoạn -> bảng hóa chất của công đoạn (sửa trong ô); ô tổng 7 khoản, đ/m, USD/m; nút
  "Lưu nháp", "Gửi duyệt", "Duyệt", "Trả lại", "Ngưng dùng" (hỏi lại), "Xuất Excel".
- Màn hình 15: 3 ô số (Mới, Đang báo giá, Chờ duyệt); bộ lọc trạng thái / loại / Sales; bảng chỉ xem, chọn 1 dòng -> "Nhận
  làm", "Lập báo giá", "Dùng giá có sẵn", "Từ chối" (lý do, hỏi lại), "Mở phiếu".
- Costsheet / phiếu gia công TCDN: ở dòng công đoạn Coating / Santa / Bonding, tính năng đặc biệt, Giá hóa chất thuốc nhuộm,
  Chi phí phát sinh / báo giá riêng: nút "Chọn giá" mở khung 4 ô chọn nối tiếp (Tên SY, Khách hàng, Gia công, Quy trình) +
  bảng các dòng khớp (Mã | đ/m | Ngày) -> "Dùng giá này"; nút "Yêu cầu báo giá". Không có biểu đồ.

Màn hình 1 – Danh sách costsheet (trang đầu, nhóm Sales), từ trên xuống:
1. Bộ lọc:
   - Từ khóa;
   - Trạng thái (chọn nhiều);
   - Team (FS1 / FS2 / Dệt / SO; thêm "Dệt" 2026-12-14, BR-188), Sales, Khách hàng, Nhà máy nhuộm, Loại đơn, Loại giá;
   - Từ ngày – Đến ngày (90 ngày gần nhất);
   - công tắc "Chỉ phiên bản mới nhất" (bật), "Chỉ dưới ngưỡng GP/OP" (tắt);
   - (mở rộng 2026-11-23) bộ lọc Team có thêm giá trị "SO".
   - (mở rộng 2026-11-25) cột Hình thức bán có thêm Gia công dệt / Gia công nhuộm; lọc Loại đơn = "Gia Công" để xem
     riêng phiếu gia công.
2. Ô tổng hợp: Số phiếu, Chờ duyệt, Đã duyệt, Đã chốt đơn, Dưới ngưỡng GP/OP, Độ co thấp / bằng 0.
3. Bảng chỉ xem, chọn 1 dòng, cột theo thứ tự mục "Screen 1" bên dưới; trạng thái hiện dạng nhãn màu.
4. Thanh nút: "Tạo costsheet", "Mở phiếu đã chọn", "Xuất Excel".

(mở rộng 2026-12-02, tải từ Excel, người dùng "ok") Màn hình 1 có thêm khung bấm để mở "Tải costsheet từ Excel" ngay trên bảng, cạnh nút "Tạo costsheet": chọn file + Loại giá + "Kiểm tra file"; kết quả: ô số (nhà máy, khách hàng, mã vải, số mét), bảng so sánh, bảng điểm bất thường, các phần bấm để mở xem sợi / Se / cone / công đoạn đọc được; hoặc bảng lỗi. Nút "Tạo phiếu nháp" không hỏi lại. (sửa 2026-12-03, người dùng chọn 4a) File có từ 2 trang tính giá: sau lần "Kiểm tra file" đầu hiện thêm ô chọn "Trang tính giá" ngay dưới ô chọn file; chọn trang rồi bấm "Kiểm tra file" lại.

(mở rộng 2026-12-10, tải nhiều file, người dùng "ok" 1a..7a) Khung "Tải costsheet từ Excel" nhận 1–30 file (BR-183): ô
chọn file cho chọn nhiều file, dòng nhắc "Chọn 1–30 file tính giá (.xlsm / .xlsx)."; không còn ô Loại giá chọn trước
(app lấy từ file theo BR-185, 1 file: ô Loại giá điền sẵn sau khi kiểm tra); nút
"Kiểm tra các file" (1 file: vẫn là "Kiểm tra file" như cũ). Từ 2 file: ô số (Số file, Sẵn sàng, Cần chọn, Lỗi); bảng
kết quả 1 dòng / file theo BR-184, sửa trong ô được các cột Tạo, Khách hàng (sổ xuống từ danh mục), Trang tính giá (chỉ
dòng có từ 2 trang), Loại giá; bấm 1 dòng -> bên dưới hiện bảng so sánh và điểm bất thường của file đó; nút "Tạo các phiếu
nháp" (hỏi lại) -> bảng kết quả (Tên file, Kết quả, Số costsheet có nút mở, Lý do) + nút "Tải kết quả (Excel)" (F-21).
Khách mới chưa có trong danh mục: dùng nút "Thêm khách hàng" như tải 1 file rồi chọn ở dòng.

Màn hình 2 – Costsheet (nhóm Sales), từ trên xuống:
1. Tiêu đề: số costsheet, phiên bản, nhãn trạng thái, người lập, người duyệt; ô chọn phiếu đang mở (số costsheet +
   phiên bản).
2. Ô tóm tắt: Đơn giá (đ/m), Giá vốn, Giá bán, GP%, OP% (dưới ngưỡng tô đỏ).
3. Khối Thông tin đơn (form): nhà máy nhuộm, khách hàng (+ nút "Thêm khách hàng"), thị trường, loại đơn, style, hình
   thức bán, giá mộc mua ngoài (khi Vải Nhuộm), ngày giao, ngày tính giá, mã vải, số mét, loại giá, OC, lý do ngoại lệ
   độ co, ghi chú.
4. Các thẻ:
   - Thông số vải;
   - Sợi: bảng sửa trong ô gồm đơn vị giá, giá, sợi cặn, Se, Hồ + lý do; giá thanh lý sợi cặn; (thêm 2026-12-08, BR-160)
     cột "Thuế (%)" sửa trong ô ngay sau "Sợi cặn (%)" và cột "Tiền thuế (đ)" chỉ xem cạnh "Thành tiền (đ)";
   - Ngành Dệt: bảng dòng Se sửa trong ô; lựa chọn hồ, mắc, cone, gia công; bảng chi phí công đoạn và khoản mục;
     (mở rộng 2026-11-23):
     - đầu thẻ là 2 ô "Số mét mộc", "Hệ số số lượng" kèm lý do;
     - bảng dòng Se gồm các cột như Excel: Hướng, Hệ sợi (ô chọn, gợi ý sẵn), Chi số (ô chữ, gợi ý sẵn), Độ săn (ô số,
       gợi ý sẵn), SL yêu cầu (gợi ý sẵn); sales sửa được mọi ô, thêm / xóa dòng;
     - dưới bảng có 1 dòng ghi chú ngắn: "Hệ sợi, chi số, độ săn được gợi ý sẵn, sửa lại được. Ví dụ cách ghi: 75D/2 + CB,
       30/2, 45 + 75D + SP 70." (đổi giao diện 2026-11-23: trước đây liệt kê toàn bộ chi số và độ săn hay dùng);
     - không hiện chi số chuyển đổi;
     - ô chi số cone là ô chữ;
     - bảng chi phí công đoạn thêm cột "Nhân hệ số SL", "Thành tiền sau hệ số (đ)";
   - Nhuộm: lựa chọn và các bảng dòng sửa trong ô, theo HCM hoặc TCDN; ẩn khi Mộc;
   - Giá bán & lợi nhuận;
   - Tham số;
   - Cảnh báo;
   - Lịch sử.
5. Thanh nút (chỉ hiện nút được phép): Tính lại, Lưu nháp, Gửi duyệt, Duyệt, Trả lại, Sao chép, Tạo phiên bản mới, Lưu
   OC, Chốt đơn, Hủy, In nhãn, Xác nhận giá sợi hôm nay, Sửa thông số vải. (sửa 2026-11-23: bỏ nút "Tính lại" — phiếu
   tự tính mỗi khi đổi một ô, UC-16; khi có thay đổi chưa lưu, cạnh nút "Lưu nháp" hiện dòng "Có thay đổi chưa lưu".)
- (sửa 2026-11-23) Thẻ Ngành Dệt: ô "SL cone 1" và "Chi số cone 1" hiện sẵn giá trị gợi ý (BR-87); ô công đoạn ngoài
  quy trình TCDN chỉ liệt kê 28 công đoạn có định mức.
- (sửa 2026-11-26, thay 4 ô cone ở dòng trên) Thẻ Ngành Dệt, mục "Hồ, mắc, cone, gia công": **bảng cone** sửa trong ô,
  cột Chi số cone (ô chữ), SL cone (kg), Gồm sợi (chỉ xem); sales sửa ô, thêm / xóa dòng; dưới bảng 1 dòng ghi chú
  "Cone được gợi ý theo sợi se chung / se riêng, sửa lại được." Bảng chỉ hiện khi phiếu có dòng Se Ngang hoặc đã có
  dòng cone (BR-100 h); không hiện thì không có chữ hay ô cone nào. Cảnh báo "Kiểm tra lại cone…" hiện ở đầu thẻ Ngành
  Dệt như các cảnh báo cone khác. Bảng chi phí công đoạn hiện mỗi cone 1 dòng "Cone 1", "Cone 2"… theo thứ tự bảng cone.
- (thêm 2026-12-04, BR-159) Thẻ Ngành Dệt: khi app coi các sợi ngang là se chung, đầu thẻ hiện 1 dòng nhắc (màu nhắc, không
  chặn) "Sợi ngang …, … được coi là se chung thành 1 sợi 75D/2. Sửa dòng Se / cone nếu không đúng."; trường hợp tên sợi đã
  có "/2" thì dòng nhắc "Kiểm tra se chung…" (BR-159 e), cùng chỗ, cùng màu vàng nhạt như cảnh báo cone (vòng giao diện
  2026-12-04: người dùng chọn "ok" 1a 2a). Không thêm nút hay ô mới; bảng dòng Se và bảng cone như cũ.

Đổi giao diện Màn hình 2 (2026-11-23), thay mục 4 ở trên về thứ tự thẻ và cảnh báo. Thứ tự từ trên xuống:
1. Tiêu đề.
2. Ô tóm tắt.
3. Khối Thông tin đơn.
4. Khung **"Chuỗi nhu cầu"**: bảng chỉ xem, luôn hiện giữa Thông tin đơn và các thẻ, tính ngược từ thành phẩm giao
   khách.
   - Cột: Bước, Số lượng (m), Số lượng (kg), Hao hụt áp dụng, Chi phí (đ), Chi phí/m thành phẩm (đ/m).
   - Dòng:
     1. Thành phẩm giao khách (số lượng đặt);
     2. Thành phẩm nhuộm ra (÷ B/C TP) + dòng chi phí Nhuộm;
     3. Vải mộc (÷ tiêu hao nhuộm, độ co, B/C mộc) + dòng chi phí Dệt;
     4. Sợi (tổng kg sợi; tiêu hao sợi, sợi cặn) + dòng chi phí Sợi (thêm 2026-12-08: có thuế thì ghi chú "trong đó
        thuế <tiền> đ");
     5. dòng Thanh lý B/C (trừ) (sửa 2026-12-08: số mét = số mét B/C bán được theo BR-27; trước đây = mét mộc − mét đặt);
     6. dòng Tổng chi phí / Đơn giá.
   - Hình thức bán **Mộc**: bỏ các dòng Nhuộm (thành phẩm giao = vải mộc bán).
   - Hình thức bán **Vải Nhuộm**: bỏ Dệt và Sợi, thay bằng dòng "Mua mộc ngoài" (giá mộc × số mét mộc).
   - (thêm 2026-11-25) **Gia công dệt**: bỏ các dòng Nhuộm như Mộc; dòng Sợi đổi tên "Sợi khách giao", hiện số kg,
     chi phí 0. **Gia công nhuộm**: bỏ Dệt và Sợi; dòng "Mộc khách giao" hiện số mét mộc, chi phí 0. Cả 2 loại không có
     dòng Thanh lý B/C.
5. Các thẻ theo thứ tự: **Giá bán & lợi nhuận → Thông số vải → Nhuộm → Ngành Dệt → Sợi** → Tham số → Cảnh báo → Lịch
   sử.
   - Nhuộm ẩn khi Mộc; Ngành Dệt và Sợi ẩn khi Vải Nhuộm.
   - (thêm 2026-11-25) Nhuộm ẩn khi Gia công dệt; Ngành Dệt và Sợi ẩn khi Gia công nhuộm. Gia công dệt: thẻ Sợi vẫn
     hiện (để xem số kg sợi khách cần giao), có dòng ghi chú "Gia công dệt: khách giao sợi, không tính tiền sợi", giá
     sợi không bắt buộc, thành tiền 0.
   - (thêm 2026-11-25) Ô "Hình thức bán" có 5 lựa chọn; chọn Gia công dệt / Gia công nhuộm thì Loại đơn tự thành
     "Gia Công" (BR-91). Ô giá mộc mua ngoài chỉ hiện khi Vải Nhuộm. Phiếu gia công: ô giá bán ghi "Giá bán (phí gia
     công)".
   - Nội dung từng thẻ giữ như cũ.
6. **Cảnh báo hiện ngay trong thẻ liên quan**, ở đầu thẻ đó:
   - sợi, giá sợi, tỷ lệ sợi -> thẻ Sợi;
   - Se, chi số, độ săn, spandex, hồ, mắc, cone, định mức dệt -> thẻ Ngành Dệt;
   - nhuộm, liên hệ TCDN -> thẻ Nhuộm;
   - GP / OP, F&I -> thẻ Giá bán & lợi nhuận;
   - độ co, thông số vải -> thẻ Thông số vải.
   - Thẻ Cảnh báo vẫn giữ để xem tất cả một chỗ.
   - Tên thẻ có cảnh báo hiện thêm số cảnh báo, ví dụ "Sợi (2)".
7. Thanh nút: giữ nguyên.

Đổi giao diện Màn hình 2 (2026-11-27), thay mục 3, 4, 5 của đổi giao diện 2026-11-23 (cho dễ thấy chỗ nhập). Thứ tự
từ trên xuống:
1. Tiêu đề, ô tóm tắt: giữ nguyên.
2. **Dòng hướng dẫn** (chỉ khi phiếu còn sửa được): "① Điền Thông tin đơn → ② Nhập ở các thẻ ✏️ → ③ Xem Giá bán & lợi
   nhuận → ④ Lưu nháp / Gửi duyệt".
3. **Khối Thông tin đơn**, dải tiêu đề nền xanh + nhãn "Nhập liệu":
   - hiện sẵn các ô chính: Nhà máy nhuộm, Khách hàng (+ "Thêm khách hàng"), Mã vải, Số lượng đặt (m), Hình thức bán,
     Loại giá, Giá mộc mua ngoài (chỉ khi Vải Nhuộm);
   - mục thu gọn **"Thông tin thêm"** (bấm mới mở): Thị trường, Loại đơn hàng, Style, Ngày giao hàng, Ngày tính giá,
     Số OC, Lý do ngoại lệ độ co, Lý do độ co thấp / bằng 0, Ghi chú;
   - phiếu "Độ co thấp" chưa có lý do: mục "Thông tin thêm" tự mở, tiêu đề ghi thêm "Độ co thấp – cần lý do".
4. **Bỏ khung Chuỗi nhu cầu giữa trang**; Chuỗi nhu cầu thành 1 thẻ riêng (nội dung như cũ, chỉ xem).
5. Các thẻ theo thứ tự: **✏️ Giá bán & lợi nhuận → Chuỗi nhu cầu → Thông số vải → ✏️ Nhuộm → ✏️ Ngành Dệt → ✏️ Sợi
   → ✏️ Tham số → Cảnh báo → Lịch sử**. Thẻ ẩn theo hình thức bán như cũ; số cảnh báo vẫn hiện trong ngoặc.
6. Khung / bảng sửa được: dải tiêu đề nền xanh + nhãn "Nhập liệu". Khung / bảng chỉ xem (Chuỗi nhu cầu, Thông số vải
   nguồn Peace / WFX, bảng kết quả, bảng chi phí): dải xám + nhãn "Chỉ xem". Ứng dụng chỉ tô màu dải tiêu đề, không tô
   cả nền khung.
7. Phiếu chỉ xem (đã gửi duyệt, đã duyệt, đã hủy…): không hiện dòng hướng dẫn, dấu ✏️ và nhãn "Nhập liệu".
8. Khung "Tạo costsheet mới" và thanh nút: giữ nguyên.
9. (thêm 2026-11-27, sau khi dùng thử) Bảng nhập nhiều dòng (Bảng sợi, Dòng Se, Bảng cone, các bảng Nhuộm, Chi phí vào
   giá vốn, Tham số): nhập liền một mạch không phải chờ; dưới mỗi bảng có nút **"Áp dụng & tính"** để tính lại phiếu.
   Ô lẻ vẫn tự tính khi đổi. Lưu nháp / Gửi duyệt luôn lấy cả số đang nhập trong bảng.

Màn hình 3 – Việc chờ tôi (nhóm Sales):
- các bảng chỉ xem theo nhóm: Chờ tôi duyệt, Bị trả lại, Đã duyệt chưa có OC, Giá sợi hết hiệu lực, (SO) Tỷ giá tháng
  này, Mã vải thiếu sợi;
- chọn 1 dòng + "Mở".
- (sửa 2026-11-27) Bảng **Chờ tôi duyệt** và **Phiếu gia công chờ tôi duyệt**: tick nhiều dòng, nút "Duyệt các phiếu đã
  chọn" (hộp xác nhận liệt kê riêng phiếu có "Cần chú ý"); costsheet tick 1 dòng thì có ô "Lý do trả lại" + nút "Trả
  lại" ngay dưới bảng; nút "Mở" giữ nguyên. Cột như mục Screen 3. Không có khung xem nhanh (muốn xem kỹ thì bấm "Mở").
- (sửa 2026-12-24, BR-218..BR-221) Cả 2 bảng chờ duyệt, từ trên xuống: hàng 4 ô lọc (Sales, Team, Số OC, Tên vải; bảng gia
  công ghi "Tên hàng"); bảng; hàng ô số của nhóm đang tick; hàng nút như cũ.
  - Bảng "Chờ tôi duyệt" thêm cột "Số OC" sau "Khách hàng"; bảng gia công thêm cột "Team", "Số OC", "Tên hàng".
  - Ô số costsheet, 2 hàng: "Số phiếu", "Tổng số mét", "GP%", "OP%"; "Avg FOB (USD/m)", "Avg COGS (USD/m)",
    "Avg GP (USD/m)", "Avg OP (USD/m)". Ô số phiếu gia công: "Số phiếu", "Tổng số mét", "GP%", "Avg doanh thu (USD/m)",
    "Avg GP (USD/m)".
  - Cửa sổ "⚠️ Có phiếu GP dưới ngưỡng" (cả ở Màn hình 2 và Màn hình 8 khi bấm "Duyệt"): câu "<k> trong <n> phiếu có GP dưới
    ngưỡng."; bảng Số phiếu, Khách hàng, Mã vải / Tên hàng, Sales, Giá bán (USD/m), GP%, Ngưỡng GP%, OP% (phiếu gia công:
    không có OP%, cột giá là doanh thu trung bình USD/m); các ghi chú "Cần chú ý" như trước; ô "Lý do (không bắt buộc)"; nút
    "Xác nhận duyệt" / "Không".
  - Màn hình 2 và Màn hình 8: phiếu đã duyệt có ghi nhận thì hiện dòng của BR-221 ở đầu phiếu.

Màn hình 4 – Dữ liệu mã vải (nhóm Phòng SO), 2 thẻ:
- **Tải Peace/WFX**: ô chọn 1-4 file; "Kiểm tra"; ô tổng hợp (mới / thay đổi / không đổi / thiếu sợi / lỗi); bảng kết
  quả có công tắc "Chỉ hiện mã mới / thay đổi / lỗi"; "Lưu N mã"; 5 lần cập nhật gần nhất.
- **Tra cứu & nhập tay**: bộ lọc (từ khóa, nguồn, chỉ mã thiếu sợi); bảng chọn 1 dòng; chi tiết thông số + sợi; nút
  "Thêm mã vải", "Sửa", "In nhãn" (1-4 mã + REMARK).

Màn hình 5 – Định mức và tham số (nhóm Phòng SO), 4 thẻ:
- **Bộ định mức**: danh sách bộ; xem từng bảng của bộ chọn (mở rộng 2026-11-23: danh sách "Bảng" có thêm "Spandex cộng
  thêm"); (sửa 2026-11-23: bỏ ô chọn "Bảng"; các bảng của bộ chọn chia thành 4 thẻ con, mỗi bảng hiện thẳng với tiêu đề:
  **Dệt** (Đơn giá theo phút, Tham số Se, Tham số Mắc / Kiểm, Định mức Hồ, Định mức Dệt, Chi số, Spandex cộng thêm),
  **Nhuộm HCM** (tiêu chuẩn, công đoạn đặc biệt, tính năng đặc biệt), **Nhuộm TCDN** (quy trình, hóa chất CPB /
  Tenter), **Danh mục chọn**); "Tải file mẫu"; tải lên + ngày hiệu lực + ghi chú ->
  kiểm tra -> "Lưu bộ định mức".
- **Tham số chung**: danh sách bộ; form điền sẵn bộ mới nhất; "Lưu bộ tham số mới". (sửa 2026-11-25:
  - chọn 1 bộ để xem (mặc định bộ mới nhất);
  - nội dung chia 5 thẻ con theo ngành: **Sợi / Dệt / Nhuộm HCM / Nhuộm TCDN / Giá bán & chung**;
  - mỗi thẻ có các ô tham số rời của ngành đó và bảng của ngành (bảng discount sản lượng ở Dệt, Nhuộm HCM, Nhuộm TCDN;
    bảng % B/C ở Giá bán & chung) — bảng sửa trong ô như Excel, thêm / xóa dòng được;
  - SO chọn ngày hiệu lực rồi bấm "Lưu bộ tham số mới" (lưu cả 5 thẻ một lần, kiểm tra BR-65, BR-88);
  - người không có SO chỉ xem.)
- **Hệ số theo mã hàng**: bảng chọn dòng; "Thêm", "Sửa", "Ngừng dùng".
- **Hệ số theo khách hàng** (thêm 2026-12-25): thẻ riêng cạnh "Hệ số theo mã hàng", cùng kiểu bảng chọn dòng và 3 nút; Màn hình 2, thẻ Dệt: dòng báo xanh của BR-224.
- **Ngày lễ**: bảng; "Thêm", "Xóa".

Màn hình 6 – Tỷ giá (nhóm Phòng SO): form Tháng / Năm / Tỷ giá + "Lưu tỷ giá"; bảng các tháng (mới nhất trên cùng).

Màn hình 7 – Khách hàng (nhóm Phòng SO): tìm kiếm; bảng chọn dòng (Mã KH, Tên, Team, Người tạo, Ngày tạo, Đang dùng);
"Tải danh sách khách hàng" (xem trước rồi lưu); "Sửa".

Nhóm menu bên trái:
- **Sales**: Màn hình 1, 2, 3.
- **Phòng SO**: Màn hình 4, 5, 6, 7.

Quyền màn hình và vai trò do quản trị viên cấp (giống ứng dụng Tính giá sợi):

| Nhóm người dùng | Vai trò cần cấp | Màn hình |
|---|---|---|
| Sales | SALES + FS1 hoặc FS2 | 1, 2, 3, 4 (chỉ tra cứu + in nhãn), 5 (chỉ xem) |
| Trưởng team | TRUONG_TEAM + FS1 hoặc FS2 | 1, 2, 3, 4 (chỉ tra cứu + in nhãn), 5 (chỉ xem) |
| Trưởng đơn vị | TRUONG_DON_VI | 1, 2, 3, 4 (chỉ tra cứu + in nhãn), 5 (chỉ xem) |
| SO | SO | 1, 2 (chỉ xem), 3, 4, 5, 6, 7 |
| PD | PD | 3, 4 |

Process reference (2026-11-30, UC-54 / UC-55): ngay dưới dòng "Quy trình chuẩn" (chỉ TCDN) chữ đậm "Process reference:"
kèm quy trình tiếng Anh như file ngành, dòng xám "(OC …, ngày …, n lần)"; nhiều quy trình thì danh sách, mới nhất trước; nút
phụ "Lấy công đoạn từ Process reference" (biểu tượng thêm danh sách) khi phiếu sửa được và đã chọn nguyên liệu; thông báo
xanh sau khi thêm, thông báo xanh dương khi không có gì để thêm. Màn hình 5 có thẻ "Quy trình ngành" (bảng các lần tải, ô
tải file, "Kiểm tra", 4 ô số, 20 dòng đầu, "Lưu quy trình ngành").

Dòng "Quy trình chuẩn" (2026-11-30, BR-105): chữ đậm "Quy trình chuẩn:" kèm chuỗi công đoạn, một dòng ngay dưới các ô
chọn Nguyên liệu nhuộm / Cấp màu ở thẻ Nhuộm (Màn hình 2) và mục Chi tiết dòng (Màn hình 8); HCM hiện "—"; TCDN chưa chọn
nguyên liệu thì không hiện.

Nút "Rút lại" (2026-11-30, UC-49 / UC-50): nút phụ biểu tượng ↩ đứng đầu thanh nút khi phiếu Chờ duyệt (chỉ chủ phiếu /
SO thấy) ở Màn hình 2 và Màn hình 8; hộp xác nhận "Rút lại costsheet" / "Rút lại phiếu gia công" với câu "Rút … về Nháp để
sửa?", Màn hình 2 có ô "Lý do rút lại (không bắt buộc)", nút "Rút lại" / "Không"; rút xong phiếu mở lại ở Nháp với thông
báo xanh.

Duyệt giá ngành (2026-12-02, người dùng "ok" toàn bộ đề xuất): nhóm menu "Ngành" có 2 mục riêng "Duyệt giá ngành" và
"Yêu cầu Sales". Màn hình 9: ô chọn ngành (khi có cả 2), 3 ô số (Chờ kiểm, Từ chối, Yêu cầu Sales đã hoàn thiện), ô Số OC +
"Tìm", bộ lọc thu gọn; thẻ "Chờ kiểm" / "Đã kiểm" là bảng chỉ xem, chọn 1 dòng thì hiện khung chi tiết bên dưới (trái: Sales
nhập; phải: quy trình thật của OC; Thiếu đỏ, Dư vàng) với nút Duyệt (không hỏi lại), ô lý do + Từ chối (hỏi lại), Yêu cầu
Sales nhập OC, Mở phiếu; thẻ "Từ file OC": tải file -> Kiểm tra -> Lưu file OC, bảng ghép được có cột tick "Từ chối" + "Lý
do từ chối" và nút "Duyệt tất cả các dòng còn lại" (hỏi lại), bảng chưa ghép được có cột "Sales nhận" (chọn) + tick "Gửi" và
nút "Gửi yêu cầu Sales"; nút "Xuất Excel" cuối trang. Không có biểu đồ.

Báo cáo doanh thu ngành (2026-12-02, người dùng "ok" toàn bộ đề xuất): mục "Báo cáo doanh thu" trong nhóm "Ngành". Đầu trang:
ngành (khi có nhiều), Tháng, Năm (mặc định tháng trước), dòng trạng thái tháng; khung "Tải file sản lượng" với "Tải file
mẫu", "Kiểm tra" (xem trước, chưa lưu), "Lưu báo cáo" (hỏi lại khi thay báo cáo Nháp đã có); 5 ô tổng (Sản lượng, DT hàng
công ty, DT nhận gia công, Chênh lệch GC, Tổng doanh thu) ghi VND, USD xem khi rê chuột; bảng nhỏ tổng 8 khoản; thẻ "Chi
tiết" (đủ các cột như file, kéo ngang; lọc loại hàng / khách hàng / nguồn đơn giá) và "OC chưa có đơn giá" (tick + Sales
nhận + "Gửi yêu cầu Sales", ngành Nhuộm); "Xuất Excel", "Chốt tháng" (hỏi lại); bảng "Các tháng đã lưu".
(mở rộng 2026-12-22 (d), báo cáo Dệt HCM, người dùng "ok" toàn bộ đề xuất): (1a) 2 ô tổng cạnh nhau "Sản lượng dệt (m)" và
"Sản lượng GC công đoạn (kg)" thay ô Sản lượng; (2a) dòng NGC se nằm cuối bảng chi tiết, tô nền xanh nhạt; (3a) thêm ô
lọc "Loại hàng" (Hàng CTY / Hàng NGC / NGC se), giữ "Chỉ dòng lệch", "Ngành kiểm"; (4a) quy trình app tự ghi có thêm
"(theo phiếu)" phía sau. Bảng chi tiết báo cáo Dệt: cột ĐVT sau Sản lượng, Giá nhận GC sau Chênh lệch GC; ẩn Nhuộm?,
Nguyên liệu, Cấp màu, GC?. Báo cáo Nhuộm giữ nguyên.

Email (2026-12-03, người dùng "ok" toàn bộ đề xuất): nhóm menu "Phòng SO" thêm 2 mục.
- Màn hình 16 "Email người nhận" (📧, 1a): 3 ô số (Người dùng, Đã có email, Chưa có email); bảng Họ tên, Tài khoản, Vai trò,
  Email ("— chưa có —"), Người sửa, Ngày sửa; chọn 1 dòng thì hiện ô "Email của …" với nút "Lưu email" và "Xoá email" (hỏi
  lại); mục thu gọn "Chưa có email (n)" liệt kê người còn thiếu.
- Màn hình 17 "Lịch sử email" (🗂️, 2a): Từ ngày (mặc định 7 ngày trước), Đến ngày, Loại email, Trạng thái, ô Tìm; 3 ô số
  (Đã gửi, Không gửi được, Không có người nhận); khi có email chưa gửi được thì dải đỏ báo số email; bảng có cột Trạng thái
  🟢 / 🔴 / ⚪, Lý do, Bỏ qua, Người gửi, Gửi từ, Gửi lại; chọn 1 dòng thì hiện lời nhắn và nút "Gửi lại" (hỏi lại, 5).
- Màn hình 3 (3a): cuối trang luôn có khung thu gọn "Email của tôi: …" (ô Email công ty, các ô tick loại email muốn nhận,
  ô tick "Nhận bản sao khi tôi gửi duyệt" (thêm 2026-12-14, BR-191), nút "Lưu").
- Nút "Gửi email" (4a): ở Màn hình 8 (phiếu gia công, kèm F-09) và khung "Báo giá cho Sales" của Màn hình 13 (kèm F-18);
  cửa sổ có Người nhận trong ứng dụng, Email khác, CC, Lời nhắn (tối đa 1.000 ký tự), nút "Gửi email" gửi ngay không hỏi
  lại, nút "Đóng". Sau mỗi thao tác có gửi email, thông báo xanh ghi thêm "Đã gửi email tới …" hoặc dòng vàng khi chưa gửi
  được.

Người nhận báo cáo doanh thu (2026-12-28, người dùng "Đồng ý" mẫu cửa sổ): Màn hình 11 mở cửa sổ người nhận trước khi Lưu,
Tính lại, Chốt tháng (2 nút "Chỉ gửi cho tôi", "Chọn lại tất cả"; bảng có ô tick Gửi; người không nhận được ghi 1 dòng dưới
bảng kèm lý do; 3 nút dưới cùng). Màn hình 16 có khung "Người nhận báo cáo doanh thu" dưới mục "Chưa có email".

(mở rộng 2026-12-08, thanh lý B/C + thuế sợi, người dùng chọn 5a = vòng giao diện):
- Màn hình 2 thẻ Sợi: cột "Thuế (%)" sửa trong ô, ngay sau "Sợi cặn (%)" (0–99,99, 2 số lẻ, trống = 0); cột "Tiền thuế
  (đ)" chỉ xem, ngay trước "Thành tiền (đ)". Không thêm nút.
- Chuỗi nhu cầu: dòng "Chi phí Sợi" có ghi chú "trong đó thuế <tiền> đ" khi tổng thuế > 0; dòng "Thanh lý B/C (trừ)" cột
  số mét = số mét B/C bán được.

(mở rộng 2026-12-08 (b), việc 4–7, người dùng "ok" toàn bộ đề xuất; không có vòng giao diện riêng):
- Ô "Khách hàng" trên khung tải: ô chọn có tìm kiếm, đặt ngay dưới thông tin đọc được, cạnh nút "Thêm khách hàng".
- Cột "Mở" ở bảng Màn hình 9: cột đầu tiên, ô tick "Mở" (tick = mở phiếu ngay).
- Khung duyệt ngành: khung viền đầu trang, tiêu đề "🔎 Duyệt giá ngành <ngành>", hàng nút Duyệt (chính) / Từ chối /
  Quay lại danh sách duyệt.
- Nút "Không duyệt": ngay sau nút "Duyệt" trên hàng nút của phiếu gia công, mở hộp thoại có ô lý do.
- Khung tải phiếu gia công: giống khung tải costsheet của Màn hình 1 (khung gập "⬆️ Tải phiếu gia công từ Excel").

(mở rộng 2026-12-09, OC / báo cáo / dấu * / giá mộc, người dùng "ok" toàn bộ đề xuất 1a..5a):
- Màn hình 2 khối Thông tin đơn: hàng ô chính thứ 2 = Hình thức bán, Loại giá, Giá mộc mua ngoài (nút VND|USD ngay trên
  ô như ô Giá bán; dòng nhỏ "≈ <số> VND/m" dưới ô khi USD; mờ + "Chỉ dùng khi Vải Nhuộm" khi hình thức bán khác). Dòng
  nhắc OC đã chốt ở phiếu khác (BR-170 c): dải vàng ở đầu phiếu. Dòng "Ô có dấu * là bắt buộc." góc phải tiêu đề khung.
- Nút "Lưu OC": hỏi lại chỉ khi phiếu Đã duyệt (chốt đơn); trạng thái khác lưu ngay. Không còn nút "Chốt đơn".
- Màn hình 1: ô bật/tắt "OC trùng" cạnh "Chỉ dưới ngưỡng GP/OP"; thêm ô số liệu "OC trùng: <n>"; cột "Giá mộc mua ngoài
  (VND/m)" sau "Hình thức bán".
- Màn hình 11 thẻ "OC chưa có đơn giá": dải vàng nhắc BR-173 đầu trang; nút "Tính lại báo cáo" cạnh "Lưu báo cáo"; bảng
  cột: tick | Số OC | Mặt hàng | Khách hàng | Sản lượng (m) | Lý do | Sales nhận (ô chọn sửa trong bảng) | Trạng thái
  yêu cầu; nút "Gửi yêu cầu Sales (<n>)" dưới bảng.
- (thêm 2026-12-21) Màn hình 11 bảng chi tiết: cột Duyệt | Từ chối | Lý do đứng đầu bảng (như bảng kiểm Màn hình 9), sau
  đó Ngành kiểm | Trạng thái phiếu | Chỗ lệch | các cột cũ; Nhuộm? sau Quy trình, GC? sau Chênh lệch. Nút "Lưu kết quả
  kiểm (<n>)" dưới bảng. Màn hình 6: khung tỷ giá năm dưới khung tỷ giá tháng.
- (thêm 2026-12-21) Màn hình 11: ô Loại (Thực tế / Kế hoạch) cạnh ô Tháng; bản kế hoạch chọn ở ô thứ ba. Dưới bảng chi
  tiết: bảng "OC chưa có đơn giá – gửi Sales" cột tick | Số OC | Mặt hàng | Khách hàng | Sản lượng | Lý do | Loại yêu cầu
  | Sales nhận | Trạng thái yêu cầu, nút "Gửi yêu cầu Sales (<n>)". Các thẻ: Báo cáo | OC chưa có đơn giá | So sánh.
- Thiếu ô bắt buộc khi bấm Lưu / Tạo / Gửi: khung đỏ "Chưa nhập đủ: …" ngay trên hàng nút, kèm chữ đỏ "Chưa nhập" dưới
  từng ô lẻ còn thiếu.

### Screen 1: Danh sách costsheet (landing page)
- **Purpose:** xem, lọc mọi costsheet được phép xem (UC-27); tạo mới; xuất Excel.
- **Bộ lọc:**
  - Từ khóa (text: số costsheet / mã vải / OC / style);
  - Trạng thái (chọn nhiều, mặc định tất cả trừ Đã thay thế);
  - Team (FS1 / FS2 / Dệt / SO; thêm "Dệt" 2026-12-14, BR-188), Sales, Khách hàng, Nhà máy nhuộm, Loại đơn, Loại giá;
  - Ngày tính giá từ - đến (mặc định 90 ngày gần nhất);
  - "Chỉ phiên bản mới nhất" (bật);
  - "Chỉ dưới ngưỡng GP/OP" (tắt).
- **Số liệu tổng hợp:** số phiếu; Chờ duyệt; Đã duyệt; Đã chốt đơn; Dưới ngưỡng GP/OP; Độ co thấp / bằng 0.
- **Bảng** (sắp xếp mặc định Ngày tính giá giảm dần). Cột:
  - Số costsheet, Phiên bản, Trạng thái;
  - Ngày tính giá, Sales, Team, Khách hàng, Thị trường, Loại đơn, OC, Mã vải, Hình thức bán, Nhà máy nhuộm, Loại giá;
  - Số mét;
  - Giá bán (VND/m), Giá bán (USD/m), Giá vốn (VND/m), F&I (VND/m), GP%, OP%;
  - Cảnh báo (GP/OP thấp, độ co thấp);
  - Người duyệt, Ngày duyệt.
  - Trống: "Chưa có costsheet nào phù hợp bộ lọc."
- **Actions:**
  - "Tạo costsheet" -> Màn hình 2 (UC-15);
  - "Tải costsheet từ Excel" (thêm 2026-12-02) -> khung tải: chọn file F-15 (1 file), chọn Loại giá, "Kiểm tra file"
    (UC-69) -> hiện thông tin đọc được + bảng so sánh, hoặc danh sách lỗi; không lỗi thì nút "Tạo phiếu nháp" (UC-70) mở
    Màn hình 2 của phiếu mới;
  - chọn 1 dòng + "Mở" -> Màn hình 2 (UC-29);
  - "Xuất Excel" -> UC-28.

- **Sửa 2026-12-08 (BR-161):** khung "Tải costsheet từ Excel": file trống khách hàng hoặc tên không dùng được -> sau
  "Kiểm tra file" hiện thêm ô "Khách hàng" (chọn từ danh mục) và nút "Thêm khách hàng"; "Tạo phiếu nháp" chỉ bấm được khi
  đã chọn khách.
- **Sửa 2026-12-09:** bộ lọc thêm ô "OC trùng" (BR-176); bảng và F-08 thêm cột "Giá mộc mua ngoài (VND/m)" sau Hình thức
  bán (BR-175); khung "Tạo costsheet mới" có dấu * đỏ ở ô bắt buộc (BR-174), ô giá mộc kèm VND / USD và ô OC kiểm
  BR-169.

- **Sửa 2026-12-30 (UC-115, BR-234..BR-236):** khung "Tải costsheet từ Excel", dưới bảng lỗi (1 file hoặc chi tiết 1 file khi tải nhiều file):
  - bảng "Tên sợi nghi là một": ô tích, Hướng, Tên trong file (dòng), Tên ở mã vải, Nguồn, Trạng thái;
  - nút "Gửi SO xác nhận" (Sales) hoặc "Cùng một sợi" (SO);
  - bảng lỗi ghi rõ đang so với nguồn nào: "So với Peace (khớp nhiều sợi nhất)."

- **Sửa 2026-12-30 (BR-242, BR-244):**
  - Tải 1 file: có lỗi sửa được thì hiện "Sẽ cần điều chỉnh trên phiếu (<n> mục)" và nút "Tạo phiếu nháp" vẫn bấm được; thiếu thị trường, loại
    đơn, hình thức bán, số lượng thì hiện ô để chọn ngay, giống ô Khách hàng.
  - Tải nhiều file: ô số (Số file, Sẵn sàng, Cần điều chỉnh, Cần chọn, Không tạo được); cột Trạng thái theo BR-244; chọn 1 dòng để xem các mục.
    Bảng kết quả và F-21 thêm cột "Cần điều chỉnh" (số mục).
  - Danh sách costsheet: cột "Cần điều chỉnh" (🟡 <n> mục, trống khi hết) và ô lọc "Còn mục cần điều chỉnh".

### Screen 2: Costsheet
- **Purpose:** lập, tính, xem, duyệt 1 costsheet (UC-15..UC-26, UC-29).
- **Khối A – Thông tin đơn:** các trường 4.11, OC, loại giá, trạng thái, số costsheet, phiên bản, người lập, người
  duyệt, lý do trả lại / hủy.
- **Khối B – Thông số vải:**
  - tên vải, nguồn dữ liệu, khổ, mật độ dọc / ngang, g/m, g/m2 (mộc và TP);
  - m/kg; độ co; độ co mắc;
  - chỉ đọc khi nguồn Peace / WFX; sửa được khi nguồn "Nhập tay" (nút "Sửa thông số vải", UC-14), ô đã sửa tô màu;
  - nút "In nhãn".
- **Khối C – Sợi:**
  - bảng dòng sợi dọc / ngang: tên sợi, T/M, tỷ lệ, đơn vị giá, giá, ngày nhập giá, sợi cặn, Se, Hồ (lý do gợi ý),
    tiêu hao, lượng sợi kg, thành tiền;
  - giá thanh lý sợi cặn;
  - tổng tỷ lệ, tổng chi phí sợi;
  - nút "Xác nhận giá sợi hôm nay".
- **Khối D – Ngành Dệt:**
  - dòng Se (4.13), sản lượng Se ước tính và chênh lệch;
  - từ 2026-11-23: các cột như file Excel: Hướng, Hệ sợi (gợi ý sẵn, chọn lại được), Chi số (gợi ý sẵn, gõ lại được),
    Độ săn (gợi ý sẵn, gõ lại được), SL yêu cầu (gợi ý sẵn); không hiện chi số chuyển đổi; dòng gợi ý theo BR-86; dòng
    lỗi BR-81 / BR-82 / BR-84 hiện thông báo ở thẻ Cảnh báo;
  - từ 2026-11-23: đầu thẻ hiện ô "Số mét mộc", "Hệ số số lượng" kèm lý do (ví dụ "Thí Nghiệm -> 2", "7.500 m -> 1,025",
    "Vải Nhuộm -> không áp dụng"); bảng công đoạn thêm cột "Nhân hệ số SL" (✓ cho Mắc Hồ, Mắc phân băng, Cone, Dệt, Kiểm
    theo BR-23) và "Thành tiền sau hệ số (đ)"; cột "Hệ số mã hàng" (BR-24) giữ nguyên;
  - nguyên liệu hồ, nhóm tổng canh, Mắc phân băng, cone (chi số gõ tự do, từ 2026-11-23), gia công;
  - bảng công đoạn: SL, định mức, thành tiền; hệ số số lượng;
  - bảng khoản mục đ/m (Se, Dệt);
  - tổng chi phí ngành Dệt, đơn giá CM.
- **Khối E – Nhuộm:** theo nhà máy nhuộm, nội dung 4.15 (HCM) hoặc 4.16 (TCDN):
  - các dòng, định mức, hệ số, tiêu hao;
  - chi phí/kg, chi phí/m;
  - tổng chi phí nhuộm.
  - dòng chữ "Quy trình chuẩn: …" ngay dưới các ô chọn Nguyên liệu nhuộm / Cấp màu (BR-105, thêm 2026-11-30).
  - ngay dưới đó (TCDN): "Process reference: …" (BR-107, chữ tiếng Anh như file ngành, mỗi quy trình một dòng kèm "(OC …,
    ngày …, <n> lần)"), và nút "Lấy công đoạn từ Process reference" khi phiếu sửa được (UC-55) (thêm 2026-11-30).
  - Hình thức bán = Mộc: khối này ẩn. (sửa 2026-11-25: Gia công dệt cũng ẩn.)
- **Khối F – Giá bán và lợi nhuận:**
  - đơn vị và giá bán; chi phí vào giá vốn;
  - commission, F&I (ẩn / hiện theo BR-29), lãi vay;
  - bảng VND / USD: Giá bán, Giá vốn, GP, GP%, S&A, Commission, F&I, Lãi vay, OP, OP%, Giá có VAT;
  - ngưỡng GP / OP.
- **Khối G – Tham số:** bảng tham số 4.6 (mặc định / đang dùng; ô đã sửa tô màu). (sửa 2026-11-25: chia nhóm theo ngành
  Sợi / Dệt / Nhuộm HCM / Nhuộm TCDN / Giá bán & chung; ở mỗi ngành có dòng "Hệ số discount đang áp dụng" kèm lý do (ví
  dụ "Đại trà 5.000 ≤ SL < 10.000 m mộc"), sales sửa được (BR-46); % B/C hiện theo hình thức bán của phiếu.)
- **Khối H – Cảnh báo** (BR-80) và **Lịch sử / phiên bản** (4.19).
- **Ô tô màu cho người duyệt:** tham số đã sửa, thông số vải đã sửa, độ co ≤ 5% / ngoại lệ, GP / OP dưới ngưỡng, giá
  chi phí phát sinh đã sửa.
- **Actions:**
  - Theo trạng thái và vai trò; nút không được phép thì ẩn.
  - "Lưu nháp" (UC-17), "Gửi duyệt" (UC-20); UC-16 tự chạy khi đổi ô (sửa 2026-11-23: bỏ nút "Tính lại"). (sửa
    2026-11-27: các bảng nhập nhiều dòng – Bảng sợi, Dòng Se, Bảng cone, các bảng Nhuộm, Chi phí vào giá vốn, Tham số –
    nhập liền không tính sau mỗi ô; nút "Áp dụng & tính" dưới mỗi bảng chạy UC-16; Lưu nháp / Gửi duyệt luôn lấy số
    đang nhập trong bảng. Ô lẻ vẫn tự tính.)
  - "Thêm khách hàng" (UC-18), "Sao chép" (UC-19), "Sửa thông số vải" (UC-14).
  - "Duyệt" (UC-21), "Trả lại" (UC-22).
  - "Rút lại" (UC-49, thêm 2026-11-30): chỉ hiện với chủ phiếu / SO khi phiếu Chờ duyệt; hộp xác nhận có ô "Lý do rút
    lại" (không bắt buộc).
  - "Tạo phiên bản mới" (UC-23), "Lưu OC" (UC-24; sửa 2026-12-09: bỏ nút "Chốt đơn", phiếu Đã duyệt bấm "Lưu OC" là
    chốt đơn, BR-170).
  - "Hủy" (UC-25), "In nhãn" (UC-26).
  - "Xác nhận giá sợi hôm nay" (UC-16 với BR-44).
- **Sau mỗi thao tác:** hiện thông báo của UC; lỗi hiện thành danh sách, mỗi lỗi 1 dòng.
- **Sắp xếp (sửa 2026-11-27):** khối Thông tin đơn chỉ hiện sẵn ô chính, các ô khác ở mục "Thông tin thêm"; Chuỗi nhu
  cầu thành thẻ riêng sau Giá bán & lợi nhuận; thẻ có ô nhập mang dấu ✏️; khung nhập có dải tiêu đề xanh "Nhập liệu",
  khung chỉ xem dải xám "Chỉ xem"; dòng hướng dẫn 4 bước ở đầu phiếu còn sửa được (chi tiết ở Giao diện đã chốt).

- **Thêm 2026-12-02 (tải từ Excel):** phiếu tạo từ file F-15 có thêm phần "So sánh với file Excel" (UC-71) ở thẻ
  "Giá bán & lợi nhuận", dưới phần giá: tên file, người tải, ngày tải, bảng 4.31a (dòng lệch quá 1% tô màu) và bảng
  điểm bất thường 4.31b. Phiếu tạo tay không có phần này.
- **Thêm 2026-12-14 (BR-189):** phiếu team Dệt: ô trạng thái ngành Dệt ghi "Không cần (team Dệt)"; khung duyệt ngành Dệt
  không hiện. Ngành Nhuộm vẫn có khung duyệt như cũ.
- **Thêm 2026-12-08 (BR-163, UC-100):** người của ngành mở phiếu đang chờ ngành mình kiểm -> khung "Duyệt giá ngành
  <ngành>" ngay dưới đầu trang (trên các thẻ): chỗ lệch, ô "Lý do", nút "Duyệt", "Từ chối", "Quay lại danh sách duyệt"
  (khi mở từ Màn hình 9).
- **Sửa 2026-12-09:** dấu * đỏ ở ô / cột bắt buộc và dòng "Ô có dấu * là bắt buộc." (BR-174); ô "Giá mộc mua ngoài"
  luôn ở hàng ô chính kèm VND / USD (BR-175); phiếu Đã duyệt có OC bị chốt ở costsheet khác -> dòng nhắc vàng ở đầu
  phiếu (BR-170 c).
- **Sửa 2026-12-30 (nguồn mã vải, BR-231..BR-233, UC-114):**
  - Khung "Tạo costsheet mới": cạnh ô Mã vải có ô **"Nguồn mã vải"** (WFX / Peace), để sẵn WFX.
  - Trên phiếu, cạnh Mã vải: nhãn nguồn đang dùng (**WFX** xanh, **Peace** cam, **Nhập tay** xám) và nút "Đổi sang Peace" /
    "Đổi sang WFX" (chỉ khi phiếu sửa được và mã có cả hai nguồn).
  - Dùng khác WFX thì có dải vàng ngay dưới Mã vải ghi lý do (BR-231, BR-234). Người duyệt và ngành cũng thấy nhãn và dải này.
  - Cửa sổ "Đổi nguồn mã vải": bảng thông số (Thông số, WFX, Peace; dòng khác nhau có dấu 🟡 ở cột Lệch), bảng sợi hai nguồn, dòng "Độ co /
    Giá vốn / GP%: trước -> sau", danh sách sợi chưa có giá, nút "Xác nhận đổi nguồn", "Không".

- **Sửa 2026-12-30 (BR-241..BR-243, UC-119):**
  - Khung **"Cần điều chỉnh (<n>)"** ở đầu phiếu: Loại, Ô trong file, Trong file ghi, Giá trong file, Việc cần làm; nút "Dùng giá này cho sợi…",
    "Bỏ". Còn mục thì giá vốn, giá bán, GP% có chữ "Tạm tính", nút "Gửi duyệt" mờ kèm lý do.
  - Ô Nguồn mã vải chỉ xem khi mã có nguồn chuẩn (ghi "Nguồn chuẩn"). Mã Chưa chốt: dải vàng với giá theo cả hai nguồn, người duyệt cũng thấy.
  - Phiếu nháp dùng khác nguồn chuẩn: dải vàng và nút "Cập nhật theo nguồn chuẩn".

### Screen 3: Việc chờ tôi
- **Purpose:** UC-30.
- **Bảng theo nhóm:**
  - Chờ tôi duyệt;
  - Bị trả lại;
  - Đã duyệt chưa có OC;
  - Giá sợi hết hiệu lực;
  - SO: tỷ giá tháng này, mã vải thiếu sợi.
- **Cột:** Số costsheet, Phiên bản, Khách hàng, Mã vải, Sales, Ngày tính giá, GP%, OP%, Lý do.
- **Trống:** "Không có việc nào đang chờ bạn."
- **Actions:** chọn dòng + "Mở" -> Màn hình 2.
- **Bảng "Chờ tôi duyệt" (sửa 2026-11-27, UC-47; các nhóm khác giữ như trên):**
  - Cột theo thứ tự: Số costsheet, Phiên bản, Team, Sales, Khách hàng, Mã vải, Tên vải, Thị trường, Nhà máy nhuộm, Hình
    thức bán, Loại đơn, Loại giá, Số lượng đặt (m), Ngày tính giá, Ngày gửi duyệt (lúc gửi duyệt gần nhất, theo lịch sử),
    Ngày giao hàng, Giá bán (theo đơn vị sales nhập, ví dụ "3,0233 USD/m"), Giá vốn (đ/m), GP (đ/m), GP%, OP%, Giá có
    VAT, Tiền sợi (đ/m), Tiền Dệt (đ/m), Tiền Nhuộm (đ/m), Độ co (%), Giá bán trước → nay, GP% trước → nay (BR-103), Cần
    chú ý (BR-101), Ghi chú của Sales.
  - Tiền sợi / Dệt / Nhuộm (đ/m) = cột "Chi phí/m TP" của các dòng Chi phí Sợi / Dệt / Nhuộm trong Chuỗi nhu cầu (trống
    khi phiếu không có khoản đó).
  - Tick được nhiều dòng; nút "Duyệt các phiếu đã chọn" (UC-47); tick đúng 1 dòng thì có thêm ô "Lý do trả lại" và nút
    "Trả lại" (UC-22) và nút "Mở".
- **Bảng "Phiếu gia công chờ tôi duyệt" (sửa 2026-11-27, UC-48):** cột Số phiếu, Khách hàng, Số hợp đồng, Đơn vị gia
  công, Sales, Ngày tính giá, Tổng số lượng (m), Tổng giá GC (đ), %GP, Cần chú ý; tick nhiều dòng + "Duyệt các phiếu đã
  chọn"; tick 1 dòng + "Mở" (trả lại / hủy phiếu gia công vẫn làm trong phiếu).

- **Sửa 2026-12-30 (UC-116):** SO có nhóm "Tên sợi chờ xác nhận": Tên trong file, Tên ở mã vải, Mã vải, File, Người gửi, Ngày; nút
  "Cùng một sợi", "Khác sợi" (kèm lý do).

### Screen 4: Dữ liệu mã vải
- **Purpose:** UC-01..UC-04, UC-26 (theo mã vải).
- **Khu tải file** (SO):
  - chọn 1-4 file; nút "Kiểm tra" (UC-01);
  - kết quả: số liệu tổng hợp + bảng chi tiết, công tắc "Chỉ hiện mã mới / thay đổi / lỗi";
  - nút "Lưu N mã" (UC-02);
  - 5 lần cập nhật gần nhất (4.3).
- **Tra cứu:**
  - từ khóa, nguồn, "chỉ mã thiếu sợi";
  - bảng: Mã vải, Tên vải, Nguồn, Khổ mộc, Mật độ dọc / ngang mộc, g/m mộc, Khổ TP, g/m TP, Độ co, Độ co mắc,
    Ngày tạo, Cập nhật lúc;
  - chọn 1 mã -> xem thông số + dòng sợi.
- **Actions:**
  - "Thêm mã vải" / "Sửa" (UC-03, SO và PD);
  - "In nhãn" (UC-26: nhập 1-4 mã và REMARK).

- **Sửa 2026-12-30 (BR-230):**
  - Bảng tra cứu: cột Nguồn ghi "WFX", "Peace" hoặc "WFX + Peace"; các cột thông số lấy theo nguồn để sẵn (BR-231). Ô lọc nguồn
    thêm "Có cả hai nguồn", "WFX thiếu số".
  - Chọn 1 mã có hai nguồn: thông số và sợi WFX, Peace cạnh nhau, dòng khác nhau có dấu 🟡 ở cột Lệch.
  - Bảng kết quả khi tải file: mỗi dòng ghi nguồn; số mã mới / thay đổi / không đổi đếm riêng cho WFX và Peace.
  - Khi app chưa có đủ hai nguồn: dòng nhắc "Chưa có dữ liệu <WFX / Peace> lưu riêng. Hãy tải lại file <WFX / Peace>."

- **Sửa 2026-12-30 (UC-116, UC-117):** thẻ mới **"Tên sợi tương đương"**: ô tìm, ô lọc trạng thái; bảng Tên 1, Tên 2, Trạng thái,
  Mã vải, File, Người gửi, Ngày, SO trả lời; SO có nút "Thêm cặp", "Cùng một sợi", "Khác sợi", "Bỏ ghép". Dòng ghi chú trên bảng:
  "App đã tự nhận tên chỉ khác độ săn, dấu cách, dấu gạch và WHITE C / WHITE CACBON, không cần ghép."
  Thẻ "Tra cứu & nhập tay": ô lọc nguồn thêm **"Hai nguồn khác sợi"** (BR-238), nút "Xuất danh sách khác sợi" (Excel: Mã vải, Tên vải,
  Hướng, Sợi WFX, Tỷ lệ WFX, Sợi Peace, Tỷ lệ Peace) để SO / PD kiểm và sửa ở hệ thống gốc.

- **Sửa 2026-12-30 (UC-118, BR-239, BR-240):** thẻ "Tra cứu & nhập tay":
  - cột **"Nguồn chuẩn"**; SO / PD tick một hay nhiều mã rồi bấm **"Chốt WFX"** / **"Chốt Peace"** ngay dưới bảng (tick 1 mã thì thấy
    hai nguồn cạnh nhau); đổi nguồn đã chốt thì cửa sổ hỏi lý do; người khác chỉ xem;
  - cột "Tình trạng": Tự điền, Đã chốt, 🟡 Chưa chốt, 🟡 Chờ xác nhận tên sợi, 🟡 Cần xem lại, 🔴 Thiếu số; cột "Lệch định mức (%)", "Người chốt", "Ngày chốt";
  - ô lọc Tình trạng; lọc "Chưa chốt" thì mã lệch nhiều nhất ở trên; dòng đếm "Còn <n> mã chưa chốt";
  - chọn 1 mã: hai nguồn cạnh nhau như trước, thêm lịch sử chốt.

### Screen 5: Định mức và tham số
- **Purpose:** UC-06..UC-11.
- **Bộ định mức:**
  - danh sách bộ (mã, hiệu lực từ, ghi chú, người tải);
  - chọn bộ để xem các bảng (UC-08);
  - "Tải file mẫu" (UC-06);
  - "Tải lên bộ định mức" với ngày hiệu lực, ghi chú -> kiểm tra -> "Lưu bộ định mức" (UC-07).
- **Bộ tham số chung:**
  - danh sách bộ theo ngày hiệu lực;
  - form 4.6 điền sẵn bộ mới nhất;
  - "Lưu bộ tham số mới" (UC-09).
- **Hệ số theo mã hàng:** bảng 4.7; "Thêm" / "Sửa" / "Ngừng dùng" (UC-10).
- **Hệ số theo khách hàng** (thêm 2026-12-25, UC-111): thẻ mới ngay sau "Hệ số theo mã hàng". Bảng các bảng hệ số (Khách hàng,
  Hình thức bán, Hiệu lực từ, Số dòng, Đang dùng, Ghi chú); chọn 1 dòng thì hiện các hệ số bên dưới. SO có "Thêm", "Sửa",
  "Ngừng dùng": cửa sổ rộng có Khách hàng, Hình thức bán, Hiệu lực từ, Đang dùng, Ghi chú và bảng gõ trực tiếp (Công đoạn, Khoản mục, Hệ
  số nhân, Cộng thêm, Nguyên liệu hồ, Tổng canh dưới), nút "Lưu".
- **Ngày lễ:** bảng; "Thêm" / "Xóa" (UC-11).
- **Quy trình ngành** (thêm 2026-11-30): ô tải file F-10 -> xem trước (số dòng lưu / bỏ qua, số mã hàng, số OC, 20 dòng
  đầu, tên công đoạn chưa ghép được) (UC-52) -> "Lưu quy trình ngành" (UC-53); bảng các lần tải (tên file, người tải, ngày,
  số dòng, số mã hàng).

### Screen 6: Tỷ giá
- **Purpose:** UC-05.
- **Form:** Tháng, Năm (mặc định tháng hiện tại), Tỷ giá.
- **Bảng:** Tháng, Năm, Tỷ giá, Người cập nhật, Lúc cập nhật (mới nhất trên cùng).
- **Actions:** "Lưu tỷ giá" (UC-05).
- **Thêm 2026-12-21 (UC-106, BR-200):** khung "Tỷ giá báo cáo ngành (theo năm)" bên dưới: ô Năm (mặc định năm hiện tại),
  ô Tỷ giá, nút "Lưu tỷ giá năm" (chỉ SO); bảng Năm, Tỷ giá, Người cập nhật, Lúc cập nhật. Ghi chú: "Chỉ dùng đổi USD trên
  báo cáo doanh thu ngành; tính giá costsheet vẫn dùng tỷ giá tháng."

### Screen 7: Khách hàng
- **Purpose:** UC-12, UC-13.
- **Khách hàng:**
  - tìm kiếm; bảng (Mã KH, Tên, Team, Người tạo, Ngày tạo, Đang dùng);
  - "Tải danh sách khách hàng" (UC-12);
  - "Sửa" (UC-13).

### Screen 8: Gia công nhuộm (thêm 2026-11-25)
- **Menu:** nhóm Sales, ngay dưới "Costsheet": "Gia công nhuộm". Người xem: SALES, TRUONG_TEAM, TRUONG_DON_VI, SO.
  (sửa 2026-12-22 (c), BR-210: nút "Tạo phiếu gia công", "Sao chép" và khung "Tải phiếu gia công từ Excel" chỉ hiện với team Gia công nhuộm (GCN) và SO; Sales / Trưởng team FS1 / FS2 vẫn vào tab để xem phiếu cũ của team mình và làm nốt phiếu cũ đang Nháp / Bị trả lại; team GCN thấy phiếu team GCN.)
  (sửa 2026-12-24 (b), BR-222: Sales / Trưởng team FS1 / FS2 có "Kiêm gia công nhuộm" cũng có nút "Tạo phiếu gia công", "Sao chép", khung "Tải phiếu gia công từ Excel" và thấy thêm phiếu team GCN; không đổi bố cục màn hình. BR-223: người bị tick 2 team trở lên thấy câu báo BR-223 thay cho khung tạo phiếu.)
- **Purpose:** UC-40..UC-46.
- **Phần trên – Danh sách phiếu** (UC-44): bộ lọc (từ khóa, trạng thái, khách hàng, khoảng ngày 90 ngày gần nhất); bảng
  các phiếu; chọn 1 dòng + "Mở"; nút "Tạo phiếu gia công" (UC-40: khách hàng, số hợp đồng, đơn vị gia công mặc định
  **TCDN**, ngày tính giá hôm nay).
- **Phiếu đang mở:**
  - đầu phiếu: số phiếu, trạng thái, sales, người duyệt, tỷ giá, bộ định mức / tham số; ô Khách hàng, Số hợp đồng, Đơn
    vị gia công (HCM / TCDN), Ngày tính giá, Ghi chú;
  - ô tổng: Tổng số lượng (m), Tổng chi phí, Tổng giá GC, GP, %GP (tô màu khi dưới ngưỡng);
  - **bảng dòng mã hàng** sửa trong ô (thêm / xóa dòng): % B/C, Mã hàng, Style, Số OC, ODNO, g/m, g/m2, Độ co (%), Số lượng
    (m), Đơn giá nhận GC (đ/m), Nguyên liệu nhuộm, Cấp màu; cột chỉ đọc: Tổng định mức (đ/m), Định mức TP (đ/m), Thành
    tiền chi phí, Thành tiền giá GC, GP, %GP;
  - **"Chi tiết dòng"**: chọn 1 dòng -> công đoạn ngoài quy trình (tick + giá hóa chất + số lần xử lý thêm), WR, phẩm nhuộm
    đặc biệt + giá, tỷ trọng (Blended), 2 tính năng đặc biệt, báo giá riêng 7 khoản mục (HCM: các lựa chọn 4.15); bảng
    các dòng chi phí của dòng đó (7 khoản mục, hệ số h);
  - tự tính khi đổi ô, "Có thay đổi chưa lưu"; cảnh báo hiện ngay trên bảng dòng;
  - nút: "Lưu nháp", "Gửi duyệt", "Duyệt", "Trả lại", "Hủy", "Sao chép", "Xuất Excel" (hiện theo quyền / trạng thái);
    "Rút lại" (UC-50, thêm 2026-11-30) với chủ phiếu / SO khi phiếu Chờ duyệt.
  - "Chi tiết dòng" có thêm dòng chữ "Quy trình chuẩn: …" ngay dưới ô Nguyên liệu nhuộm / Cấp màu (BR-105, thêm 2026-11-30).
  - "Chi tiết dòng" (TCDN): dòng "Process reference: …" theo Mã hàng / Số OC của dòng và nút "Lấy công đoạn từ Process
    reference" (UC-54, UC-55, thêm 2026-11-30).
- **Màn hình 5 (sửa 2026-11-25):** thẻ con "Nhuộm TCDN" của Tham số chung có thêm bảng "Hệ số vận hành công đoạn" (4.24),
  sửa trong ô.
- **Màn hình 3 Việc chờ tôi (sửa 2026-11-25):** người duyệt thấy thêm phiếu gia công Chờ duyệt; sales thấy phiếu gia
  công bị Trả lại.
- **Thêm 2026-12-08:**
  - khung "Tải phiếu gia công từ Excel" (UC-97, UC-98) dưới khung "Tạo phiếu gia công": chọn file F-20, "Kiểm tra file"
    -> danh sách lỗi, hoặc đầu phiếu + bảng dòng mã hàng đọc được + bảng so sánh 4.39a (lệch > 1% tô màu) + điểm bất
    thường; ô "Khách hàng" khi cần (BR-161); nút "Tạo phiếu gia công" -> phiếu Nháp mở ngay;
  - phiếu tạo từ file: khung "So sánh với file Excel" (UC-99) dưới bảng dòng mã hàng;
  - nút "Không duyệt" cạnh "Duyệt" (BR-164); khung gập chỉ còn "Hủy phiếu";
  - khung "Duyệt giá ngành <ngành>" như Màn hình 2 (BR-163), có ô chọn dòng mã hàng.

### Screen 9: Duyệt giá ngành (thêm 2026-12-02)
- **Menu:** nhóm mới **"Ngành"**: "Duyệt giá ngành". Người xem: NGANH_NHUOM_HCM, NGANH_NHUOM_TCDN, SO.
- **Purpose:** UC-56..UC-59, UC-61..UC-63.
- **Đầu trang:** chọn ngành (khi có 2 vai trò ngành / SO); ô tìm Số OC + "Tìm" (UC-59); thẻ đếm: Chờ kiểm, Từ chối, Yêu cầu
  Sales đã hoàn thiện.
- **Thẻ "Chờ kiểm" / "Đã kiểm" (sửa 2026-12-02, người dùng chọn cách a):** bảng hiện ngay theo chiều ngang mọi thông tin của khung chi tiết (ngành Nhuộm: số lượng, tỷ trọng màu, khổ / tiêu hao HCM, quy trình chuẩn, công đoạn ngoài quy trình kèm giá, tính năng kèm giá, phẩm nhuộm đặc biệt, hóa chất WR, chi phí đặc biệt, chi phí phát sinh, gia công ngoài, chi phí nhuộm đ/m; ngành Dệt: số lượng, mã vải, sợi, Se, hồ, mắc phân băng, cone, gia công, hệ số số lượng, các bước, chi phí dệt đ/m; rồi quy trình thật, chỗ lệch) và cột tick "Duyệt", tick "Từ chối", ô "Lý do"; nút "Lưu kết quả kiểm (n duyệt, m từ chối)" hỏi lại một lần rồi chạy UC-57 / UC-58 cho từng dòng (dòng Từ chối thiếu lý do -> "Dòng <n>: vui lòng nhập lý do từ chối.", không lưu gì); ô chọn 1 phiếu + "Mở phiếu" / "Yêu cầu Sales nhập OC"; khung chi tiết cũ bỏ. Kết quả tìm OC dùng cùng bảng này. Trước đây:  bảng: Loại phiếu, Số phiếu, Phiên bản / Dòng, Số OC, Sales, Khách hàng, Mã
  vải / mã hàng, Nguyên liệu, Cấp màu, Công đoạn Sales nhập, Ngày gửi duyệt, Trạng thái phiếu, Trạng thái ngành, Chỗ lệch
  (tô màu khi có), Lý do; chọn 1 dòng -> **khung chi tiết**: bên trái phần nhuộm Sales nhập (nguyên liệu, cấp màu, quy
  trình chuẩn, công đoạn ngoài quy trình + giá hóa chất, tính năng, gia công ngoài, chi phí nhuộm đ/m; sửa 2026-12-02: thêm
  số lượng, tỷ trọng màu, khổ và tiêu hao HCM, phẩm nhuộm đặc biệt, hóa chất WR, chi phí đặc biệt, chi phí phát sinh do ngành
  báo giá, tiêu hao nhuộm — như các cột F-12); bên phải quy trình
  thật của OC; dưới là danh sách chỗ lệch (Thiếu: đỏ, Dư: vàng); nút "Duyệt", ô lý do + "Từ chối", "Yêu cầu Sales nhập OC"
  (phiếu chưa có OC), "Mở phiếu" (xem Màn hình 2 / 8, chỉ xem).
- **Thẻ "Từ file OC":** nút "Tải file mẫu" (F-11 có 3 dòng ví dụ + sheet "Hướng dẫn", thêm 2026-12-02); ô tải F-11 ->
  "Kiểm tra" (UC-61) -> "Lưu file OC" (UC-62) -> bảng ghép được (cột như trên + cột
  "Từ chối" (tick) + "Lý do"); nút "Duyệt tất cả các dòng còn lại" (UC-63); bảng chưa ghép được: OC, Mã hàng, Buyer, Lý do
  (chưa có phiếu / phiếu chưa gửi duyệt <số> của <Sales>), Sales gợi ý (đổi được), tick + "Gửi yêu cầu Sales" (UC-60);
  bảng các lần tải.
- **Nút chung:** "Xuất Excel" (F-12).
- **Sửa 2026-12-14 (BR-189):** ngành Dệt không thấy costsheet team Dệt trong các thẻ "Chờ kiểm" / "Đã kiểm" / "Từ file OC".
- **Sửa 2026-12-08 (BR-162):** cột "Mở" đầu mỗi dòng của các bảng phiếu; tick -> mở phiếu ngay trong trang, kèm khung
  duyệt ngành (BR-163). Bỏ nút "Mở phiếu"; ô "Phiếu" chỉ còn cho "Yêu cầu Sales nhập OC".

### Screen 10: Yêu cầu Sales (thêm 2026-12-02)
- **Menu:** nhóm "Ngành": "Yêu cầu Sales". Người xem như Màn hình 9.
- **Purpose:** UC-60, UC-64.
- **Bảng:** Số yêu cầu, Loại, Số OC, Mã hàng, Khách hàng, Phiếu, Sales, Lời nhắn, Trạng thái, Ngày tạo, Ngày hoàn thiện,
  Phiếu hoàn thiện; lọc trạng thái / Sales / ngày.
- **Actions:** "Tạo yêu cầu" (UC-60), chọn 1 dòng + "Mở phiếu" (khi đã hoàn thiện) / "Đóng yêu cầu", "Xuất Excel".
- **Sửa 2026-12-09:** người có vai trò Ngành Dệt HCM cũng vào được trang này, thấy yêu cầu của ngành Dệt HCM (BR-172);
  dấu * ở ô bắt buộc (BR-174).

### Screen 11: Báo cáo doanh thu ngành (thêm 2026-12-02)
- **Menu:** nhóm "Ngành": "Báo cáo doanh thu". Người xem: NGANH_NHUOM_HCM, NGANH_NHUOM_TCDN, NGANH_DET_HCM, SO.
- **Purpose:** UC-65..UC-68.
- **Đầu trang:** chọn ngành (khi có nhiều), chọn tháng / năm (mặc định tháng trước), trạng thái báo cáo (Chưa có / Nháp / Đã
  chốt).
- **Khu tải:** nút "Tải file mẫu" (F-13), ô tải file sản lượng -> "Kiểm tra" -> "Lưu báo cáo" (ẩn khi Đã chốt).
- **Ô tổng (như sheet BCDT_SO):** Sản lượng, Doanh thu hàng công ty, Doanh thu hàng nhận gia công, Chênh lệch DT nhận gia
  công, Tổng doanh thu (VND và USD); bảng nhỏ tổng từng khoản.
- **Bảng chi tiết:** các cột 4.30a, lọc theo loại hàng / khách hàng / nguồn đơn giá; dòng "Chưa có đơn giá" tô vàng.
- **Bảng "OC chưa có đơn giá":** OC, mã hàng, sản lượng, lý do (chưa có phiếu / phiếu chưa duyệt …), Sales gợi ý, tick + "Gửi
  yêu cầu Sales" (UC-60, ngành Nhuộm; Dệt HCM chỉ xem).
- **Nút:** "Xuất Excel" (F-14), "Chốt tháng" (hỏi lại).
- **Sửa 2026-12-09:** bảng "OC chưa có đơn giá" có cột "Sales nhận" (ô chọn họ tên, điền sẵn theo BR-172) và cột "Trạng
  thái yêu cầu"; cả 3 ngành gửi được; bỏ ô gõ tên đăng nhập chung. Báo cáo Nháp: nút "Tính lại báo cáo" (UC-101) cạnh
  "Lưu báo cáo", dòng nhắc vàng BR-173 phía trên ô tổng. Bảng chi tiết: cột Ghi chú có "OC có <n> phiếu" (BR-171).
- **Sửa 2026-12-21 (UC-105, BR-195..BR-201):**
  - Ô tổng: Tổng doanh thu cộng cả Chênh lệch gia công (BR-122); GC ngoài tách "toàn quy trình" / "công đoạn"; USD theo tỷ
    giá báo cáo ngành của năm, ghi "Tỷ giá báo cáo: <số>" dưới ô tổng (BR-200).
  - Bảng chi tiết thêm cột Nhuộm?, GC?, Trạng thái phiếu, Ngành kiểm, Chỗ lệch; ô lọc "Chỉ dòng lệch", "Ngành kiểm";
    dòng có chỗ lệch tô cam nhạt. Cột tick Duyệt, tick Từ chối, Lý do (chỉ sửa được ở dòng ngành được kiểm, BR-197) và nút
    "Lưu kết quả kiểm" dưới bảng (hỏi lại).
  - Bảng "OC chưa có đơn giá": dòng HT không có đơn giá ghi lý do "Hàng HT: nhập đơn giá trong file sản lượng", ô Sales
    nhận khóa.
  - "Tải file mẫu" (F-13): ghi chú 8 cột đơn giá chỉ điền cho hàng HT.
  - Đầu trang thêm ô **Loại**: Thực tế / Kế hoạch. Kế hoạch: ô chọn bản ("Kế hoạch lần n – người – ngày giờ"), khu tải có
    nút "Lưu kế hoạch" (luôn tạo bản mới), không có "Chốt tháng" (UC-107, BR-203).
  - Dưới bảng chi tiết: bảng "OC chưa có đơn giá – gửi Sales" với cột Loại yêu cầu, Sales nhận và nút "Gửi yêu cầu Sales"
    (BR-202).
  - Thẻ mới **"So sánh"**: ô chọn Bản A, Bản B; bảng tổng (A, B, chênh lệch, %), bảng chi tiết theo OC, ô lọc, nút "Xuất
    Excel so sánh" (UC-108, BR-204, F-22).
- **Sửa 2026-12-22 (d) (báo cáo Dệt HCM, BR-212..BR-216):**
  - Ô tổng của báo cáo Dệt: "Sản lượng dệt (m)" và "Sản lượng GC công đoạn (kg)" thay cho 1 ô Sản lượng.
  - Bảng chi tiết báo cáo Dệt: cột ĐVT sau Sản lượng, cột Giá nhận GC sau Chênh lệch GC; ẩn Nhuộm?, Nguyên liệu, Cấp
    màu, GC?; Loại hàng "Hàng CTY" / "Hàng NGC" / "NGC se"; cột Chỗ lệch và ô lọc "Chỉ dòng lệch" dùng như báo cáo Nhuộm.
  - "Tải file mẫu" (F-13) thêm cột Giá nhận GC và ghi chú dòng NGC se.

- **Sửa 2026-12-28 (UC-113, BR-227, BR-229):** "Lưu báo cáo", "Tính lại báo cáo", "Chốt tháng" mở cửa sổ **"Email sẽ gửi
  cho"** (thay hộp hỏi lại cũ, câu hỏi cũ nằm ở đầu cửa sổ):
  - Dòng nhắc: "Bản nháp. Bỏ tick người chưa cần nhận." (Chốt tháng: "Bản chính thức.").
  - Bảng: ô tick Gửi, Họ tên, Email, Nhận dạng (Người nhận / CC); dòng của người bấm nằm đầu, có "(tôi)". Dưới bảng: "Không
    nhận được: <tên> (chưa có email / đã tắt loại email này)."
  - Trên bảng: "Chỉ gửi cho tôi", "Chọn lại tất cả". Dưới bảng: câu "Sẽ gửi cho <n> người.", nút chính "Lưu và gửi email",
    nút "Lưu, không gửi email", nút "Đóng" (Chốt tháng: "Chốt và gửi email", "Chốt, không gửi email").
  - Kế hoạch ("Lưu kế hoạch") giữ như cũ: không có cửa sổ này, không gửi email.

### Thay đổi màn hình cũ (thêm 2026-12-02)
- **Màn hình 2 và 8:** dưới đầu phiếu có dòng **"Kiểm của ngành: Nhuộm <ngành> – <Chờ kiểm / Đã duyệt (người, lúc) / Từ
  chối: lý do>"** (phiếu gia công: theo từng dòng ở bảng dòng mã hàng, cột "Ngành").
- **Màn hình 3 Việc chờ tôi:** nhóm mới **"Ngành yêu cầu"** cho Sales: yêu cầu 4.28 "Chờ Sales" của mình và phiếu Đã
  duyệt / Đã chốt đơn bị ngành từ chối; cột Ngành, Loại, Số OC / Số phiếu, Mã hàng, Khách hàng, Lời nhắn / Lý do, Ngày;
  chọn 1 dòng + "Mở" (phiếu) hoặc "Tạo costsheet" (yêu cầu tính giá: mở Màn hình 2 điền sẵn khách hàng, mã vải, Số OC).
- **Màn hình 5, Quy trình ngành:** người có vai trò ngành Nhuộm TCDN cũng tải F-10 được (UC-52, UC-53).

### Screen 12: Đơn giá hóa chất (thêm 2026-12-03)
- **Menu:** nhóm "Phòng SO": "Đơn giá hóa chất". Người xem: SO (sửa), TCDN_BAO_GIA_HC, TCDN_BAO_GIA_QT, TRUONG_NGANH_TCDN
  (chỉ xem).
- **Purpose:** UC-72..UC-74.
- **Đầu trang:** ô chọn bảng (mã, ngày hiệu lực, tỷ giá); 4 ô số: số hóa chất, số dòng USD, ngày hiệu lực, tỷ giá.
- **Bảng hóa chất:** Tên hóa chất, Tên ngắn, Đơn giá gốc, Loại tiền, Đơn giá đ/kg, Đơn vị, Nhà cung cấp, Tháng; lọc tên / nhà
  cung cấp / loại tiền.
- **Khung "Tải bảng giá mới" (SO):** "Tải file mẫu" (F-16), ô tải file, ngày hiệu lực, tỷ giá -> "Kiểm tra" (UC-72: số dòng,
  số dòng USD, hóa chất đổi giá kèm giá cũ / mới, số báo giá bị ảnh hưởng) -> "Lưu bảng giá" (UC-73).
- **Bảng "Hóa chất pha":** Tên, Thành phần (tên + số phần), Đơn giá đ/kg; SO sửa trong ô.

### Screen 13: Báo giá hóa chất (thêm 2026-12-03)
- **Menu:** nhóm mới **"Báo giá TCDN"**: "Báo giá hóa chất". Người xem: 3 vai trò TCDN, SO, Sales / Trưởng team / Trưởng đơn
  vị (chỉ dòng Đã duyệt, chỉ xem).
- **Purpose:** UC-75..UC-81.
- **Thẻ theo loại:** Coating / Santa / Bonding / Tính năng đặc biệt; bộ lọc (tên SY, khách hàng, gia công / tính năng, quy
  trình, trạng thái, mã); bảng: Mã, Khách hàng, Tên TC, Tên SY, Gia công / Tính năng, Quy trình, (Máy, Tốc độ), Đ/m, USD/m,
  Số lớp, Ngày cập nhật, Trạng thái, Phiên bản; "Chưa đủ toa" tô vàng.
- **Chi tiết 1 dòng (chọn dòng):** thông tin 4.33; Coating: từng lớp keo (G/Y keo + bảng hóa chất: tên, số phần, gam / m,
  đơn giá đ/g, thành tiền) và giá từng lớp; Bonding: khổ, gam keo / m2, gam keo / m, toa; Santa: số yard / 100 lít, toa g/l;
  tổng đ/m, USD/m; lịch sử phiên bản. Nút: "Lưu nháp", "Gửi duyệt", "Duyệt", "Trả lại", "Ngưng dùng", "Sao chép" (theo quyền
  / trạng thái).
- **Nút đầu trang:** "Thêm dòng giá" (UC-76), "Tải từ file" (UC-75: tải F-17 -> "Kiểm tra" -> bảng khác giá file + bảng khách
  hàng chưa ghép được -> "Lưu"), "Tính lại theo giá mới" (UC-79), "Báo giá cho Sales" (UC-81: chọn mã -> xem -> "Xuất Excel"),
  "Xuất Excel".

### Screen 14: Báo giá từng mặt hàng (thêm 2026-12-03)
- **Menu:** nhóm "Báo giá TCDN": "Báo giá từng mặt hàng". Người xem như Màn hình 13.
- **Purpose:** UC-82..UC-84.
- **Danh sách:** lọc số / mã hàng / OC / khách hàng / trạng thái / ngày; bảng Số, Phiên bản, Mã hàng, OC, Khách hàng, Tổng
  đ/m, USD/m, Trạng thái, Người lập, Ngày; chọn + "Mở"; "Tạo báo giá", "Sao chép".
- **Báo giá đang mở:** đầu: mã hàng, OC, khách hàng, tên SY, ngày tính, mật độ ngang mộc / TP, độ co (chỉ đọc), tỷ giá, bộ định
  mức, bảng đơn giá hóa chất, quy trình (chữ); **bảng công đoạn** sửa trong ô (thêm / xóa / đổi thứ tự): Công đoạn (chọn),
  Thời gian (phút), Sản lượng (m), Tiêu hao, Chia co, Mã dòng giá (tùy chọn); cột chỉ đọc: 6 khoản, Hóa chất, Tổng đ/m, USD;
  dòng Tổng; chọn 1 công đoạn -> **bảng hóa chất** của công đoạn (Tên hóa chất chọn từ bảng đơn giá, Nồng độ, Lượng sử dụng;
  chỉ đọc: Lượng / m, Đơn giá, Đơn vị, Thành tiền). Ô tổng: 7 khoản, Tổng đ/m, USD/m.
- **Nút:** "Lưu nháp", "Gửi duyệt", "Duyệt", "Trả lại", "Ngưng dùng", "Xuất Excel" (F-19) theo quyền / trạng thái.

### Screen 15: Yêu cầu báo giá (thêm 2026-12-03)
- **Menu:** nhóm "Báo giá TCDN": "Yêu cầu báo giá". Người xem: 3 vai trò TCDN, SO.
- **Purpose:** UC-88.
- **Bảng:** Số, Loại, Phiếu, Sales, Mã vải, Tên SY, Khách hàng, Gia công / tính năng / dòng, Quy trình, Số mét, Lời nhắn, Trạng
  thái, Người nhận, Mã đã trả lời, Ngày; lọc trạng thái / loại / Sales; thẻ đếm Mới, Đang báo giá, Chờ duyệt.
- **Actions:** "Nhận làm", "Lập báo giá" (mở Màn hình 13 / 14 điền sẵn), "Dùng giá có sẵn" (chọn mã Đã duyệt), "Từ chối" (lý
  do), "Mở phiếu" (chỉ xem).

### Thay đổi màn hình cũ (thêm 2026-12-03)
- **Màn hình 2, thẻ Nhuộm (TCDN):** dòng công đoạn Coating / Santa / Bonding và dòng tính năng đặc biệt có nút "Chọn giá"
  (UC-85: 4 ô chọn nối tiếp, xem giá rồi "Dùng giá này") và "Yêu cầu báo giá" (UC-87); dòng đã chọn hiện "<mã> · <giá> đ/m ·
  cập nhật <ngày>", sửa giá thì hiện ô lý do; nhắc giá mới (BR-139). Phần Chi phí phát sinh có "Chọn báo giá mặt hàng"
  (UC-86) và "Yêu cầu báo giá". Phiếu có yêu cầu đang chờ: dòng "Đang chờ ngành TCDN báo giá: <số> (<trạng thái>)".
- **Màn hình 8, Chi tiết dòng (TCDN):** như Màn hình 2 cho công đoạn / tính năng và "Báo giá riêng từng mặt hàng".
- **Màn hình 3 Việc chờ tôi:** Trưởng ngành TCDN: nhóm "Báo giá chờ duyệt" (báo giá hóa chất + từng mặt hàng; duyệt nhiều
  dòng một lần); người báo giá: nhóm "Yêu cầu báo giá mới" và báo giá bị Trả lại; Sales: nhóm "Yêu cầu báo giá" (UC-89).
- **Màn hình 5, Bộ định mức:** thêm thẻ con "Nhuộm TCDN – đơn giá theo phút" (4.5.14, chỉ xem; SO sửa bằng file F-05).

### Screen 16: Email người nhận (thêm 2026-12-03)
- **Menu:** nhóm "Phòng SO": "Email người nhận". Người xem: SO.
- **Purpose:** UC-90.
- **Bảng:** Tên đăng nhập, Họ tên, Vai trò trong app, Email, Đã tắt (số loại email người đó tắt), Người sửa, Ngày sửa; ô tìm.
- **Actions:** "Thêm / sửa email" (chọn người, gõ email, "Lưu"), "Xoá email" (hỏi lại). Bảng thứ 2 "Chưa có email": người có
  vai trò của app nhưng chưa có email, với ô gõ email ngay trên dòng và nút "Lưu các email đã nhập".
- **Dòng nhắc:** khi chưa có hộp thư chung của ứng dụng: "Chưa có hộp thư chung của ứng dụng: email đang gửi bằng email riêng
  của người bấm, email buổi sáng chưa gửi được. Nhờ quản trị viên điền ở trang quản trị, thẻ "Email ứng dụng"."

- **Sửa 2026-12-28 (UC-112, BR-226, BR-228):** dưới bảng email có khung **"Người nhận báo cáo doanh thu"**: bảng 3 dòng (Ngành,
  Người nhận, CC, Đang dùng: "Danh sách đã cài" / "Theo vai trò", Người sửa, Ngày sửa); chọn 1 ngành -> ô chọn nhiều Người
  nhận, ô Địa chỉ khác, ô chọn nhiều CC, ô Địa chỉ CC khác, nút "Lưu danh sách", nút "Dùng lại theo vai trò" (hỏi lại).
  Ngành chưa cài thì các ô điền sẵn người theo vai trò hiện nay. Dòng nhắc: "Có tên ở đây chỉ để nhận email, không thêm
  quyền trong ứng dụng."

### Screen 17: Lịch sử email (thêm 2026-12-03)
- **Menu:** nhóm "Phòng SO": "Lịch sử email". Người xem: mọi người có vai trò của app (BR-158).
- **Purpose:** UC-95, UC-96.
- **Bộ lọc:** khoảng ngày (mặc định 7 ngày gần nhất), loại email, trạng thái, số phiếu.
- **Bảng:** Lúc gửi, Loại, Tiêu đề, Người nhận, Số phiếu, Trạng thái (Đã gửi xanh / Không gửi được đỏ / Không có người nhận
  xám), Người gửi, Hộp thư gửi; 3 ô đếm (Đã gửi, Không gửi được, Không có người nhận) trong khoảng ngày.
- **Chi tiết dòng chọn:** người nhận, người bị bỏ qua + lý do, file kèm, lời nhắn, lỗi. Nút "Gửi lại" (hỏi lại; BR-158).

### Thay đổi màn hình cũ (thêm 2026-12-03, email)
- **Màn hình 3 Việc chờ tôi:** khung thu gọn "📧 Email nhận thông báo của tôi" (UC-91): email của tôi, các loại email liên
  quan tới vai trò của tôi (công tắc), "Lưu".
- **Màn hình 13 (phiếu "Báo giá cho Sales") và Màn hình 8 (bảng giá gia công nhuộm):** nút "Gửi email" cạnh nút tải file,
  mở cửa sổ UC-94 (Người nhận, Địa chỉ khác, CC, Tiêu đề, Lời nhắn, tên file kèm, "Gửi").
- **Các việc gửi email (UC-92):** thông báo của việc giữ nguyên, thêm "Đã gửi email cho <n> người." hoặc thông báo vàng BR-152.

### Thay đổi màn hình cũ (thêm 2026-12-09, Tiếng Việt / English)
- **Cả 17 màn hình:** có nút chọn "Tiếng Việt" / "English" (UC-102); chỗ đặt nút chốt ở vòng hỏi giao diện. Chữ trên trang
  theo BR-177, số theo BR-178.
- **Menu bên trái của app vải:** tên mục và tên nhóm theo ngôn ngữ đang chọn (BR-181, sửa 2026-12-10).
- **Các nút "Xuất Excel":** file theo ngôn ngữ người bấm (BR-179).

## 9. Acceptance criteria (Tiêu chí nghiệm thu)

**Dữ liệu vải**
- [ ] AC-01 (UC-01, BR-01, BR-02): Cho 4 file trong `Master vai`, khi Kiểm tra, thì mã GEF29900023 thành EF29900023;
  291 mã có ở cả 2 nguồn lấy theo Peace; 89 mã chỉ có ở WFX vẫn có.
- [ ] AC-02 (UC-02): Cho kết quả AC-01, khi Lưu, thì tra cứu ES36040126 và EL37140026 thấy đủ thông số và sợi.
- [ ] AC-03 (BR-70): Cho file thiếu cột TCFNO, khi Kiểm tra, thì hiện "File <tên> không đúng mẫu: thiếu cột TCFNO." và
  không lưu gì.
- [ ] AC-04 (UC-03, BR-01): Cho PD nhập tay mã ZZ12340026, khi sau đó SO tải file Peace có mã này, thì thông số lấy
  theo Peace và nguồn = Peace.
- [ ] AC-05 (BR-72): Cho mã nhập tay chỉ có sợi dọc, khi lưu, thì hiện "Cần ít nhất 1 sợi dọc và 1 sợi ngang."

**Gợi ý tick**
- [ ] AC-06 (BR-06, BR-08, BR-09): Cho mã EM35790026 (sợi dọc TC 34/1 sợi đơn không se), khi tạo costsheet, thì mọi
  sợi dọc tick Hồ với lý do "Sợi spun không se".
- [ ] AC-07 (BR-08): Cho mã EM04150201 (sợi dọc DTY 75D/36F HIM có 400T/M), khi tạo costsheet, thì không gợi ý Hồ và
  các sợi có T/M được tick Se.
- [ ] AC-08 (BR-07): Cho tên vải chứa "KHONG SE" và không có điều kiện BR-08, thì không gợi ý Hồ.

**Tính toán**
- [ ] AC-09 (BR-10..BR-28): Nhập lại 4 costsheet trong `File kết quả` với cùng dữ liệu và cùng các bảng định mức /
  tham số của file, thì GP% và OP% (OP chưa trừ lãi vay vì lãi vay = 0) khớp, sai lệch ≤ 0,01%:

  | File | GP% | OP% |
  |---|---|---|
  | EM3579 | 19,17% | 11,01% |
  | TM01510696 | 15,20% | 6,64% |
  | EF3532 | 19,99% | 11,92% |
  | EM04150201 | 23,02% | 15,26% |

- [ ] AC-10 (BR-23): Cho số mét mộc 7.500, thì hệ số số lượng = 1,025; cho Thí Nghiệm, thì = 2.
- [ ] AC-11 (BR-12): Cho khổ mộc 150 cm, sợi ngang có Se, thì tiêu hao = 6,19% (làm tròn 2 số).
- [ ] AC-12 (BR-24): Cho mã ES17020213, thì định mức Vật tư dệt = định mức bảng × 1,12 + 231.
- [ ] AC-13 (BR-26): Cho HCM, Thí Nghiệm, thì HCTN và Tiền lương nhuộm tiêu chuẩn gấp 2, các khoản mục khác không đổi.
- [ ] AC-14 (BR-25): Cho TCDN, công đoạn Coating chưa nhập giá, thì giá hóa chất tính 0 và hiện "Thiếu giá hóa chất
  cho Coating: đang tính 0 (liên hệ TCDN)."
- [ ] AC-15 (BR-28): Cho lãi vay 500 đ/m, thì OP giảm đúng 500 đ/m.
- [ ] AC-16 (BR-29): Cho loại giá CIF và F&I = 0, khi gửi duyệt, thì hiện "Loại giá CIF cần nhập chi phí vận chuyển
  (và bảo hiểm)."; cho FOB thì ô F&I bị ẩn.

**Độ co**
- [ ] AC-17 (BR-14): Cho độ co 3% và không chọn lý do, khi gửi duyệt, thì bị chặn với thông báo BR-14; khi chọn "Mộc
  khách đã ổn định", thì độ co = 0, gửi được và phiếu được tô màu.
- [ ] AC-18 (BR-15): Cho "Có pre-setting", thì kết quả tính giống hệt khi không chọn, và phiếu gửi duyệt được dù độ co
  ≤ 5%.

**Luồng duyệt**
- [ ] AC-19 (UC-20, BR-28): Cho GP% = 12%, khi gửi duyệt, thì hiện cảnh báo GP nhưng vẫn chuyển Chờ duyệt.
- [ ] AC-20 (UC-21, BR-53): Cho phiếu team FS1, thì Trưởng team FS1 và Trưởng đơn vị thấy nút Duyệt; Trưởng team FS2
  không thấy phiếu; sales FS1 không thấy nút Duyệt; phiếu do Trưởng team FS1 tự lập thì chính người đó duyệt được.
- [ ] AC-21 (UC-22, BR-33): Cho trả lại không lý do, thì hiện "Vui lòng nhập lý do trả lại."
- [ ] AC-22 (UC-23, BR-35): Cho phiên bản 2 chỉ đổi OC và ghi chú, khi gửi duyệt, thì được duyệt tự động và phiên bản 1
  chuyển Đã thay thế.
- [ ] AC-23 (BR-35): Cho phiên bản 2 đổi giá bán, khi gửi duyệt, thì chuyển Chờ duyệt.
- [ ] AC-24 (UC-24, BR-36, BR-40, BR-170): Cho phiếu Đã duyệt, nhập "KDV10-SX-LO-0726-6564.1," thì OC lưu thành
  KDV10-SX-LO-0726-6564.1; bấm "Lưu OC", đồng ý hộp hỏi lại -> Đã chốt đơn. (sửa 2026-12-09: trước đây bấm nút "Chốt
  đơn" riêng)
- [ ] AC-25 (BR-40): Cho OC "6564.1", thì hiện thông báo sai định dạng.
- [ ] AC-26 (BR-40, BR-169): Cho OC đang ở costsheet khác, khi bấm "Lưu OC", thì hiện "OC <OC> đang thuộc costsheet <số>
  (<trạng thái>, Sales <tên>). Mỗi OC chỉ được ở 1 costsheet." (sửa 2026-12-09: trước đây chỉ báo khi chốt đơn)
- [ ] AC-27 (UC-25): Cho phiếu Đã chốt đơn, thì không có nút Hủy.
- [ ] AC-28 (BR-39): Cho phiếu Đã duyệt, khi SO đổi tỷ giá tháng đó, thì số trên phiếu không đổi.

**Giá sợi, sao chép, khách hàng**
- [ ] AC-29 (BR-44): Cho giá sợi nhập thứ 2 ngày 2026-11-16, gửi duyệt thứ 2 ngày 2026-11-23 (5 ngày làm việc), thì
  bị chặn; nếu có ngày lễ trong khoảng đó thì được gửi.
- [ ] AC-30 (UC-19): Cho sao chép phiếu tháng trước, thì phiếu mới có số mới, Nháp, ngày tính giá hôm nay, tỷ giá tháng
  này, OC trống.
- [ ] AC-31 (UC-18, BR-50): Cho gõ "ichimura sangyo." khi đã có "Ichimura Sangyo", thì hiện "Khách hàng Ichimura Sangyo
  đã có."; gõ "Ichimura" thì hiện danh sách tên tương tự trước khi cho tạo.
- [ ] AC-32 (BR-46): Cho sales sửa S&A từ 10,09% thành 9%, thì ô S&A tô màu, hiện mặc định 10,09%, và bản đã lưu giữ
  9%.

**Quyền, định mức, tỷ giá**
- [ ] AC-33 (BR-52): Cho sales FS2, thì danh sách không có phiếu FS1; mở bằng số phiếu FS1 thì hiện "Bạn không có
  quyền xem costsheet này."
- [ ] AC-34 (BR-61): Cho ngày tính giá tháng 12/2026 chưa có tỷ giá, thì hiện "Chưa có tỷ giá tháng 12/2026. Liên hệ
  SO cập nhật."
- [ ] AC-35 (UC-07, BR-62): Cho bộ định mức mới hiệu lực 2027-01-01, thì phiếu ngày tính giá 2026-12-31 dùng bộ cũ,
  phiếu ngày 2027-01-02 dùng bộ mới.
- [ ] AC-36 (BR-63): Cho file định mức thiếu sheet DinhMucDet, thì hiện "Sheet DinhMucDet dòng 0: thiếu sheet." và
  không lưu.
- [ ] AC-37 (UC-26, BR-75): Cho in nhãn EM19600015, thì nhãn có WIDTH 154 CM / 61 INCH, WEIGHT 234 G/M2 / 360 G/MT,
  DENSITY WARP 608 / WEFT 236, sợi dọc 1 "DTY 150D/48F/1 HIM" 38,59%; in 4 mã thì 4 nhãn trên 1 trang.
- [ ] AC-41 (UC-14, BR-47): Cho mã nguồn Peace, thì không có nút "Sửa thông số vải" và mọi ô thông số chỉ đọc; cho mã
  nguồn "Nhập tay", thì sales sửa mật độ ngang TP, độ co và chi phí tính lại, ô đã sửa tô màu, dữ liệu gốc không đổi.
- [ ] AC-42 (BR-41, BR-50): Cho khách hàng Ichimura Sangyo mã ICHI, thì costsheet mới có số dạng CS-ICHI-2026-NNNNN.
- [ ] AC-43 (BR-51): Cho tài khoản có SALES nhưng chưa có FS1 / FS2, khi tạo costsheet, thì hiện "Tài khoản của bạn
  chưa được gán team FS1 / FS2. Liên hệ quản trị viên."

**Mở rộng 2026-11-23: chi số và độ săn gõ tự do**
- [ ] AC-44 (BR-81): Cho bảng spandex ban đầu, thì công thức cho đúng chi số chuyển đổi của cả 56 chi số của sheet "Dữ
  liệu" (ví dụ "75D/2 + CB" = 170, "20/2" = 531,6, "30 + 150D + 300D" = 627,2, "60/2 + SP 40" = 193,2).
- [ ] AC-45 (BR-81, BR-83, BR-20): Cho dòng Se chi số "50D/2 + CB" (không có trong danh sách), độ săn 900, thì chi số
  chuyển đổi = 120 (dùng trong tính, không hiển thị), hệ sợi gợi ý = Filament, có định mức Se (có bấm đốt) và không có
  cảnh báo định mức; sales đổi hệ sợi sang Spun thì định mức tính theo dòng "SE - XƠ NGẮN".
- [ ] AC-57 (BR-86): Cho phiếu mới mã EF35320026 (sợi dọc "WHITE CACBON 20D/3F/1" 400T/M và "DTY 75D/72F/1 SIM FD"
  400T/M tick Se), khi Tính lại lần đầu, thì bảng dòng Se có sẵn dòng Dọc, độ săn 400, chi số đọc từ tên sợi (có "+ CB"
  cho sợi carbon), SL = sản lượng Se ước tính; sales sửa chi số / xóa dòng thì lần Tính lại sau không tạo lại dòng.
  (sửa 2026-12-03 theo BR-86: sợi carbon se chung với sợi 75D nên chỉ có 1 dòng "75D + CB", trước đây 2 dòng "20D + CB" và "75D")
- [ ] AC-46 (BR-81): Cho chi số "75 DD", khi gửi duyệt, thì bị chặn với "Chi số "75 DD" không đúng dạng. Ví dụ đúng:
  75D/2 + CB, 30/2, 45 + 75D + SP 70."
- [ ] AC-47 (BR-82): Cho độ săn 30, thì hiện "Độ săn 30 không hợp lệ: phải là số nguyên từ 50 đến 3.000 T/M."
- [ ] AC-48 (BR-84): Cho chi số "75D + SP 20" khi bảng spandex chưa có SP 20, thì hiện "Chưa có số cộng thêm cho spandex
  SP 20. Liên hệ SO bổ sung."; SO tải bộ định mức có SP 20 = 10 thì chi số chuyển đổi = 85.
- [ ] AC-49 (BR-81): Cho chi số có trong danh sách nhưng SO đặt số chuyển đổi khác công thức, thì app dùng số của danh
  sách.
- [ ] AC-50 (UC-07, BR-63): Cho file bộ định mức 12 sheet (không có `Spandex`), thì vẫn lưu được và bảng spandex giữ SP 40
  = 16, SP 70 = 22; file có sheet `Spandex` trùng loại thì bị từ chối.
- [ ] AC-52 (BR-51, BR-85): Cho tài khoản chỉ có vai trò SO, khi Tạo costsheet, thì tạo được, team = "SO", và chính
  người đó gửi duyệt rồi Duyệt được.
- [ ] AC-53 (BR-31, BR-85): Cho phiếu Nháp của sales FS1, thì người có vai trò SO thấy và bấm được Lưu nháp, Gửi duyệt,
  Hủy; phiếu Chờ duyệt của sales thì SO bấm được Duyệt / Trả lại.
- [ ] AC-54 (BR-52): Cho phiếu team "SO", thì sales FS1 / FS2 và trưởng team không thấy phiếu; trưởng đơn vị thấy.
- [ ] AC-55 (hồi quy BR-52, BR-53): Sales FS1 vẫn không thấy phiếu FS2 và không thấy nút Duyệt; trưởng team FS1 vẫn duyệt
  được phiếu FS1.
- [ ] AC-56 (BR-23, Screen 2): Cho phiếu Thí Nghiệm, thì đầu thẻ Ngành Dệt hiện "Hệ số số lượng: 2 (Thí Nghiệm)"; bảng
  công đoạn có ✓ "Nhân hệ số SL" ở Mắc Hồ, Mắc phân băng, Cone, Dệt, Kiểm và "Thành tiền sau hệ số" = Thành tiền × 2 ở
  các dòng đó, các dòng khác bằng Thành tiền; tổng các dòng "Thành tiền sau hệ số" = Tổng chi phí ngành Dệt.
**Sửa 5 điểm (2026-11-23)**
- [ ] AC-58 (Screen 5): Mở thẻ Bộ định mức, thì thấy 4 thẻ con Dệt / Nhuộm HCM / Nhuộm TCDN / Danh mục chọn; thẻ Nhuộm
  HCM hiện 3 bảng, thẻ Nhuộm TCDN hiện 2 bảng, không cần chọn trong ô "Bảng".
- [ ] AC-59 (4.16, BR-25): Danh sách công đoạn ngoài quy trình TCDN có đúng 28 công đoạn có định mức (có Suse 2, Ageing
  room 2, Setting, Soaping; không có Suse 1, Ageing room, Kuster, Dyeing, Dry); chọn bất kỳ công đoạn nào trong danh sách
  thì không có cảnh báo "không có định mức".
- [ ] AC-60 (BR-87) (bỏ từ 2026-11-26, thay bằng AC-84..AC-88): Cho dòng Se Ngang chi số "150D" 388 kg, thì ô SL cone 1 hiện 388 và Chi số cone 1 hiện "150D";
  sales sửa SL cone 1 thành 300 thì giữ 300 khi Se Ngang đổi.
- [ ] AC-61 (UC-16): Ở thẻ Nhuộm, chọn cấp màu khác, thì chi phí nhuộm, chuỗi nhu cầu và GP% đổi ngay không cần bấm nút;
  màn hình hiện "Có thay đổi chưa lưu"; bấm "Lưu nháp" thì dòng này mất; mở lại phiếu thì thấy số đã lưu.
- [ ] AC-62 (BR-86): Cho phiếu có dòng Se do app gợi ý, khi bỏ tick Se ở 1 sợi dọc hoặc đổi số mét, thì dòng Se gợi ý cập
  nhật theo (không còn cảnh báo lệch sản lượng Se); dòng sales đã sửa SL giữ nguyên; phiếu CS-ICHI-2026-00001 (dòng Se lưu
  trước) giữ nguyên dòng Se. (sửa 2026-12-03 theo BR-86: phiếu mẫu có 1 dòng "75D + CB"; bỏ tick Se sợi carbon thì dòng
  thành "75D")
**Gom bảng tham số (2026-11-25)**
- [ ] AC-63 (BR-23, 4.6.1): Cho bộ tham số hiệu lực 25/11/2026, phiếu Đại trà 7.500 m mộc thì hệ số Dệt = 1,05 (không
  phải 1,025); 20.000 m -> 1; 20.001 m -> 0,95; 50.000 m -> 0,92; 4.000 m -> 1,1; Thí nghiệm -> 2.
- [ ] AC-64 (hồi quy, 4.6.1 interpolate): Phiếu có ngày tính giá trước 25/11/2026 (dùng bộ cũ) với 7.500 m mộc vẫn ra
  1,025; 4 costsheet thật AC-09 cho đúng GP% / OP% cũ.
- [ ] AC-65 (BR-25, BR-26): Bảng discount TCDN và HCM của bộ mới cho cùng hệ số như trước (TCDN 50.000 m -> 0,95, nhuộm
  120 m -> 1,2, partial 80 m -> 1,5; HCM thí nghiệm hoặc 200 kg -> 2 cho Hóa chất thuốc nhuộm và Tiền lương).
- [ ] AC-66 (BR-16, 4.6.2): % B/C lấy theo bảng; SO đổi Vải Thành Phẩm thành 6% / 3% ở bộ mới thì phiếu Vải Thành Phẩm
  dùng 6% / 3%, phiếu Mộc không đổi.
- [ ] AC-67 (BR-88): SO lưu bộ có 2 khoảng Dệt Đại trà chồng nhau thì bị từ chối với thông báo BR-88; thiếu dòng Vải
  Nhuộm trong bảng % B/C thì bị từ chối.
- [ ] AC-68 (Màn hình 5): Thẻ Tham số chung có 5 thẻ con theo ngành; bộ 25/11/2026 có giá thanh lý sợi cặn = 0 và TP B/C
  = 0; bộ 01/01/2026 vẫn hiện số cũ.
- [ ] AC-69 (BR-46, Khối G): Trên phiếu, thẻ Tham số chia theo ngành; sales sửa hệ số discount Dệt đang áp dụng từ 1,05
  thành 1,0 thì chi phí Dệt đổi theo, ô tô màu; không sửa được ngưỡng GP / OP.
- [ ] AC-70 (BR-89): Lấy 1 phiếu Mộc, đổi Hình thức bán sang Gia công dệt (cùng số liệu). Chi phí ngành Dệt và số mét mộc
  giữ như phiếu Mộc; chi phí sợi = 0 nhưng số kg sợi từng dòng giữ như phiếu Mộc; nhuộm = 0; Thanh lý B/C = 0; Tổng chi
  phí = Chi phí ngành Dệt; gửi duyệt được khi giá sợi = 0.
- [ ] AC-71 (BR-90): Lấy 1 phiếu Vải Nhuộm (TCDN và HCM), đổi sang Gia công nhuộm. Chi phí nhuộm và số mét mộc giữ
  nguyên; không có tiền mua mộc; Thanh lý B/C = 0; Tổng chi phí = Chi phí nhuộm; gửi duyệt được khi chưa nhập giá mộc.
- [ ] AC-72 (BR-91, UC-15): Chọn Gia công dệt hoặc Gia công nhuộm thì Loại đơn tự thành "Gia Công"; sales đổi lại "Sản
  Xuất" thì app giữ "Sản Xuất" và cách tính vẫn theo Hình thức bán.
- [ ] AC-73 (BR-16, BR-88, 4.6.2): Bộ tham số đã lưu (chưa có dòng gia công): phiếu Gia công dệt dùng % B/C của dòng Mộc,
  Gia công nhuộm dùng dòng Vải Nhuộm. SO sửa dòng Gia công dệt thành 3% / 0% và lưu thì phiếu Gia công dệt dùng 3%; SO
  lưu bộ thiếu 2 dòng gia công vẫn được.
- [ ] AC-74 (Màn hình 2): Gia công dệt ẩn thẻ Nhuộm, thẻ Sợi có ghi chú và cột thành tiền 0, Chuỗi nhu cầu có dòng "Sợi
  khách giao"; Gia công nhuộm ẩn thẻ Ngành Dệt và Sợi, Chuỗi nhu cầu có dòng "Mộc khách giao"; không phiếu gia công nào
  có dòng Thanh lý B/C.
- [ ] AC-75 (hồi quy): 4 costsheet thật của AC-09 cho cùng kết quả; phiếu Mộc, Vải Thành Phẩm, Vải Nhuộm tính như trước;
  phiếu đã lưu trước mở rộng hiển thị không đổi.
- [ ] AC-76 (BR-92, BR-93, BR-95, file S-ONE): Phiếu TCDN khách S-ONE, 2 dòng DVDP-SAFM001-PA (OC ...8643: 7.404 m; OC ...8644:
  6.707 m), g/m 245, g/m2 167, độ co 1%, Poly, % B/C 0, công đoạn Chuẩn Bị, Coating (giá hóa chất 1.861), Cire, Kiểm
  Trung Gian, Kiểm Hàng-Đóng Gói, tính năng UPF50+ 868, đơn giá GC 7.905,403: mỗi dòng Tổng định mức = 4.860,52 đ/m
  (lệch ≤ 0,01), dòng chi phí Coating = 2.836,37, Cire = 414,67; tổng chi phí 68.586.774,56, tổng giá GC 111.553.141,73,
  %GP 38,52%.
- [ ] AC-77 (BR-92 n): Coating có số lần xử lý thêm 1 thì 6 khoản (trừ hóa chất) của Coating gấp đôi, hóa chất giữ 1.861.
- [ ] AC-78 (BR-94): Dòng có báo giá riêng (Hóa chất 3.000, Nhân công 500) thì Tổng định mức = 3.500 bất kể công đoạn tick.
- [ ] AC-79 (BR-94 HCM): Phiếu đơn vị HCM: dòng nhuộm tiêu chuẩn cho cùng chi phí đ/m như phiếu Gia công nhuộm 1 mã
  (Hình thức bán Gia công nhuộm, HCM) cùng thông số.
- [ ] AC-80 (UC-40, UC-43, BR-98, BR-99): Tạo phiếu thì Đơn vị gia công đã chọn TCDN; gửi duyệt khi thiếu số lượng bị
  từ chối với danh sách mục thiếu; gửi đủ -> Chờ duyệt -> trưởng team duyệt cả phiếu 1 lần; phiếu Đã duyệt không sửa
  được, sao chép ra phiếu Nháp số mới; sales team khác không thấy phiếu.
- [ ] AC-81 (UC-46): Xuất Excel ra sheet `Output` có đầu phiếu, dòng TỔNG CỘNG và đủ cột F-09, số khớp màn hình.
- [ ] AC-82 (BR-02 sửa): Nhập nhanh mã "GC12345678" được nhận đúng mã GC12345678; mã Peace "GEF29500023SN04" vẫn thành
  EF29500023; mã "C1234" vẫn báo lỗi BR-02 như cũ.
- [ ] AC-83 (hồi quy): Costsheet TCDN thường (AC-09 R2) cho cùng kết quả (không dùng hệ số vận hành); bộ tham số cũ hiện
  bảng hệ số vận hành với giá trị ban đầu.
**Bảng cone (2026-11-26)**
- [ ] AC-84 (BR-100 se chung): Cho mã EF27920021 (sợi ngang tick Se: DTY 150D/48F/1 400 T/M 3,02% và BR1 30D/6F/1
  400 T/M 0,59%), thì bảng cone có đúng 1 dòng gợi ý chi số "150D + 30D", SL = tổng SL 2 dòng Se Ngang, Gồm sợi ghi cả
  2; bảng chi phí có 1 dòng "Cone 1" với SL đó. (sửa 2026-12-02: cone ghi "150D + CB" thay vì "150D + 30D", vì BR1 30D/6F/1 là sợi carbon)
- [ ] AC-85 (BR-100 se riêng, nhiều cone): Cho 3 dòng Se Ngang sợi chính khác chi số (ví dụ 75D 21 kg, 150D 30 kg, 300D
  10 kg), thì bảng cone có 3 dòng theo đúng thứ tự, mỗi dòng đúng chi số và SL của dòng Se; 2 dòng Se cùng chi số và độ
  săn thì gộp 1 dòng cone, SL cộng lại. (sửa 2026-12-04 theo BR-159: ví dụ EF15690111 nay cho 1 dòng "75D/2", trước đây
  "75D"; xem AC-174)
- [ ] AC-86 (BR-100 spandex, cảnh báo): Cho Se Ngang TR 40/2 800 T/M và SPANDEX 40D 800 T/M, thì 1 dòng cone "40/2 + SP
  40"; cho sợi carbon cùng độ săn với 2 sợi chính, thì carbon gộp vào sợi khớp tỷ lệ nhất và có cảnh báo "Kiểm tra lại
  cone…" (không chặn gửi duyệt).
- [ ] AC-87 (BR-100 g, 4.14a): Sales sửa SL dòng cone thành 300 thì giữ 300 khi Se Ngang đổi; sales xóa 1 dòng gợi ý thì
  tính lại không tạo lại dòng đó; sales thêm 1 dòng cone thì dòng đó được tính tiền; dòng có SL mà trống chi số -> cảnh
  báo chặn như BR-22.
- [ ] AC-88 (BR-100 h, Screen 2, hồi quy): Phiếu không có dòng Se Ngang thì thẻ Ngành Dệt không có bảng cone và tiền
  cone = 0; costsheet lưu trước 2026-11-26 có cone 1 "150D" 388 kg mở ra thấy 1 dòng cone "150D" 388 kg và cùng tiền
  cone, cùng GP% như trước (kể cả khi không có Se Ngang); phiếu Đã duyệt mở ra kết quả không đổi.
- [ ] AC-89 (Screen 2, sửa 2026-11-27): Mở 1 phiếu Nháp, thì khối Thông tin đơn hiện sẵn Nhà máy nhuộm, Khách hàng,
  Mã vải, Số lượng đặt, Hình thức bán, Loại giá; các ô Thị trường, Loại đơn hàng, Style, Ngày giao, Ngày tính giá, Số
  OC, Lý do ngoại lệ độ co, Ghi chú nằm trong mục "Thông tin thêm" đang thu gọn; sửa 1 ô trong mục đó thì phiếu tính
  lại như trước.
- [ ] AC-90 (Screen 2, sửa 2026-11-27): Phiếu "Độ co thấp" chưa có lý do, thì mục "Thông tin thêm" tự mở và tiêu đề có
  "Độ co thấp – cần lý do"; phiếu Vải Nhuộm thì ô Giá mộc mua ngoài hiện ở hàng ô chính.
- [ ] AC-91 (Screen 2, sửa 2026-11-27): Không còn khung Chuỗi nhu cầu giữa trang; thẻ thứ 2 là "Chuỗi nhu cầu" với đúng
  các dòng và số như khung cũ (kể cả dòng "Sợi khách giao" / "Mộc khách giao" của phiếu gia công).
- [ ] AC-92 (Screen 2, sửa 2026-11-27): Phiếu Nháp: có dòng hướng dẫn 4 bước; tên thẻ Giá bán & lợi nhuận, Nhuộm, Ngành
  Dệt, Sợi, Tham số có ✏️; khung Thông tin đơn và các bảng sửa được có dải xanh "Nhập liệu"; Chuỗi nhu cầu có dải xám
  "Chỉ xem". Phiếu Chờ duyệt / Đã duyệt: không có dòng hướng dẫn, không có ✏️, không có nhãn "Nhập liệu".
- [ ] AC-93 (Screen 2, hồi quy 2026-11-27): Cùng 1 phiếu trước và sau đổi giao diện cho cùng Đơn giá, Giá vốn, Giá bán,
  GP%, OP%; mọi ô nhập cũ vẫn có và sửa được; Lưu nháp, Gửi duyệt, Lưu OC vẫn chạy; số cảnh báo trên tên thẻ vẫn đúng.
- [ ] AC-94 (UC-16 sửa 2026-11-27, Screen 2): Nhập giá ở 2 dòng liền nhau của Bảng sợi thì không phải chờ, Tổng chi phí
  sợi chưa đổi; bấm "Áp dụng & tính" dưới bảng thì phiếu tính lại và Tổng chi phí sợi đổi theo giá mới; nhập vào bảng
  rồi bấm Lưu nháp không bấm "Áp dụng & tính" thì số đã nhập vẫn được tính và lưu; đổi 1 ô lẻ (ví dụ Số lượng đặt) vẫn
  tự tính như trước.
- [ ] AC-95 (UC-47, BR-102): Trưởng team FS1 tick 3 phiếu Chờ duyệt của team FS1 và bấm "Duyệt các phiếu đã chọn" ->
  "Duyệt" thì cả 3 thành Đã duyệt, mỗi phiếu ghi người, lúc duyệt và lịch sử "Duyệt", thông báo "Đã duyệt 3
  costsheet."; nếu 1 trong 3 phiếu vừa bị người khác duyệt trước thì 2 phiếu kia vẫn được duyệt và có dòng "Không duyệt
  được <số> v<n>: Costsheet không ở trạng thái Chờ duyệt."
- [ ] AC-96 (BR-101): Phiếu GP% 10% với ngưỡng 12%, độ co 3%, sales sửa 2 tham số có ô Cần chú ý "GP dưới ngưỡng 12% ·
  Độ co 3% · Sửa 2 tham số" và GP% tô đỏ; phiếu không có điểm nào thì ô trống; hộp xác nhận duyệt liệt kê riêng phiếu có
  Cần chú ý nhưng vẫn duyệt được.
- [ ] AC-97 (BR-103): Phiên bản 2 của phiếu có v1 Đã duyệt giá bán 3,00 USD/m, GP% 20% và v2 giá 3,10 USD/m, GP% 22% thì
  hiện "3,0000 → 3,1000 USD/m" (USD 4 số lẻ, VND không số lẻ, như ô giá bán) và "20,00% → 22,00%"; phiên bản 1 để
  trống 2 ô này.
- [ ] AC-98 (Screen 3): Bảng Chờ tôi duyệt có đủ các cột theo đúng thứ tự mục Screen 3; Tiền sợi / Dệt / Nhuộm (đ/m)
  bằng số Chi phí/m TP của Chuỗi nhu cầu; phiếu Vải Nhuộm để trống Tiền sợi và Tiền Dệt.
- [ ] AC-99 (UC-22 trên bảng): Tick 1 phiếu, nhập lý do "Sai giá sợi" và bấm "Trả lại" thì phiếu thành Trả lại với lý
  do đó; bấm "Trả lại" khi lý do trống -> "Vui lòng nhập lý do trả lại."; tick 2 dòng thì không có nút Trả lại.
- [ ] AC-100 (UC-48, hồi quy): Tick 2 phiếu gia công Chờ duyệt và duyệt thì cả 2 Đã duyệt; Sales (không có quyền duyệt)
  không thấy nhóm Chờ tôi duyệt; các nhóm Bị trả lại, Đã duyệt chưa có OC, Giá sợi hết hiệu lực, Mã vải thiếu sợi vẫn như
  cũ; duyệt từng phiếu trong Màn hình 2 vẫn chạy.
- [ ] AC-101 (BR-20, file EF2551 TEST ROLL, sửa 2026-11-30): Dòng Se Filament "75D + CB", độ săn 400, với dòng "BẤM ĐỐT -
  CARBON" tốc độ 350, 28 cọc thì định mức Se = 21.765,7 đ/kg (bấm đốt 9,667 phút/kg, không chia hiệu suất); đổi tốc độ
  thành 300 thì định mức Se = 22.847 đ/kg (lệch ≤ 1 đ); dòng "75D" độ săn 600 (không CB) không có bấm đốt: 22.626 đ/kg.
- [ ] AC-102 (hồi quy, BR-62): Phiếu có ngày tính giá trước ngày hiệu lực của bộ định mức mới vẫn dùng tốc độ bấm đốt của
  bộ cũ; 4 costsheet thật của AC-09 với bộ định mức ban đầu (tốc độ 400) cho GP% / OP% lệch file không quá 0,04 điểm
  (chỉ do bấm đốt).
- [ ] AC-103 (UC-49, BR-104): Sales gửi duyệt costsheet v1 rồi bấm "Rút lại", ghi lý do "Sửa giá sợi", bấm "Rút lại" ->
  phiếu thành Nháp, vẫn v1, mọi ô giữ nguyên, sửa được; thẻ Lịch sử có dòng "Rút lại" với lý do đó; Trưởng team không còn
  thấy phiếu trong "Chờ tôi duyệt"; Sales gửi duyệt lại được.
- [ ] AC-104 (BR-104): Trưởng team duyệt phiếu trước khi Sales bấm "Rút lại" -> "Costsheet không ở trạng thái Chờ duyệt,
  không rút lại được.", phiếu vẫn Đã duyệt. Sales khác (không phải người lập) không thấy nút "Rút lại"; gọi thẳng thì
  "Chỉ người lập phiếu hoặc Phòng SO được rút lại."; SO rút lại được phiếu của người khác.
- [ ] AC-105 (UC-50): Phiếu gia công nhuộm Chờ duyệt, người lập bấm "Rút lại" -> "Đã rút phiếu gia công <số> về Nháp.",
  phiếu thành Nháp, sửa được; phiếu đã duyệt không rút được.
- [ ] AC-106 (hồi quy): Rút lại không bắt buộc lý do; Duyệt, Trả lại, Hủy, Tạo phiên bản mới, Lưu OC vẫn như cũ; phiếu
  phiên bản 2 rút lại rồi gửi lại vẫn được duyệt tự động khi giá không đổi (BR-35).
- [ ] AC-107 (BR-105): Costsheet TCDN, chọn Nguyên liệu nhuộm Poly, cấp màu White -> thẻ Nhuộm hiện "Quy trình chuẩn:
  Chuẩn Bị-CPB-Ageing room 1-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói"; đổi sang Cotton/Poly -> dòng đổi thành chuỗi
  có Kuster - Ageing room 3 - Suse 3; chọn Blended -> vẫn một dòng.
- [ ] AC-108 (BR-105): Yarn dyed (ô bộ định mức trống) -> "Chuẩn Bị-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói"; chưa chọn nguyên liệu -> không có dòng; nhà máy HCM ->
  nhãn "Quy trình chuẩn" giá trị "—"; phiếu gia công nhuộm TCDN, Chi tiết dòng Nylon -> hiện chuỗi của Nylon.
- [ ] AC-109 (hồi quy): Chi phí nhuộm, GP%, OP% của costsheet và phiếu gia công không đổi so với trước mở rộng; phiếu cũ
  mở lại tự hiện dòng Quy trình chuẩn.
- [ ] AC-110 (UC-52, UC-53, BR-106): SO tải file KHĂN -VẢI-GC 2026.xlsx -> xem trước 2 sheet, ~2.740 dòng, 283 mã hàng,
  không có tên công đoạn chưa ghép được; bấm "Lưu quy trình ngành" -> "Đã lưu quy trình ngành: …"; file không có
  cột ArticleName -> "File quy trình ngành không có sheet nào đủ cột ArticleName và Proces.", không lưu gì.
- [ ] AC-111 (BR-107): costsheet TCDN mã vải EF33290225 -> Process reference hiện chuỗi "Pretreatment - CPB - … - Tenter -
  Inspection, Packing"; mã vải EF34330025 (file ghi EF34330025YU194BS) cũng tìm thấy; Số OC KDV20-SX-LO-1225-6999.1 -> chỉ
  quy trình của OC đó; mã không có trong file -> "Chưa có quy trình của ngành cho mã này."; nhà máy HCM -> không có dòng.
- [ ] AC-112 (BR-107): mã SQ00010024SQ21S không có OC -> 2 quy trình (Rapid / High Pressure Dyeing), mới nhất trước, mỗi
  dòng có số lần, OC và ngày gần nhất.
- [ ] AC-113 (UC-55, BR-108, BR-109): costsheet Poly, Process reference "Pretreatment - CPB - Ageing - Suse - High Pressure
  Dyeing - Scutchar - Drying - Tenter - Coating - Cire - Inspection, Packing" -> bấm nút: bảng Công đoạn ngoài quy trình
  thêm Coating, Cire (Drying và Tenter đều là bước Dry của Quy trình chuẩn); thông báo "Đã thêm 2 công đoạn…"; bấm lần nữa -> "Không có công đoạn nào cần thêm."; dòng
  Sales nhập trước vẫn còn; chưa lưu cho tới khi bấm Lưu nháp.
- [ ] AC-114 (BR-109, Màn hình 8): dòng phiếu gia công mã TL2063-HM, quy trình có "Coating - Coating 2" -> một dòng Coating
  với Số lần xử lý thêm 1; quy trình có Wicking -> Tính năng đặc biệt thêm "Wicking".
- [ ] AC-115 (hồi quy): chưa tải file nào -> thẻ Nhuộm như trước (dòng Process reference ghi "Chưa có quy trình của ngành
  cho mã này."); chi phí nhuộm, GP%, OP% của mọi phiếu không đổi khi chưa bấm nút; người chỉ xem không thấy nút.
- [ ] AC-116 (UC-56, BR-110): tài khoản chỉ có vai trò Ngành Nhuộm TCDN thấy menu "Ngành", thấy costsheet TCDN Chờ duyệt
  / Đã duyệt / Đã chốt đơn và dòng phiếu gia công TCDN; không thấy phiếu HCM, phiếu Nháp, phiếu Mộc; không thấy nút sửa phiếu.
- [ ] AC-117 (BR-112): costsheet TCDN Poly có OC trùng dòng file OC "Poly / Dark / … Drying - Tenter - Coating - Cire …",
  Sales nhập Soaping -> chỗ lệch "Thiếu: Coating, Cire" và "Dư: Soaping"; file OC dòng chỉ có OC (các cột khác trống) ->
  "Không có dữ liệu để so, ngành tự kiểm theo số Sales nhập."; HCM khác cấp màu -> "Cấp màu: ngành Đậm, Sales Nhạt".
- [ ] AC-118 (UC-57, UC-58, BR-111, BR-113): ngành Duyệt -> Trạng thái ngành Đã duyệt, phiếu giữ Chờ duyệt, người duyệt vẫn
  duyệt được; ngành Từ chối phiếu Chờ duyệt -> phiếu Trả lại với lý do "Ngành Nhuộm TCDN từ chối: …"; Sales sửa, gửi duyệt
  lại -> phiếu về "Chờ kiểm"; từ chối phiếu Đã duyệt -> phiếu giữ Đã duyệt, Sales thấy ở "Ngành yêu cầu".
- [ ] AC-119 (UC-59, UC-60, BR-115, BR-118): tìm OC chưa có phiếu -> "Chưa có phiếu nào mang OC này"; gửi yêu cầu với Sales
  gợi ý theo khách hàng -> Sales thấy ở Việc chờ tôi; Sales tạo costsheet có OC đó và gửi duyệt -> yêu cầu "Sales đã hoàn
  thiện", ngành thấy và mở được phiếu; gửi lần 2 cùng OC -> "OC … đã có yêu cầu đang chờ Sales (…)".
- [ ] AC-120 (UC-61, UC-62, BR-114, BR-116): file OC 5 dòng (3 OC có phiếu, 1 OC phiếu Nháp, 1 OC không có) -> ghép được
  3, chưa ghép được 2 với lý do đúng; file không có cột OC -> "File OC không có cột OC.", không lưu gì.
- [ ] AC-121 (UC-63, BR-117): 3 dòng ghép được, tick Từ chối 1 dòng không lý do -> "Dòng 1: vui lòng nhập lý do từ chối.",
  không đổi gì; có lý do -> "Đã duyệt 2 phiếu, từ chối 1 phiếu."; dòng đã duyệt trước đó không đổi.
- [ ] AC-122 (Màn hình 2, 8, 3): phiếu hiện dòng "Kiểm của ngành"; phiếu gia công có cột "Ngành" theo dòng; Xuất Excel F-12
  đúng các cột đang xem.
- [ ] AC-123 (hồi quy): Duyệt / Trả lại / Chốt đơn của Sales, Process reference, nút lấy công đoạn, chi phí nhuộm, GP%,
  OP% của mọi phiếu không đổi; người không có vai trò ngành không thấy nhóm "Ngành"; file F-10 cũ vẫn tải được.
- [ ] AC-124 (UC-65, BR-120, BR-122): ngành Nhuộm TCDN tải file 3 OC (2 OC có costsheet TCDN đã duyệt, 1 OC không có
  phiếu nhưng file có 8 cột đ/m) -> 3 dòng; dòng có phiếu lấy đúng 7 khoản đ/m dòng "Nhuộm" của phiếu; thành tiền = sản
  lượng × đ/m; dòng không có phiếu dùng đ/m của file, nguồn "File ngành".
- [ ] AC-125 (BR-120): OC không có phiếu và file không có đ/m -> đơn giá 0, "Chưa có đơn giá", có trong bảng OC chưa có đơn
  giá; file thiếu cột Sản lượng -> "File sản lượng thiếu cột OC hoặc Sản lượng.", không lưu gì.
- [ ] AC-126 (BR-121, BR-122): costsheet FS2 Gia công nhuộm -> loại hàng "FS2-GC", chênh lệch = sản lượng × (giá bán đ/m −
  tổng đ/m nhuộm); phiếu gia công nhuộm -> "FS2-GC" theo team, chênh lệch theo đơn giá nhận GC của dòng; costsheet FS1 Vải
  Thành Phẩm -> "FS1"; ô tổng BCDT_SO đúng tổng các dòng.
- [ ] AC-127 (BR-120, Dệt HCM): ngành Dệt HCM: costsheet có phần dệt -> đ/m = Se + Dệt; costsheet Vải Nhuộm không vào báo cáo Dệt.
- [ ] AC-128 (BR-123): USD = VND / tỷ giá tháng; chưa có tỷ giá -> USD trống + "Chưa có tỷ giá tháng …".
- [ ] AC-129 (BR-124, UC-67): chốt tháng -> không tải lại / tính lại được ("Báo cáo tháng … đã chốt, không tính lại được."); Sales
  sửa phiếu sau đó, báo cáo vẫn giữ số cũ; xuất Excel có sheet chi tiết + BCDT_SO đúng tiêu đề.
- [ ] AC-130 (BR-119, hồi quy): ngành chỉ thấy báo cáo của mình; Duyệt giá ngành, tính giá, các màn hình cũ không đổi.
- [ ] AC-131 (BR-125): tài khoản Ngành Dệt HCM thấy costsheet Vải Thành Phẩm / Mộc Chờ duyệt trở đi (cả HCM và TCDN), không
  thấy phiếu Vải Nhuộm, Gia công nhuộm, phiếu gia công nhuộm; phiếu Vải Thành Phẩm hiện 2 dòng "Kiểm của ngành" (Dệt, Nhuộm).
- [ ] AC-132 (BR-126): file OC Dệt "Se - Mắc - Cone - Dệt - Kiểm" cho phiếu không có dòng Se nhưng có tick Hồ -> "Thiếu: Se",
  "Dư: Hồ" (cone theo phiếu); thông số vải trên phiếu khác mã vải -> dòng "Thông số vải khác dữ liệu mã vải: …".
- [ ] AC-133 (BR-125): ngành Dệt từ chối phiếu Chờ duyệt -> Trả lại "Ngành Dệt HCM từ chối: …"; yêu cầu Sales số
  YC-DET-…; báo cáo doanh thu Dệt gửi được yêu cầu Sales cho OC chưa có đơn giá.
- [ ] AC-134 (UC-69, UC-70, BR-127, BR-128): tải file `EF2551 TEST ROLL- TCDN (Official) 2026 07 01.xlsm` (đã điền
  khách hàng có trong danh mục), Loại giá FOB -> app nhận TCDN; tạo phiếu Nháp v1 có mã vải EF25510120, 300 m, Thị trường
  Nội Địa, Loại đơn Thí Nghiệm, Hình thức bán Mộc, ngày tính giá 11/09/2026, 3 dòng sợi dọc + 3 dòng sợi ngang có giá như
  file; tick Se / Hồ, bảng Se, bảng cone do app tự xác định (sửa 2026-12-02 vòng 3); phiếu đứng tên người tải.
- [ ] AC-135 (BR-129): file thiếu khách hàng, hoặc khách hàng không có trong danh mục -> báo lỗi đúng ô, không tạo phiếu.
- [ ] AC-136 (BR-129): file có sợi không có trong mã vải (hoặc thiếu 1 sợi của mã vải) -> báo lỗi dòng sợi, không tạo phiếu.
- [ ] AC-137 (BR-127): file không có sheet CostSheet -> "File không đúng mẫu tính giá vải dệt (không có sheet CostSheet)."
  (sửa 2026-12-03: và không có trang nào có tiêu đề tính giá)
- [ ] AC-138 (BR-130, UC-71): sau khi tạo, phiếu có phần "So sánh với file Excel" với các dòng Sợi + tiêu hao, Se, Dệt,
  Nhuộm, Giá vốn, Giá bán, GP %; mở lại phiếu vẫn thấy; tạo phiên bản mới / sao chép thì bản mới không có phần này.
- [ ] AC-141 (BR-86 sửa 2026-12-03): Cho các dòng sợi dọc tick Se TC 45/1 (tên mã vải TC 45/2 … 800T/M) 466 kg, TC 45/2 466 kg,
  WHITE CACBON 20D/3F/1 400T/M 11 kg, DTY 75D 400T/M 44 kg, DTY 150D 400T/M 6.000 kg, VFY 120D/48F/1 (mã vải …/2 600T/M)
  12 kg, thì dòng Se gợi ý là "45/2" 800 932 kg, "75D + CB" 400 55 kg, "150D" 400 6.000 kg, "120D" 600 12 kg; sợi carbon
  không có sợi chính cùng độ săn thì vẫn là dòng "20D + CB" riêng; sợi TR 60/1 (mã vải TR 60/2) -> "60/2".
- [ ] AC-142 (BR-129 sửa 2026-12-03): file ghi khách hàng "Shikibo", danh mục có "SHIKIBO GROUP" -> phiếu lấy "SHIKIBO GROUP"
  và có điểm bất thường nhóm "Khách hàng"; ghi "Sunwell" khi danh mục có 2 tên chứa "SUNWELL" -> lỗi "khớp nhiều tên",
  không tạo phiếu; ghi "ICHIMURA SANGYO" (trùng tên, khác hoa thường) -> không có điểm bất thường (như trước).
- [ ] AC-143 (BR-127 sửa 2026-12-03): file chỉ có trang "TAIWAN" mang tiêu đề tính giá -> đọc trang đó; file có 2 trang
  "TAIWAN", "THẾ KỶ" -> báo "File có 2 trang tính giá: TAIWAN, THẾ KỶ. Chọn trang cần tải rồi bấm Kiểm tra file." và hiện ô
  "Trang tính giá"; chọn "THẾ KỶ" rồi kiểm tra lại -> đọc số của trang "THẾ KỶ".
- [ ] AC-144 (BR-127 sửa 2026-12-03): file gia công nhuộm (trang "Input" tiêu đề "BẢNG NHẬP THÔNG TIN ĐƠN HÀNG GIA CÔNG
  NHUỘM…") -> báo "File là mẫu tính giá gia công nhuộm, chưa nhận ở đây…".
- [ ] AC-145 (BR-127 sửa 2026-12-03): file mẫu cũ (ô B3 "CẬP NHẬT: 28/09/2023") -> báo "File dùng mẫu tính giá cũ (cập nhật
  28/09/2023), chưa nhận…"; mẫu "CẬP NHẬT: 28/04/2026" vẫn đọc bình thường (hồi quy).
- [ ] AC-140 (BR-131): file EF2551 có cone "75D" và "75D + CB" trong khi app gợi ý khác -> điểm bất thường nhóm Cone ghi "Trong file" và "App dùng"; file có S&A khác bộ tham số -> phiếu dùng S&A của file và có điểm bất thường nhóm Tham số; có bất thường vẫn tạo được phiếu nháp và mở lại phiếu vẫn thấy danh sách.
- [ ] AC-139 (hồi quy): "Tạo costsheet" tay, tính giá, gửi duyệt, duyệt ngành và báo cáo doanh thu không đổi; phiếu tạo từ
  file sửa / gửi duyệt như phiếu tạo tay.
- [ ] AC-51 (hồi quy): 4 costsheet thật của AC-09 cho cùng GP% / OP% như trước; phiếu đã lưu trước mở rộng hiển thị
  không đổi; Cone chi số "150D" cho cùng định mức như trước.
- [ ] AC-38 (UC-28): Xuất Excel theo bộ lọc, file có đúng số dòng và các cột của Màn hình 1.
- [ ] AC-39 (UC-30): Cho phiếu bị trả lại, thì sales lập phiếu thấy phiếu trong "Bị trả lại".
- [ ] AC-40 (UC-12): Cho file Data_clean, thì chỉ thêm khách hàng FS1 / FS2, bỏ dòng "TEAM FORECAST" và tên trùng.
- [ ] AC-146 (UC-72, UC-73, BR-132): SO tải sheet "Don gia HC" của file `[BÁO GIÁ TCDN] - BÁO GIÁ HÓA CHẤT.xlsx`, tỷ giá
  25.594 -> ALBATEX PS-35 147.712 VND -> 147.712 đ/kg; SYNOLON BLACK AK NB 32 (loại tiền trống, < 500) -> USD -> 819.008 đ/kg;
  26 dòng chưa có đơn giá bị bỏ qua kèm cảnh báo; 2 tên trùng dùng dòng đầu kèm cảnh báo; tải file mẫu thì cột Loại tiền đã
  điền VND / USD; đổi Loại tiền của 1 dòng thành VND rồi tải lại -> dòng đó không nhân tỷ giá.
- [ ] AC-147 (UC-75, BR-133, BR-137): tải F-17 với bảng đơn giá của AC-146 -> CT-390 (ILKWANG, CM60/2 X CM16 PLAIN, PU 2
  TIME) có 2 lớp keo: lớp 1 = 3.349,29 đ/m, lớp 2 = 5.374,77 đ/m (có 41,52 g/m JS-177T × 78,358 đ/g = 3.253,03), tổng
  **8.724,07 đ/m** (file ghi 5.471,03); CT-306 = 9.065,58 (file 7.786,39); CT-385 = 1.409,86 (file 1.010,18); mã các dòng
  giữ như file (CT-001…); 3 dòng này nằm trong bảng "khác giá file"; các mã Coating còn lại bằng giá file (± 0,01).
- [ ] AC-148 (BR-134): BD-001 (SJ94, LPBI, khổ 60 inch, 12 g/m2, T-233 1 phần) -> gam keo / m 18,288, giá 2.275,54 đ/m như
  file; đổi khổ thành 58 inch -> 2.199,68 đ/m.
- [ ] AC-149 (BR-135, BR-142): SA-001 (YU186, chưa có số yard vải cho 100 lít) -> "Chưa đủ toa", không có trong ô chọn của
  Sales, gửi duyệt báo "Santa SA-001: chưa có số yard vải cho 100 lít."; nhập 1.200 yard, 20 g/l Isol-ASF82 -> giá = 100 ×
  20 ÷ 1.200 ÷ 0,9144 × 1,03 × 58 = 108,89 đ/m (với đơn giá Isol-ASF82 58.000 đ/kg).
- [ ] AC-150 (BR-136, UC-80, UC-81): danh sách lọc tên SY "SN04" chỉ hiện các dòng SN04; Sales chỉ thấy dòng Đã duyệt. DB-002 (Toyobo, EF15690111, Hút Ẩm, Nhuộm) = 426 đ/m; phiếu Báo giá cho Sales với CT-390,
  tỷ giá 25.930 -> 8.724,07 đ/m, 0,3364 USD/m, 7.977,29 đ/yard, 0,3076 USD/yard; Xuất Excel đúng các cột F-18.
- [ ] AC-151 (BR-138, BR-137, UC-76..UC-78): người báo giá hóa chất sửa CT-390 (Đã duyệt) -> phiên bản 2 Nháp, Sales vẫn
  chọn được giá phiên bản 1; gửi duyệt -> Trưởng ngành thấy ở Việc chờ tôi; người báo giá bấm "Duyệt" -> "Chỉ Trưởng ngành
  TCDN được duyệt báo giá."; trưởng ngành duyệt -> Sales thấy giá phiên bản 2; "Ngưng dùng" -> Sales không chọn được nữa.
- [ ] AC-152 (BR-139, UC-79): SO lưu bảng đơn giá mới (JS-177T tăng 10%) -> CT-390 Đã duyệt vẫn 8.724,07; "Tính lại theo giá
  mới" hiện Giá đang duyệt 8.724,07, Giá theo bảng mới (cao hơn), Chênh lệch, % và tạo phiên bản Chờ duyệt; sau khi duyệt,
  costsheet Nháp đã chọn CT-390 hiện nhắc "CT-390 có giá mới <x> đ/m …", bấm "Dùng giá mới" thì cập nhật; costsheet Đã duyệt
  giữ 8.724,07.
- [ ] AC-153 (BR-140, UC-82, UC-83): báo giá từng mặt hàng mật độ 106 / 128 (co 17,19%), công đoạn Pretreatment 45 phút /
  1.000 m (công đoạn costsheet Chuẩn Bị, tiêu hao 0, chia co) -> 6 khoản = 3.222,22 × 45 ÷ 1.000 ÷ (1 − 0,171875) = **175,09
  đ/m** (file TL1878.04.14 ghi 182,39 vì chia thêm 4% gõ tay); công đoạn Santa (Phụ trợ, tiêu hao 1%) không chia co; công
  đoạn Coating chọn CT-390 -> hóa chất = 8.724,07 ÷ (1 − 1%) = 8.812,19 đ/m; hóa chất bảng = lượng ÷ sản lượng × đơn giá của bảng
  đơn giá hóa chất (ví dụ NaOH 36 kg / 1.000 m × 4.170 đ/kg = 150,12 đ/m) trước khi chia co / tiêu hao.
- [ ] AC-154 (BR-141, UC-84): "Xuất Excel" 1 báo giá ra file F-19 có bảng công đoạn, dòng Tổng và bảng hóa chất; báo giá không có công đoạn -> "Báo giá chưa có công đoạn nào."; có hóa chất không có trong bảng đơn
  giá -> không gửi duyệt được ("Còn hóa chất chưa có đơn giá: <tên>."); bản Đã duyệt sửa lại -> phiên bản 2, kết quả bản 1
  giữ nguyên dù bộ định mức đổi.
- [ ] AC-155 (UC-85, BR-142): costsheet TCDN mã vải EF29500023 (tên SY SN04), khách hàng ICHIMURA, công đoạn Coating ->
  "Chọn giá" gợi ý SN04 đầu tiên, khách hàng có ICHIMURA và "Tất cả khách hàng"; chọn 1 mã -> giá hóa chất điền, hiện mã và
  ngày; sửa giá -> phải nhập lý do, người duyệt thấy dòng "Sửa giá hóa chất…"; tên SY không có giá -> "Chưa có giá cho tên
  hàng SN04. Bấm "Yêu cầu báo giá"…"; lần sau mã vải này gợi ý tên SY đã chọn.
- [ ] AC-156 (UC-86, BR-143): costsheet TCDN chọn báo giá từng mặt hàng Đã duyệt -> Chi phí phát sinh có 7 khoản bằng tổng
  của báo giá, tên "BGMH-… <mã hàng>"; phiếu gia công nhuộm TCDN chọn cho 1 dòng -> "Báo giá riêng từng mặt hàng" bằng 7 khoản
  đó và dòng tính như BR-93.
- [ ] AC-157 (UC-87, UC-88, UC-89, BR-144): Sales gửi yêu cầu báo giá Hóa chất từ dòng Coating -> số YCBG-2026-00001, ngành
  người báo giá hóa chất thấy (người báo giá quy trình không thấy); gửi duyệt costsheet -> "Phiếu còn yêu cầu báo giá
  YCBG-2026-00001 chưa có giá…"; ngành lập CT mới, trưởng ngành duyệt -> yêu cầu "Đã có giá", costsheet Nháp tự có giá và
  lịch sử "Ngành TCDN báo giá CT-…"; gửi duyệt được. Yêu cầu Quy trình đi tới người báo giá quy trình; "Từ chối" -> Sales
  thấy lý do ở Việc chờ tôi.
- [ ] AC-158 (BR-146): tải F-17 -> "E-LAND WORLD" ghép được "ELAND WORLD" của danh mục (bỏ dấu gạch / dấu cách); "TENLONG"
  không tự ghép với "TENGLONG" (khác chữ) mà vào bảng chọn (sửa 2026-12-03 khi triển khai); "TEST" không ghép được -> bảng "Khách hàng chưa ghép được", lưu báo "Còn 1 tên khách hàng chưa ghép được…"; chọn "Tất cả
  khách hàng" rồi lưu được.
- [ ] AC-159 (4.5.14, F-05): bộ định mức đang hiệu lực có bảng đơn giá theo phút 34 dòng (Pretreatment 2.784,40 …); file F-05
  13 sheet cũ vẫn tải được và giữ bảng này; file mẫu có sheet `NhuomTCDN_DonGiaPhut`.
- [ ] AC-161 (BR-147): bài thuốc EF23700219 Navy/White 2409052-00-0-A-00 (Nhuộm tiêu chuẩn-Poly-Dark, 250 g/m) với đơn giá
  hóa chất của file -> thuốc nhuộm + trợ chất 2.553,1 (như file), CPB Poly theo bộ định mức đang dùng (4.5.11: 594,65; file lấy
  578,8 từ trang HC CPB Tenter riêng), Suse 7,7 -> **3.155,4 đ/m** (sửa 2026-12-03 khi thử file thật: ô AC3 của file 3.726,0
  vì SUMIFS cộng mọi dòng cùng tên quy trình, kể cả của bài thuốc khác; app tính riêng từng bài thuốc); Kaya
  Yellow 3RL-ED 0,255 % cao áp -> 0,00070125 kg/m; NaOH 5 g/l cao áp -> 0,01375 kg/m. Costsheet TCDN mã vải EF23700219 chọn
  Phẩm nhuộm đặc biệt -> "Chọn giá" có TN-001, chọn thì ô Giá hóa chất thuốc nhuộm = giá của TN-001.
- [ ] AC-160 (hồi quy đợt 2): costsheet / phiếu gia công đã lưu trước 2026-12-03 và phiếu mới gõ tay giá hóa chất (không chọn
  mã) cho đúng số như trước; phiếu HCM không có nút "Chọn giá"; 4 costsheet thật của AC-09 cho cùng GP% / OP%; duyệt giá
  ngành, báo cáo doanh thu, tải costsheet từ Excel không đổi.
- [ ] AC-162 (BR-148 E-01, E-02, BR-149): Sales team FS1 gửi duyệt costsheet -> trưởng team FS1 và trưởng đơn vị (có email)
  nhận 1 email "[Tính giá vải dệt] Costsheet <số> v1 chờ duyệt" có số phiếu, mã vải, khách hàng, đơn giá, GP% và đường dẫn;
  Sales lập phiếu không nhận; trưởng team FS2 không nhận. Trưởng team trả lại với lý do "Sai giá sợi" -> Sales nhận email "bị
  trả lại" có lý do. Phiên bản 2 được Duyệt tự động -> không có email E-01.
- [ ] AC-163 (E-03, E-04): gửi duyệt phiếu gia công nhuộm -> người duyệt nhận email; duyệt nhiều phiếu một lần (UC-48) -> mỗi
  người lập nhận 1 email cho mỗi phiếu của mình.
- [ ] AC-164 (E-05, E-06, BR-115 sửa): ngành Nhuộm TCDN từ chối phiếu Chờ duyệt -> Sales nhận đúng 1 email (E-05, không có
  E-02) có ngành và lý do; ngành gửi yêu cầu Sales "Tính giá cho OC" -> Sales nhận email E-06; yêu cầu vẫn hiện ở Việc chờ tôi
  và F-12 như trước.
- [ ] AC-165 (E-07, E-08): Sales gửi yêu cầu báo giá loại Hóa chất -> 2 người báo giá hóa chất nhận email, người báo giá
  quy trình không nhận; ngành "Dùng giá có sẵn" -> Sales nhận email "Đã có giá" có mã và giá.
- [ ] AC-166 (E-09, E-10): người báo giá gửi duyệt 3 dòng báo giá một lần -> Trưởng ngành TCDN nhận 1 email liệt kê 3 dòng;
  trưởng ngành duyệt 2 dòng của 2 người lập khác nhau -> mỗi người lập nhận 1 email.
- [ ] AC-167 (E-11): SO lưu bảng đơn giá hóa chất mới -> người báo giá hóa chất và trưởng ngành nhận email có số báo giá sẽ đổi
  giá khi tính lại.
- [ ] AC-168 (BR-155): ngành Nhuộm TCDN "Kiểm tra" file sản lượng -> không có email; "Lưu báo cáo" tháng 11/2026 -> người của
  ngành TCDN, trưởng đơn vị, SO nhận email có 5 ô tổng và file `BCDT-…-T11-2026.xlsx`; ngành Dệt HCM không nhận; lưu lại lần
  nữa -> tiêu đề "– cập nhật lần 2"; "Chốt tháng" -> không có email. (sửa 2026-12-28, BR-229: xem AC-310)
- [ ] AC-169 (BR-154): thử với giờ chọn sẵn: thứ Hai 01/12/2026 7:30 -> người có 3 việc nhận 1 email "… 3 việc", người không
  có việc không nhận; thứ Bảy 06/12/2026 và một ngày lễ trong 4.8 -> không ai nhận; cùng ngày chạy 2 lần -> chỉ 1 email.
- [ ] AC-170 (UC-94, BR-156): phiếu "Báo giá cho Sales" -> "Gửi email" chọn 1 người + gõ "khach@abc.com; sai-dia-chi" -> báo
  "Email "sai-dia-chi" không đúng dạng…"; sửa rồi gửi -> email có file giống file tải về, 4.38 có 1 dòng E-14.
- [ ] AC-171 (BR-150, BR-152, UC-96): chưa có hộp thư chung và người bấm chưa điền "Email của tôi" -> gửi duyệt costsheet vẫn
  thành Chờ duyệt, thông báo vàng "Đã lưu, nhưng chưa gửi được email: …"; Lịch sử email có dòng "Không gửi được"; sau khi có
  hộp thư, "Gửi lại" -> dòng mới "Đã gửi", tiêu đề có "(gửi lại)".
- [ ] AC-172 (UC-91, BR-149, UC-90): Sales tắt E-13 -> không nhận email buổi sáng nhưng vẫn nhận E-02; người chưa có email
  không nhận, có tên ở bảng "Chưa có email" của Màn hình 16 và ở cột skipped của 4.38; Sales mở Màn hình 17 chỉ thấy email
  của mình; gõ email "abc" -> báo lỗi BR-153.
- [ ] AC-173 (hồi quy email): mọi việc cũ (gửi duyệt, duyệt, trả lại, từ chối, yêu cầu, báo giá, lưu báo cáo) cho đúng trạng
  thái, số và thông báo như trước (chỉ thêm dòng về email); mọi tiêu chí AC-01..AC-161 vẫn đạt.
**Sợi ngang se chung nhiều sợi (2026-12-04)**
- [ ] AC-174 (BR-159, BR-100): Cho phiếu mới mã EF15690111 (sợi ngang EC 75D/48F/1 và EY 75D/24F/1, cùng 400 T/M, tỷ lệ bằng
  nhau, mỗi dòng 100%), khi Tính lại, thì bảng dòng Se có đúng 1 dòng Ngang chi số "75D/2", độ săn 400, SL = tổng 2 sợi; bảng
  cone có 1 dòng "75D/2" cùng SL; đầu thẻ Ngành Dệt có nhắc "Sợi ngang …, … được coi là se chung thành 1 sợi 75D/2…".
- [ ] AC-175 (BR-159 tên giống nhau): Cho mã EF22880018 (EY 150D/48F/1 FD – 400T/M hai dòng, tỷ lệ bằng nhau), thì 1 dòng Se
  Ngang "150D/2" và cone "150D/2".
- [ ] AC-176 (BR-159 d, hồi quy): Mã có sợi ngang TC 45/2 chia 2 dòng 50% (ví dụ EF21620017) vẫn cho 1 dòng Se
  "45/2" và cone "45/2" như trước; 2 sợi ngang cùng chi số, cùng độ săn nhưng tỷ lệ chênh từ 10% trở lên vẫn cho kết quả như
  trước (1 dòng chi số 1 sợi), không có dòng nhắc.
- [ ] AC-177 (BR-159 e): Cho mã EF27990121 (DTY 75D/36F/2 và HICOOL 75D/48F/2, cùng 400 T/M, tỷ lệ bằng nhau), thì dòng Se
  Ngang giữ như trước ("75D", theo BR-86; tên sợi mua là /1, tên trong dữ liệu mã vải là /2) và đầu thẻ Ngành Dệt có
  nhắc "Kiểm tra se chung…" (không chặn gửi duyệt).
- [ ] AC-178 (BR-159 chỉ sợi ngang): 2 sợi dọc cùng chi số, cùng độ săn, tỷ lệ bằng nhau cho dòng Se Dọc như trước.
- [ ] AC-179 (BR-159 g): Phiếu Đã duyệt CS-TOYO-2026-00013 mở ra vẫn Se "75D/2" và cone "75D" như đã lưu, cùng giá vốn; phiếu
  Nháp sales đã sửa dòng Se giữ nguyên; phiếu Nháp còn dòng gợi ý "75D" của EF15690111 thì lần tính sau thành "75D/2".
- [ ] AC-180 (hồi quy): AC-57, AC-62, AC-84, AC-86..AC-88, AC-141 vẫn đạt (sợi carbon, spandex, sợi dọc, phiếu cũ không đổi).
- [ ] AC-181 (BR-27, thêm 2026-12-08): Phiếu Vải Thành Phẩm 10.000 m, tiêu hao nhuộm 4%, độ co 8%, %B/C mộc 5%, %B/C TP 4%,
  giá thanh lý TP B/C 5.000 đ/m: Số mét B/C bán được ≈ 1.037,4 m (mộc B/C ≈ 620,7 m + TP B/C ≈ 416,7 m), Thanh lý B/C ≈
  5.187.079 đ (cách cũ ≈ 12.074.911 đ) — khớp file Excel 2026 12 08 với cùng số liệu; Chuỗi nhu cầu dòng Thanh lý B/C ghi
  ≈ 1.037,4 m.
- [ ] AC-182 (BR-27, hồi quy): Phiếu Mộc có giá thanh lý > 0: Thanh lý B/C và giá vốn bằng đúng cách tính cũ.
- [ ] AC-183 (BR-27): Phiếu Vải Nhuộm có giá thanh lý > 0: Thanh lý B/C = (Số mét TP cần − số mét đặt) × giá, không trừ phần
  tiêu hao nhuộm và độ co. Phiếu Gia công dệt / Gia công nhuộm: Thanh lý B/C vẫn = 0.
- [ ] AC-184 (BR-160): Thẻ Sợi, nhập Thuế 5% cho 1 dòng sợi: Tiền thuế (đ) = Lượng sợi × giá × 5%; Thành tiền tăng đúng số đó;
  tiền bán sợi cặn không đổi; Chuỗi nhu cầu dòng Chi phí Sợi ghi "trong đó thuế …"; dòng không nhập thuế = 0%.
- [ ] AC-185 (BR-160): Nhập Thuế 100 hoặc số âm: app báo "Thuế (%) của sợi <tên sợi> phải từ 0 đến dưới 100." và không lưu.
- [ ] AC-186 (BR-128 b, BR-130): Tải file mẫu TCDN 2026 12 08 có Thuế 5% ở 1 dòng sợi dọc và 3% ở 1 dòng sợi ngang: phiếu
  nháp có đúng thuế từng dòng; bảng so sánh phần "Sợi + tiêu hao" khớp file (chênh ≈ 0). Làm lại với mẫu HCM 2026 12 08:
  đọc đúng cột N. File mẫu 2026 07 01 (không có cột thuế) vẫn tạo phiếu, thuế = 0%. Ô N có 120% -> lỗi
  "Ô N<dòng>: thuế (%) của sợi <tên> phải từ 0 đến dưới 100." và không tạo phiếu.
- [ ] AC-187 (BR-39, BR-160): Phiếu Đã duyệt tạo trước 2026-12-08 mở ra vẫn đúng giá vốn cũ, cột Thuế = 0%; sao chép phiếu
  có thuế 5% -> phiếu mới giữ 5%.
- [ ] AC-188 (hồi quy): các bài kiểm tra đã có (AC-15, AC-57, AC-62, các AC tải Excel AC-1xx với file 2026 07 01) vẫn đạt.
- [ ] AC-189 (BR-161, UC-69, UC-70): file F-15 để trống ô E4 -> "Kiểm tra file" không có lỗi khách hàng, hiện ô "Khách
  hàng"; nút "Tạo phiếu nháp" khóa cho tới khi chọn "Ichimura Sangyo"; phiếu tạo ra có khách hàng "Ichimura Sangyo".
- [ ] AC-190 (BR-161): ô E4 "ABC Co" (không có trong danh mục) -> không lỗi; tạo với khách đã chọn -> điểm bất thường
  "Khách hàng | Tên khách hàng trong file chưa có trong danh mục | ABC Co | Ichimura Sangyo". Tạo mà chưa chọn khách
  -> "Vui lòng chọn khách hàng trước khi tạo phiếu."
- [ ] AC-191 (hồi quy BR-129): ô E4 "ichimura sangyo" -> dùng luôn "Ichimura Sangyo", không hỏi; các lỗi khác (mã vải
  không có, thiếu Thị trường) vẫn chặn tạo phiếu.
- [ ] AC-192 (BR-162): Màn hình 9 ngành Nhuộm TCDN, tick "Mở" ở dòng costsheet -> Màn hình 2 của phiếu đó; ở dòng phiếu gia
  công dòng 2 -> Màn hình 8 của phiếu đó, khung duyệt chọn sẵn dòng 2.
- [ ] AC-193 (BR-163, UC-100): mở từ Màn hình 9 phiếu đang chờ kiểm, bấm "Duyệt" -> "Đã duyệt phần Nhuộm TCDN của
  <số phiếu>.", về Màn hình 9, dòng đó sang "Đã kiểm". Phiếu khác: lý do "abc" + "Từ chối" -> "Vui lòng nhập lý do từ chối
  (ít nhất 5 ký tự)."; lý do "Sai quy trình Coating" -> phiếu Chờ duyệt thành Trả lại (BR-113), Sales thấy lý do.
- [ ] AC-194 (BR-163): Sales chủ phiếu mở phiếu đó -> không có khung; ngành Nhuộm HCM mở phiếu chờ TCDN kiểm -> không có
  khung; ngành TCDN mở phiếu từ Danh sách costsheet -> có khung, "Duyệt" xong ở lại phiếu, khung biến mất.
- [ ] AC-195 (BR-164, UC-43): người duyệt mở phiếu gia công Chờ duyệt -> nút "Không duyệt" cạnh "Duyệt"; lý do trống ->
  "Vui lòng nhập lý do không duyệt (ít nhất 5 ký tự)."; lý do "Giá GC thấp hơn chi phí" -> phiếu Trả lại, Sales thấy "Lý
  do trả lại: Giá GC thấp hơn chi phí". Sales chủ phiếu không thấy nút "Không duyệt"; khung gập chỉ còn "Hủy phiếu".
- [ ] AC-196 (BR-165): tải file costsheet vải dệt ở khung tải phiếu gia công -> lỗi mẫu; file F-20 có C5 = "HCM" -> "File là
  phiếu gia công đơn vị HCM, app chưa nhận mẫu này: hãy nhập tay ở trang Gia công nhuộm."; file mẫu chưa điền dòng nào ->
  "File chưa có dòng mã hàng nào (dòng 11–25, cột Mã vải)."
- [ ] AC-197 (BR-166, UC-97, UC-98): file F-20 khách "S-ONE", 2 dòng: (1) Poly / White, tick Chuẩn Bị, Coating = 1861, xử lý
  thêm Coating 1, tính năng "UPF50+" 868, 7.404 m, đơn giá 7.905,4; (2) dòng có báo giá riêng 7 khoản -> "Kiểm tra file"
  hiện 2 dòng; "Tạo phiếu gia công" -> "Đã tạo phiếu gia công <số> (Nháp) từ file <tên file>.", phiếu có đúng 2 dòng như
  file, Tổng định mức bằng phiếu nhập tay cùng dữ liệu.
- [ ] AC-198 (BR-167): ô J11 "Xyz" -> lỗi "Ô J11: "Xyz" không có trong danh sách nguyên liệu nhuộm."; ô AS11 = 12 -> "Ô
  AS11: số lần xử lý thêm phải từ 0 đến 9."; không tạo phiếu.
- [ ] AC-199 (BR-168, UC-99): sheet Output K10 lệch app 3% -> dòng 1 tô màu trong bảng so sánh; mở lại phiếu đã tạo -> khung
  "So sánh với file Excel" còn đủ tên file, người tải, bảng so sánh.
- [ ] AC-200 (hồi quy): các bài kiểm tra đã có (Màn hình 9 tick nhiều dòng + "Lưu kết quả kiểm", UC-43 trả lại / hủy,
  tải costsheet từ Excel AC-134..AC-145, AC-181..AC-188) vẫn đạt.
- [ ] AC-201 (BR-169): costsheet A Nháp có OC X; trên costsheet B bấm "Lưu OC" với X -> lỗi "OC X đang thuộc costsheet A
  (Nháp, Sales <tên>). Mỗi OC chỉ được ở 1 costsheet.", OC của B không đổi.
- [ ] AC-202 (BR-169): A có OC X rồi bị Hủy -> B lưu OC X được. Phiên bản 2 (Nháp) của A lưu OC X (v1 có X) -> được.
- [ ] AC-203 (BR-169, UC-15): tạo costsheet mới, ô Số OC = X đang ở costsheet A -> lỗi như AC-201, không tạo phiếu.
- [ ] AC-204 (BR-170, UC-21): A Nháp có OC X, gửi duyệt, Trưởng team duyệt -> A Đã chốt đơn, lịch sử "Duyệt" rồi
  "Chốt đơn"; không có nút "Chốt đơn" ở mọi trạng thái.
- [ ] AC-205 (BR-170 c): dữ liệu cũ: B Đã chốt đơn OC X, A Chờ duyệt cũng OC X; duyệt A -> A Đã duyệt, đầu phiếu A hiện
  "OC X đã được chốt ở costsheet B, hãy sửa OC."
- [ ] AC-206 (BR-170 d, hồi quy UC-24): A Đã chốt đơn sửa OC sang Y -> lưu, lịch sử "Sửa OC"; xóa trắng -> "Cần nhập OC
  trước khi chốt đơn."; không có nút Hủy. Phiếu Nháp lưu OC -> vẫn Nháp, không phải duyệt lại.
- [ ] AC-207 (BR-171): cùng OC X, ngành Nhuộm TCDN: A Đã chốt đơn (duyệt 01/12), B Đã duyệt (duyệt 05/12) -> báo cáo lấy
  đơn giá của A, Ghi chú "OC có 2 phiếu: A, B". Chỉ 1 phiếu Đã duyệt -> như cũ, không ghi chú (hồi quy).
- [ ] AC-208 (BR-172): báo cáo có 3 OC chưa có đơn giá: OC1 có costsheet Nháp của Sales S1 -> cột "Sales nhận" = S1; OC2
  khách K, Sales lập phiếu gần nhất cho K là S2 -> S2; OC3 không gợi ý -> trống. Tick 3 dòng, gửi -> 2 yêu cầu (S1, S2),
  báo "Dòng OC3: vui lòng chọn Sales nhận yêu cầu."; gửi lại OC1 -> "OC OC1 đã có yêu cầu <số> đang chờ Sales."
- [ ] AC-209 (BR-172): ngành Dệt HCM gửi yêu cầu từ báo cáo -> số YC-DET-2026-00001, thấy ở trang Yêu cầu Sales.
- [ ] AC-210 (BR-173, UC-101): báo cáo Nháp tháng 11 có OC X "Chưa có đơn giá"; sau đó costsheet mang X được duyệt -> mở
  báo cáo thấy "Đã có giá cho 1 OC trước đây chưa có đơn giá. Bấm "Tính lại báo cáo" để cập nhật."; bấm -> dòng X có đơn
  giá, không phải tải file lại. Báo cáo Đã chốt: không có dòng nhắc, không có nút.
- [ ] AC-211 (BR-174): Màn hình 2: Khách hàng, Mã vải, Số lượng đặt (m), Loại giá có dấu * đỏ; Giá mộc mua ngoài có * khi
  Vải Nhuộm, không có * khi Vải Thành Phẩm; bảng sợi có * ở tiêu đề cột giá; đầu trang có "Ô có dấu * là bắt buộc.".
- [ ] AC-212 (BR-174): Vải Nhuộm chưa nhập giá mộc, chưa nhập giá bán, bấm Gửi duyệt -> 1 thông báo "Chưa nhập đủ: Giá
  mộc mua ngoài, Giá bán." và chữ "Chưa nhập" dưới 2 ô đó. Trang Gia công nhuộm và Yêu cầu báo giá cũng có dấu *.
- [ ] AC-213 (BR-175): phiếu Vải Thành Phẩm: ô Giá mộc mua ngoài hiện mờ, ghi "Chỉ dùng khi Vải Nhuộm"; phiếu Vải Nhuộm
  Đã duyệt: ô hiện "21.000" kèm VND, chỉ xem.
- [ ] AC-214 (BR-175): Vải Nhuộm, chọn USD, nhập 0,8, tỷ giá phiếu 26.000 -> dưới ô "≈ 20.800 VND/m", chi phí mộc tính theo
  20.800 đ/m; phiếu lưu trước 2026-12-09 mở ra vẫn VND, số cũ, giá vốn không đổi.
- [ ] AC-215 (BR-176, BR-175): Màn hình 1 bật "OC trùng" -> chỉ hiện các costsheet có OC đang ở costsheet khác (ví dụ
  CS-ASTY-2026-00007, CS-ASTY-2026-00012, CS-TOYO-2026-00014 cùng KDV10-SX-EX-1226-7777.2); bảng và file Excel có cột "Giá
  mộc mua ngoài (VND/m)".
- [ ] AC-216 (hồi quy): các bài kiểm tra đã có vẫn đạt, trừ AC-24 và AC-26 đã sửa theo BR-169, BR-170; báo cáo tháng đã chốt
  không đổi số.

**Tiếng Việt / English (thêm 2026-12-09)**
- [ ] AC-217 (UC-102, BR-177): tài khoản FS mở Costsheet, bấm "English" -> khối "Order information", ô "Customer", "Fabric
  code", nút "Save draft", "Submit for approval", trạng thái "Draft"; tên khách "AS'TY INC", ghi chú đã nhập, số phiếu
  CS-ASTY-2026-00012 giữ nguyên. Mở Danh sách costsheet, Gia công nhuộm, Việc chờ tôi -> cũng tiếng Anh.
- [ ] AC-218 (UC-102, 4.40): FS chọn English, đăng xuất, đăng nhập lại -> vẫn English; tài khoản xuanttt cùng lúc vẫn tiếng
  Việt; người chưa từng chọn thấy tiếng Việt.
- [ ] AC-219 (BR-177): English, khung tạo costsheet bỏ trống Khách hàng, bấm "Create costsheet" -> câu báo thiếu ô bằng
  tiếng Anh (theo từ điển, ví dụ "Missing: Customer, …"); Tiếng Việt cùng thao tác -> "Chưa nhập đủ: Khách hàng, …" như cũ.
- [ ] AC-220 (BR-178): costsheet có giá bán 28.380 đ/m, GP% 18,46% -> English hiện "28,380" và "18.46%", Tiếng Việt hiện
  "28.380" và "18,46%"; ngày tính giá hiện "30/11/2026" ở cả hai.
- [ ] AC-221 (BR-179): English bấm Xuất Excel ở Danh sách costsheet -> tiêu đề cột tiếng Anh, trạng thái "Approved"…, số
  liệu bằng file Tiếng Việt xuất cùng lúc; Tiếng Việt -> file như trước 2026-12-09.
- [ ] AC-222 (BR-180): gửi duyệt 1 costsheet (E-01) và trả lại 1 phiếu gia công (E-04) -> mỗi việc 1 email, tiêu đề dạng
  "… pending approval / … chờ duyệt", thân email tiếng Anh ở trên, đường kẻ, tiếng Việt ở dưới, lý do trả lại nguyên văn ở
  cả hai phần. Yêu cầu Sales (E-06) vẫn chỉ tiếng Việt.
- [x] AC-223 (BR-181, sửa 2026-12-10): người chọn Tiếng Việt thấy menu "Việc chờ tôi", "Costsheet", "Gia công nhuộm"…;
  bấm English ở thanh bên trái -> menu đổi ngay thành "My tasks", "Costsheet", "Dyeing jobs"….
- [ ] AC-224 (BR-177, mục 5): English tải file F-15 costsheet và F-20 phiếu gia công có tiêu đề tiếng Việt -> app nhận như
  cũ; câu báo lỗi của file hiện tiếng Anh; nút "Download template" tải về file mẫu tiếng Việt như cũ.
- [ ] AC-225 (BR-182): chữ chưa có trong từ điển -> hiện tiếng Việt, trang không lỗi, không ô trống.
- [ ] AC-226 (hồi quy): các bài kiểm tra đã có vẫn đạt; Tiếng Việt: tạo -> lưu nháp -> gửi duyệt -> duyệt -> Lưu OC một
  costsheet chạy và hiện như trước; giá trị lưu trong dữ liệu (trạng thái, hình thức bán…) không đổi khi người dùng English
  lưu phiếu.
- [x] AC-227 (UC-103, UC-104, BR-183, BR-184, BR-187): Sales FS chọn 3 file `EF2551 TEST ROLL- TCDN (Official) 2026 07
  01.xlsm`, `HCM - costing EM2204.00.17 -20,000m -22.05 - OC KDV10-SX-EX-0526-5151.xlsm`, `TS18500014.xlsm`, Loại giá
  bấm "Kiểm tra các file" -> bảng 3 dòng (Loại giá FOB): EF2551 ⚠️ "Cần chọn khách hàng", EM2204 ✅, TS18500014 ⛔ "File dùng mẫu
  tính giá cũ…"; chọn khách hàng cho EF2551, bấm "Tạo các phiếu nháp" -> "Đã tạo 2 costsheet nháp từ 2 file.", 2 phiếu
  Nháp v1 mới ở Màn hình 1, mỗi phiếu có phần "So sánh với file Excel"; TS18500014 không tạo.
- [x] AC-228 (BR-183): chọn 31 file -> "Chọn tối đa 30 file mỗi lần (đang chọn 31 file). Bỏ bớt file rồi kiểm tra lại.",
  không có bảng kết quả.
- [x] AC-229 (BR-184): dòng ⚠️ "Cần chọn khách hàng" chưa chọn khách -> ô Tạo không tích được; dòng ⛔ -> ô Tạo không tích
  được; không còn dòng nào tích -> nút "Tạo các phiếu nháp" mờ.
- [x] AC-230 (BR-185): file có ô "Chi phí vận chuyển và bảo hiểm" trống / 0 (3 file thật của AC-227) -> cột Loại giá
  hiện FOB; file có ô này > 0 -> CIF; Sales đổi dòng 2 thành loại khác -> phiếu dòng 2 lưu loại đó, các phiếu khác theo
  cột; tải 1 file -> ô Loại giá điền sẵn theo cùng quy tắc, đổi được.
- [x] AC-231 (BR-186): tải lại file EM2204 đã tạo phiếu ở AC-227 -> Ghi chú "File này đã tạo costsheet <số> ngày …", ô Tạo
  không tích sẵn; tích và tạo -> có thêm 1 phiếu mới; cùng 1 tên file 2 lần trong đợt -> dòng sau ghi "Trùng tên file với
  dòng 1.".
- [x] AC-232 (F-21): sau AC-227 bấm "Tải kết quả (Excel)" -> file có 3 dòng với các cột F-21, TS18500014 "Không tạo" kèm lý
  do.
- [x] AC-233 (hồi quy, UC-69, UC-70, AC-134): chọn đúng 1 file -> khung chạy như trước ("Kiểm tra file", "Tạo phiếu nháp"
  mở Màn hình 2 của phiếu mới); các bài kiểm tra đã có vẫn đạt.
- [x] AC-234 (BR-184, BR-127): trong đợt có file có từ 2 trang tính giá -> dòng ⚠️ "Cần chọn trang tính giá"; chọn trang ở
  dòng -> app kiểm lại riêng file đó, dòng chuyển ✅ hoặc ⛔.
- [ ] AC-235 (BR-188, BR-51): tài khoản Sales + Team Dệt tạo costsheet Gia công dệt (và Mộc, Vải Thành Phẩm) -> phiếu
  team "Dệt" (lưu DET); tài khoản Sales + Team FS1 + Team Dệt -> "Tài khoản của bạn chưa được gán team FS1 / FS2 / Dệt.
  Liên hệ quản trị viên."
- [ ] AC-236 (BR-188, BR-52, BR-53): Sales FS1 không thấy phiếu team Dệt ở Màn hình 1 và mở bằng đường dẫn bị báo "Bạn
  không có quyền xem costsheet này."; Sales team Dệt không thấy phiếu FS1; Trưởng team + Team Dệt duyệt được phiếu team
  Dệt, không duyệt được phiếu FS1 ("Bạn không có quyền duyệt costsheet này."); Trưởng đơn vị và SO duyệt được phiếu Dệt.
- [ ] AC-237 (BR-189, BR-125, BR-110): phiếu Vải Thành Phẩm nhà máy TCDN của team Dệt gửi duyệt -> không có trong danh
  sách ngành Dệt, trên phiếu ghi "Không cần (team Dệt)"; có trong danh sách ngành Nhuộm TCDN như phiếu FS2.
- [ ] AC-238 (BR-190): tài khoản team Dệt tạo / sao chép / tải file phiếu gia công nhuộm -> "Team Dệt không lập phiếu gia
  công nhuộm."
- [ ] AC-239 (BR-191, BR-148): Sales team Dệt có email, chưa tick "Nhận bản sao khi tôi gửi duyệt" gửi duyệt ->
  E-01 chỉ tới trưởng team Dệt + trưởng đơn vị (như trước); tick rồi gửi duyệt -> có thêm chính Sales đó ("Đã gửi email
  cho 3 người."); bỏ tick -> lại như trước. Đã tick nhưng chưa có email -> người duyệt vẫn nhận, Sales ghi vào "bỏ
  qua". Trưởng team Dệt tự gửi duyệt phiếu của mình: không tick -> không nhận; tick -> nhận 1 email. Phiếu gia công
  (E-03) như vậy. Sales FS1 / FS2 không tick -> email như trước.
- [ ] AC-240 (hồi quy, BR-51..BR-53, BR-121): tài khoản chỉ có FS1 hoặc FS2 lập, xem, duyệt như trước; phiếu đã lưu giữ
  team cũ; các bài kiểm tra đã có vẫn đạt.
- [ ] AC-241 (BR-121): báo cáo doanh thu ngành Nhuộm có OC của costsheet team Dệt -> Loại hàng "DET" (Gia công nhuộm:
  "DET-GC"); báo cáo ngành Dệt ghi "Hàng CTY" / "Hàng GC" như cũ.
- [ ] AC-242 (BR-192, BR-180): gửi duyệt phiếu gia công có 3 dòng mã hàng -> email E-03 có bảng "Bảng giá chi tiết từng mã hàng" 9 cột, 3 hàng đúng thứ tự trên phiếu và dòng "Tổng" (tổng số lượng, tổng thành tiền, %GP bằng bảng thông tin chính); phần tiếng Anh có bảng "Price details by item" với tên cột tiếng Anh, không còn chữ tiếng Việt ngoài tên người, tên khách, mã hàng.
- [ ] AC-243 (BR-193): Sales có email trong app gửi duyệt phiếu gia công -> email E-03 kết thúc bằng "Best regards / Trân trọng,", họ tên và email của Sales đó; Sales chưa có email trong app -> chỉ có họ tên.
- [ ] AC-244 (BR-192, BR-193 – giữ như cũ): gửi duyệt costsheet (E-01) và trả lại phiếu gia công (E-04) -> email như trước: không có bảng giá từng mã hàng, không có phần ký tên.
- [ ] AC-245 (BR-192, BR-151): phiếu gia công 205 dòng gửi duyệt -> bảng có 200 hàng, rồi "còn 5 dòng, xem trong app", dòng "Tổng" tính đủ 205 dòng.
- [ ] AC-246 (BR-194, BR-129): file costsheet Vải Nhuộm mẫu TCDN EF32690124 ("EF32690124TLNRX400-BLUEJAY-8956.2.3.4", 2 dòng sợi không có giá, giá mộc 25.235 đ/m) -> Kiểm tra không báo lỗi "chưa có giá", tạo được phiếu nháp.
- [ ] AC-247 (BR-194): file Vải Nhuộm / Gia công nhuộm có bảng sợi trống hoặc tên sợi khác mã vải -> vẫn tải được; phiếu có dòng sợi theo mã vải.
- [ ] AC-248 (BR-194): file Gia công dệt không có giá sợi -> tải được; file Gia công dệt thiếu một dòng sợi của mã vải -> vẫn báo lỗi "Dòng sợi ... file không có".
- [ ] AC-249 (BR-194, BR-42): phiếu Vải Nhuộm có giá mộc mua ngoài, không có giá sợi -> gửi duyệt được; không có giá mộc -> vẫn báo thiếu "giá vải mộc mua ngoài".
- [ ] AC-250 (BR-194 – giữ như cũ): file Mộc / Vải Thành Phẩm có dòng sợi không giá -> vẫn lỗi "Ô E<dòng>: sợi ... chưa có giá."; phiếu Vải Thành Phẩm thiếu giá sợi -> gửi duyệt vẫn báo thiếu giá sợi.
- [ ] AC-251 (BR-194 d, BR-42): phiếu Vải Nhuộm của mã vải có sợi Se và sợi Hồ, không có dòng Se, không có nguyên liệu hồ / Mắc phân băng -> gửi duyệt không báo thiếu "dòng Se" hay "nguyên liệu hồ"; phiếu Vải Thành Phẩm như vậy vẫn báo thiếu.
- [ ] AC-252 (BR-195, BR-196): ngành Nhuộm TCDN tải file 4 dòng: OC có costsheet TCDN đã duyệt (file ghi thêm 8 cột đ/m
  khác) -> đơn giá theo phiếu; OC loại hàng "FS2-GC" không có phiếu, có 8 cột đ/m -> "Chưa có đơn giá", ghi chú "Đơn giá
  trong file không dùng (chỉ dùng cho hàng HT)"; OC loại "HT" có 8 cột đ/m -> nguồn "File ngành", hàng công ty; OC loại
  "HT" không có đơn giá -> "Chưa có đơn giá", lý do "Hàng HT: nhập đơn giá trong file sản lượng", không gửi được Sales.
- [ ] AC-253 (BR-196, BR-122): costsheet Gia công nhuộm TCDN giá bán 18.000 đ/m, định mức nhuộm 16.000 đ/m, sản lượng
  1.000 m -> dòng vào Doanh thu hàng nhận gia công 16.000.000, Chênh lệch 2.000.000; Tổng doanh thu = DT công ty + DT
  nhận gia công + Chênh lệch.
- [ ] AC-254 (BR-197, UC-105): báo cáo có 2 dòng phiếu Chờ kiểm: tick Duyệt dòng 1, Từ chối dòng 2 với lý do "sai cấp màu"
  -> "Đã lưu kết quả kiểm: 1 duyệt, 1 từ chối."; Màn hình 9 hiện cùng kết quả; phiếu dòng 2 đang Chờ duyệt -> Trả lại;
  số tiền báo cáo không đổi. Từ chối không lý do -> "Dòng <OC>: vui lòng nhập lý do từ chối (ít nhất 5 ký tự)."
- [ ] AC-255 (BR-198): file ghi Cấp màu "DARK", phiếu "MEDIUM" -> cột Chỗ lệch "Cấp màu: ngành DARK, Sales MEDIUM"; lọc
  "Chỉ dòng lệch" chỉ còn dòng đó; ô Cấp màu trống -> không so.
- [ ] AC-256 (BR-199): Quy trình "Pretreatment - High Pressure Dyeing - Tenter" -> Nhuộm? "X"; "Pretreatment - Coating -
  Curring" -> "0"; đơn giá chỉ CPQL + GC ngoài -> Nhuộm? "GC NGOÀI", GC? "full"; GC ngoài > 0 cùng khoản khác -> GC?
  "công đoạn"; ô tổng tách 2 dòng GC ngoài.
- [ ] AC-257 (BR-200, UC-106): tỷ giá báo cáo 2026 = 24.200 có sẵn; tổng 24.200.000 VND -> 1.000 USD dù tỷ giá tháng là
  26.080; SO lưu năm 2027 = 25.000 -> "Đã lưu tỷ giá báo cáo ngành năm 2027: 25.000."; báo cáo năm chưa có tỷ giá -> USD
  trống + "Chưa có tỷ giá báo cáo ngành năm <YYYY>. …"; tính giá costsheet vẫn dùng tỷ giá tháng.
- [ ] AC-258 (BR-201): xuất Excel báo cáo Nhuộm TCDN -> sheet `Details_T10.26` có 2 dòng tiêu đề, tiêu đề cột 2 tầng, cột
  Nhuộm? và GC?, ô Tổng cộng / thành tiền là công thức; sheet `BCDT_SO` có dòng "GC ngoài _ toàn quy trình", "GC ngoài _
  công đoạn", cột VND là công thức SUMIFS, cột USD theo tỷ giá báo cáo.
- [ ] AC-259 (hồi quy, BR-124, BR-171..BR-173): báo cáo Đã chốt trước 2026-12-21 giữ nguyên số và tỷ giá; báo cáo Nháp bấm
  "Tính lại báo cáo" -> tính theo quy tắc mới; gửi yêu cầu Sales từ bảng OC chưa có đơn giá, Duyệt giá ngành Màn hình 9 /
  10, tính giá costsheet không đổi.
- [ ] AC-260 (BR-202): báo cáo có 3 OC chưa có đơn giá: OC A không có phiếu nào -> Loại yêu cầu "Tính giá cho OC"; OC B có
  costsheet Đã duyệt cùng mã hàng + khách hàng, chưa ghi OC -> Lý do "Có thể là phiếu CS-… v1 (Đã duyệt, chưa ghi OC)",
  điền sẵn "Nhập OC cho phiếu" và Sales = người lập phiếu; dòng HT không có trong bảng. Tick A, B, chọn Sales, bấm gửi ->
  2 yêu cầu 4.28, Sales nhận email E-06; gửi lại OC A -> "OC <OC> đã có yêu cầu … đang chờ Sales."
- [ ] AC-261 (BR-203, UC-107): lưu kế hoạch tháng 11 hai lần -> "Kế hoạch lần 1", "Kế hoạch lần 2", lần 1 giữ nguyên số;
  không có email E-12; không có nút Chốt tháng ở bản kế hoạch; báo cáo Thực tế tháng 11 lưu / chốt như cũ.
- [ ] AC-262 (BR-204, UC-108): Kế hoạch lần 1 có OC X 10.000 m, OC Y 5.000 m; Thực tế có OC X 9.000 m, OC Z 2.000 m ->
  tổng sản lượng A 15.000, B 11.000, chênh lệch −4.000, −26,7%; OC Y "Chỉ có ở bản A", OC Z "Chỉ có ở bản B"; OC X lệch
  −10%; Sales sửa giá OC X giữa 2 lần lưu -> "Đổi đơn giá".
- [ ] AC-263 (UC-108, F-22): "Xuất Excel so sánh" -> file 2 sheet `Tong hop`, `Chi tiet OC` đúng các cột F-22; chọn A = B ->
  "Chọn 2 bản khác nhau để so sánh."
- [ ] AC-264 (hồi quy BR-203): báo cáo đã lưu trước 2026-12-21 hiện là Thực tế, số không đổi; tháng chỉ có 1 bản -> thẻ So
  sánh báo "Tháng <MM>/<YYYY> chỉ có 1 bản báo cáo, chưa có gì để so sánh."
- [ ] AC-265 (BR-205): costsheet Vải Thành Phẩm 10.000 m, giá bán 60.545 đ/m, có 5 dòng sợi, gửi duyệt -> email E-01 có Số lượng 10.000, Doanh thu cả đơn 605.454.000, GP cả đơn, bảng Chi phí từng ngành (Sợi, Dệt (gồm Se, Hồ), Nhuộm, Thanh lý B/C (trừ), Chi phí phát sinh, Giá vốn) với tỷ trọng cộng 100%, bảng Chi tiết sợi 5 dòng + Tổng, bảng Giá bán và lợi nhuận 11 dòng có USD/m; phần tiếng Anh có đủ các bảng, số viết 12,000 / 18.5%.
- [ ] AC-266 (BR-205): phiếu Vải Nhuộm -> bảng chi phí có Mộc mua, Nhuộm, Thanh lý B/C, Chi phí phát sinh, Giá vốn, không có Sợi, Dệt và không có bảng Chi tiết sợi; phiếu Gia công nhuộm -> chỉ Nhuộm, Chi phí phát sinh, Giá vốn; phiếu Mộc -> không có dòng Nhuộm; phiếu Gia công dệt -> chỉ Dệt, Chi phí phát sinh, Giá vốn, không có bảng Chi tiết sợi.
- [ ] AC-267 (BR-206): người gửi duyệt có email trong app -> cuối email "Best regards / Trân trọng,", họ tên, email; chưa có email -> chỉ họ tên.
- [ ] AC-268 (hồi quy BR-148, BR-151, BR-192): email E-02 costsheet đã duyệt / bị trả lại và E-03 phiếu gia công giữ như cũ; người nhận E-01 không đổi; phiếu duyệt tự động không có email.
- [ ] AC-269 (BR-207): costsheet giá bán 60.545 đ/m, tỷ giá 26.790, gửi duyệt -> phần tiếng Anh có dòng "Exchange rate: 26,790 VND/USD", Unit price "2.26 USD", Order revenue (USD) = doanh thu đồng / 26.790 với 2 số lẻ, bảng Cost breakdown có cột USD/m và Whole order (USD) (tỷ trọng vẫn cộng 100%), bảng Yarn details có Price (USD/kg), Amount (USD), USD/m, bảng Price and profit chỉ có cột USD/m; không còn chữ "VND" ở các bảng tiền của phần tiếng Anh ngoài dòng tỷ giá và giá Sales nhập bằng đồng; phần tiếng Việt vẫn ghi đồng như AC-265.
- [ ] AC-270 (BR-208): email costsheet chờ duyệt và email phiếu gia công chờ duyệt -> các cột số (đ/m, Cả đơn, Tỷ trọng, Số kg, Thành tiền, Số lượng, Đơn giá...) canh phải cả tên cột và ô; cột Khoản, Tên sợi, Hướng, Mã hàng canh trái; trong bảng thông tin ô số canh phải, ô chữ canh trái; nội dung chữ và số không đổi.
- [ ] AC-271 (BR-151, hồi quy AC-268): costsheet giá bán nhập 2,26 USD được duyệt / bị trả lại -> email E-02 ghi đơn giá "2,26 USD" (tiếng Anh "2.26 USD"); các dòng khác của E-02 giữ như cũ; giá nhập đồng vẫn ghi như cũ ("60.545 VND").
- [ ] AC-272 (BR-209): quản trị viên gán SALES + GCN cho A -> A vào Màn hình 8 tạo, sao chép, tải từ file phiếu gia công nhuộm; phiếu ghi team "GCN"; A gửi duyệt -> email E-03 tới Trưởng team có GCN (và Trưởng đơn vị / SO theo BR-148); Trưởng team + GCN duyệt được, Trưởng team FS1 không duyệt / không xem được phiếu đó.
- [ ] AC-273 (BR-210): đã có 1 tài khoản Sales + GCN; Sales FS1 vào Màn hình 8 -> không có nút "Tạo phiếu gia công", "Sao chép", khung tải file; gọi tạo / sao chép / tải file đều bị từ chối với câu BR-210; vẫn thấy phiếu gia công cũ của team FS1; phiếu cũ Nháp của mình vẫn sửa, tính, gửi duyệt được.
- [ ] AC-274 (BR-211): Sales + GCN tạo / sao chép / tải costsheet từ file -> bị từ chối với câu BR-211.
- [ ] AC-275 (hồi quy BR-51, BR-188, BR-190): chưa có tài khoản GCN -> Sales FS1 / FS2 vẫn lập phiếu gia công như cũ; SO vẫn lập phiếu gia công nhuộm; team Dệt vẫn không lập; Sales FS1 / FS2 vẫn lập costsheet mọi hình thức bán (kể cả "Gia công nhuộm"); người có 2 team (ví dụ FS1 + GCN) không lập được phiếu nào.
- [ ] AC-276 (BR-212): báo cáo Dệt HCM có OC ghép costsheet Gia công dệt -> Loại hàng "Hàng NGC"; OC ghép costsheet Mộc -> "Hàng CTY".
- [ ] AC-277 (BR-213): file Dệt có dòng Loại hàng "NGC se", Mặt hàng "GC se sợi OE10/2-200T/M", không có OC, Sản lượng 7.467,2, Tổng đ/kg 10.611,8, Giá nhận GC 11.200 -> dòng ĐVT kg, nguồn "File ngành", Doanh thu hàng nhận gia công cộng 7.467,2 × 10.611,8, Chênh lệch = 7.467,2 × (11.200 − 10.611,8).
- [ ] AC-278 (BR-213): dòng NGC se không có Mặt hàng -> lỗi "Dòng <n>: hàng NGC se cần ghi tên sợi ở cột Mặt hàng."; dòng NGC se 8 cột đơn giá trống -> "Chưa có đơn giá", lý do "Hàng NGC se: nhập đơn giá trong file sản lượng", ô Sales nhận khóa; dòng NGC se thiếu Giá nhận GC -> chênh lệch 0, Ghi chú "Chưa có giá nhận GC".
- [ ] AC-279 (BR-213, hồi quy BR-120): cùng file có dòng NGC se tải ở báo cáo Nhuộm TCDN -> dòng NGC se không có trong báo cáo, các OC khác tính như cũ.
- [ ] AC-280 (BR-214): báo cáo Dệt có 2 dòng mét (1.000, 2.000) và 1 dòng NGC se 500 kg -> ô "Sản lượng dệt" 3.000 mét, "Sản lượng GC công đoạn" 500 kg; Tổng doanh thu = DT hàng công ty + DT hàng nhận gia công + Chênh lệch.
- [ ] AC-281 (BR-215): OC ghép costsheet không có dòng Se, file ghi Quy trình "Se - Mắc - Dệt - Kiểm" -> Chỗ lệch "Thiếu: Se"; file để trống Quy trình, phiếu có Se, cone, không Hồ -> cột Quy trình "Se - Mắc - Cone - Dệt - Kiểm".
- [ ] AC-282 (BR-216): Xuất Excel báo cáo Dệt -> sheet chi tiết tiêu đề "BÁO CÁO DOANH THU NGÀNH DỆT HCM", có cột ĐVT và Giá nhận GC, không có cột Nhuộm?, Nguyên liệu, Cấp màu, GC?; ô Chênh lệch là công thức; sheet BCDT_SO có 2 dòng Sản lượng dệt (mét) và Sản lượng GC công đoạn (kg).
- [ ] AC-283 (hồi quy BR-199, BR-201, BR-214): báo cáo Nhuộm TCDN cùng tháng -> vẫn 1 ô Sản lượng, cột Nhuộm?, GC?, file Excel bố cục cũ; ĐVT mọi dòng "mét".
- [ ] AC-284 (BR-217): phiếu gia công nhuộm team FS1 chờ duyệt -> người có Trưởng team + GCN thấy trong "Việc chờ tôi" và duyệt được; costsheet vải dệt team FS1 chờ duyệt -> người này không thấy, không duyệt được.
- [x] AC-285 (UC-109, BR-218): bảng chờ duyệt có phiếu của 2 Sales, 2 team -> chọn 1 Sales thì chỉ còn phiếu của người đó; gõ một phần số OC, một phần mã vải hoặc tên vải (chữ thường) -> còn đúng phiếu khớp; chọn 2 ô cùng lúc -> phiếu phải khớp cả hai; không phiếu nào khớp -> "Không có phiếu nào khớp bộ lọc."; đổi bộ lọc -> hết tick.
- [x] AC-286 (BR-219): phiếu A 10.000 m, giá bán 2,50, giá vốn 2,00, OP 0,30 USD/m; phiếu B 2.000 m, giá bán 3,00, giá vốn 2,70, OP 0,05 USD/m; tick cả hai -> Số phiếu 2, Tổng số mét 12.000, Avg FOB 2,5833, Avg COGS 2,1167, Avg GP 0,4667, GP% 18,06%, Avg OP 0,2583, OP% 10,00%; bỏ tick B -> 2,5000 / 2,0000 / 0,5000 / 20,00% / 0,3000 / 12,00%.
- [x] AC-287 (BR-219): phiếu giá CIF có phí vận chuyển và bảo hiểm -> Avg FOB vẫn bằng giá bán trên phiếu; phiếu giá bán nhập đồng -> đổi USD theo tỷ giá của phiếu đó; phiếu không có tỷ giá -> không cộng, có câu "1 phiếu chưa đủ số để tính trung bình: <số phiếu>."
- [x] AC-288 (UC-110, BR-220, BR-221): duyệt 1 costsheet GP% 12,50%, ngưỡng 15% ở Màn hình 2 -> hiện cửa sổ cảnh báo; "Không" -> phiếu vẫn Chờ duyệt; "Xác nhận duyệt" có lý do -> Đã duyệt, lịch sử "Duyệt" có "Xác nhận duyệt GP dưới ngưỡng: GP% 12,5% < 15%. Lý do: ...", đầu phiếu có dòng ghi nhận.
- [x] AC-289 (BR-102, BR-220, BR-221): tick 3 costsheet, 1 phiếu GP dưới ngưỡng, bấm "Duyệt các phiếu đã chọn" -> bảng cảnh báo có đúng 1 phiếu, câu "1 trong 3 phiếu có GP dưới ngưỡng."; "Xác nhận duyệt" -> cả 3 Đã duyệt, chỉ phiếu dưới ngưỡng có ghi nhận.
- [x] AC-290 (BR-220): số của phiếu đổi thành dưới ngưỡng sau khi người duyệt mở bảng -> phiếu đó không được duyệt với câu BR-220, các phiếu khác vẫn duyệt.
- [x] AC-291 (BR-218..BR-221, phiếu gia công nhuộm): lọc theo Sales, Team, Số OC, Tên hàng; ô số theo doanh thu và GP; duyệt phiếu %GP dưới ngưỡng ở Màn hình 3 và Màn hình 8 đều hiện cửa sổ cảnh báo, xác nhận xong phiếu có dòng ghi nhận.
- [x] AC-292 (hồi quy BR-28, BR-35, BR-53, BR-102): phiếu GP% bằng hoặc trên ngưỡng duyệt như trước, không có ghi nhận; phiếu chỉ OP% dưới ngưỡng không hiện cửa sổ GP; Trưởng team vẫn duyệt được phiếu GP dưới ngưỡng của team mình; duyệt tự động vẫn chạy; phiếu đã duyệt trước đây mở được, không có dòng ghi nhận.
- [x] AC-293 (BR-222, BR-51): đã có tài khoản team GCN; A có Sales + Team FS1 + Kiêm gia công nhuộm -> A tạo costsheet: phiếu team "FS1"; A tạo, sao chép, tải từ file phiếu gia công nhuộm: phiếu team "GCN"; sao chép phiếu gia công cũ team FS1 -> phiếu mới team "GCN", phiếu cũ vẫn "FS1".
- [x] AC-294 (BR-222, BR-52, BR-31): A thấy phiếu gia công team GCN do người khác lập nhưng không sửa được; vẫn thấy costsheet team FS1, không thấy costsheet team FS2.
- [x] AC-295 (BR-222, BR-53, BR-217): phiếu gia công A gửi duyệt -> email chờ duyệt tới Trưởng team + Team Gia công nhuộm, không tới Trưởng team FS1; Trưởng team + FS1 + Kiêm gia công nhuộm lập được phiếu gia công, duyệt được costsheet team FS1, không duyệt được phiếu team GCN.
- [x] AC-296 (BR-223): tài khoản Sales + FS1 + Team Gia công nhuộm tạo costsheet hoặc phiếu gia công -> bị từ chối, câu báo có "tick 2 team cùng lúc (Team FS1, Team Gia công nhuộm)" và cách sửa; tài khoản Sales chưa có team -> câu báo cũ.
- [x] AC-297 (hồi quy BR-190, BR-210, BR-211): Sales FS1 không có ô kiêm vẫn không lập phiếu gia công mới; Sales + Team Dệt + Kiêm gia công nhuộm vẫn không lập phiếu gia công; Sales + Team Gia công nhuộm (có hay không có ô kiêm) vẫn không lập costsheet.
- [x] AC-298 (UC-111, BR-225): SO thêm bảng hệ số Caimei 10 dòng -> "Đã lưu hệ số của khách CAIMEI."; trùng dòng, điều kiện hồ ở công đoạn Dệt, nguyên liệu hồ lạ, trùng ngày hiệu lực -> đúng câu báo BR-225; Sales chỉ xem.
- [x] AC-299 (BR-224): phiếu Gia công dệt của Caimei -> Mắc, Mắc Hồ, Dệt, Kiểm: Điện, Nhân công nhân đúng hệ số; Kiểm – Vật tư cộng 250 đ/m; các khoản khác giữ nguyên; thẻ Dệt có dòng báo.
- [x] AC-300 (BR-224): hồ PE, tổng canh 4.999 -> Hóa chất hồ × 1,5; tổng canh 5.000 hoặc hồ TC -> không nhân 1,5, các dòng khác của Mắc Hồ vẫn nhân.
- [x] AC-301 (BR-224): phiếu Mộc của Caimei, phiếu Gia công dệt của khách khác -> tính như trước, không có dòng báo.
- [x] AC-302 (BR-24, BR-224): mã vải có hệ số riêng Dệt – Nhân công ×1,25 và Dệt – Vật tư ×1,12 + 231, khách Caimei -> Nhân công chỉ × 2, Vật tư vẫn × 1,12 + 231.
- [x] AC-303 (BR-224): ngày tính giá trước ngày hiệu lực hoặc bảng đã ngừng dùng -> tính như trước; có 2 bảng -> lấy bảng mới nhất ≤ ngày tính giá; đổi tên khách thì phiếu nháp vẫn được áp dụng.
- [x] AC-304 (hồi quy BR-22, BR-24): chưa có bảng 4.7a -> 4 costsheet thật và hệ số theo mã hàng ra đúng số cũ; phiếu đã duyệt không đổi số.
- [x] AC-305 (UC-112, BR-226): SO cài ngành Nhuộm TCDN Người nhận A, B, CC C và địa chỉ gõ thêm -> "Đã lưu người nhận báo cáo doanh thu ngành Nhuộm TCDN."; mở lại thấy đủ; không chọn ai, địa chỉ sai dạng -> đúng câu báo; người có ở cả Người nhận và CC -> chỉ giữ ở Người nhận.
- [x] AC-306 (BR-226, hồi quy BR-155): ngành chưa cài -> cửa sổ hiện người của ngành, Trưởng đơn vị, SO như trước; cài Nhuộm TCDN không đổi danh sách Nhuộm HCM, Dệt HCM; "Dùng lại theo vai trò" -> quay về danh sách theo vai trò.
- [x] AC-307 (UC-113, BR-227): Nhuộm TCDN bấm "Lưu báo cáo" -> cửa sổ tick sẵn danh sách mặc định; bỏ tick B rồi gửi -> A và CC C nhận, B không nhận; lần lưu sau B lại được tick sẵn.
- [x] AC-308 (BR-227): "Chỉ gửi cho tôi" -> chỉ người bấm nhận 1 email, kể cả khi không có tên trong danh sách mặc định; người bấm chưa có email -> đúng câu báo; "Lưu, không gửi email" -> báo cáo được lưu, không ai nhận, Lịch sử email không thêm dòng.
- [x] AC-309 (BR-227): gửi cho người ngoài danh sách mặc định -> bị từ chối, báo cáo chưa lưu; bỏ hết người nhận -> đúng câu báo; người đã tắt loại email này -> ghi dưới bảng, không nhận.
- [x] AC-310 (BR-229): email khi lưu nháp có "BẢN NHÁP", lần 2 có thêm "– cập nhật lần 2"; "Tính lại báo cáo" cũng mở cửa sổ người nhận; "Chốt và gửi email" -> báo cáo Đã chốt, email "BẢN CHÍNH THỨC" kèm F-14 cùng số với màn hình; hộp thư lỗi -> vẫn Đã chốt, thông báo vàng BR-152.
- [x] AC-311 (BR-228): người của ngành không thấy khung cài danh sách và không lưu được; SO cài được cả 3 ngành.
- [x] AC-312 (BR-157): "Gửi lại" email chỉ gửi cho 1 người -> chỉ người đó nhận lại; email có CC và địa chỉ gõ thêm -> gửi lại đủ.
- [x] AC-313 (hồi quy BR-148, BR-203): "Lưu kế hoạch" không có cửa sổ, không gửi email; email costsheet, phiếu gia công, báo giá gửi cho đúng người như trước; tỷ giá và tổng trong email báo cáo vẫn theo tỷ giá năm (BR-200).
- [x] AC-314 (BR-230): tải 4 file có mã X ở cả hai nguồn, số khác nhau -> cả hai bộ được lưu, tra cứu thấy WFX và Peace cạnh nhau; sau đó chỉ tải lại file WFX -> bộ Peace không đổi; độ co mắc của mã giữ nguyên.
- [x] AC-315 (BR-231): lập phiếu với mã X đủ số ở WFX -> dùng WFX, không có dải vàng; chọn Peace lúc lập -> dùng Peace.
- [x] AC-316 (BR-231): mã chỉ có ở Peace -> "Đang dùng Peace vì WFX không có mã …"; mã WFX có g/m thành phẩm và mật độ ngang thành phẩm bằng 0, Peace đủ, Vải Thành Phẩm -> dùng trọn bộ Peace, "Đang dùng Peace vì WFX thiếu g/m thành phẩm, mật độ ngang thành phẩm.", độ co khác 0%; cùng mã đó bán Mộc -> dùng WFX.
- [x] AC-317 (BR-231): WFX ghi mật độ bằng 1 -> coi là thiếu; cả hai nguồn đều thiếu -> giữ WFX, báo thiếu thông số như BR-10.
- [x] AC-318 (UC-114, BR-232): phiếu Nháp dùng WFX, bấm "Đổi sang Peace" -> cửa sổ có thông số, sợi, độ co, giá vốn, GP% trước / sau; "Không" -> phiếu không đổi; "Xác nhận" -> thông số, sợi, giá theo Peace, sợi trùng tên (kể cả chỉ khác độ săn, dấu cách, dấu gạch) giữ giá đã nhập, sợi mới được liệt kê chưa có giá, lịch sử có dòng đổi nguồn.
- [x] AC-319 (BR-232): phiếu Chờ duyệt, Đã duyệt, hoặc người không phải chủ phiếu -> không có nút, không đổi được; mã chỉ có một nguồn -> không có nút.
- [x] AC-320 (BR-233): phiếu Nháp có trước bản này đang dùng Peace -> tính lại, lưu vẫn Peace, giá không đổi vì đổi nguồn; phiếu Chờ duyệt, Đã duyệt giữ nguyên thông số và giá sau khi SO tải lại 4 file.
- [x] AC-321 (BR-233): sao chép, tạo phiên bản mới từ phiếu dùng Peace -> phiếu mới dùng Peace; đổi sang mã vải khác -> chọn lại nguồn từ đầu.
- [x] AC-322 (BR-234, BR-129): file Excel có sợi khớp WFX -> WFX; sợi chỉ khớp Peace -> tạo được phiếu, dùng Peace, có điểm bất thường; không khớp cả hai -> báo lỗi như trước; tải nhiều file cũng vậy.
- [x] AC-323 (BR-126): phiếu dùng Peace, WFX khác số -> ngành Dệt không thấy chỗ lệch thông số vải; Peace đổi số sau đó -> có chỗ lệch.
- [x] AC-324 (hồi quy BR-47, UC-03, UC-14): mã "Nhập tay" vẫn sửa được thông số trên phiếu, không có ô chọn nguồn; SO tải file có mã đó -> thay bằng dữ liệu file như trước; nhãn vải và 4 costsheet thật ra số như cũ khi chỉ có Peace.

- [x] AC-325 (BR-235): file ghi "WHITE C 20D/3F/1", mã ở Peace ghi "WHITE CACBON 20D/3F/1", các sợi khác khớp Peace -> tạo được phiếu, dùng Peace, giá sợi carbon của file được lấy vào phiếu (file mẫu mã EM33720025).
- [x] AC-326 (BR-235): file ghi "TC 45/2 (65/35)", mã ghi "TC 45/2 (65/35) - 800T/M" -> khớp; "TC 45/1" với "TC 45/2" -> không khớp, thành mục cần điều chỉnh.
- [x] AC-327 (UC-115, BR-236): file có tên lạ cùng chi số với tên ở mã vải -> hiện cặp nghi là một; khác chi số -> không gợi ý; Sales gửi -> SO thấy ở Việc chờ tôi; gửi lại cặp đang chờ -> không tạo dòng thứ hai.
- [x] AC-328 (UC-116, BR-237): SO bấm "Cùng một sợi" -> kiểm tra lại đúng file đó thì hết lỗi, mã vải khác có cùng cặp tên cũng khớp; "Khác sợi" thiếu lý do -> báo lỗi; đủ lý do -> Sales thấy lý do.
- [x] AC-329 (UC-117, BR-236): SO thêm cặp khác chi số mà chưa tích xác nhận -> không lưu; tích -> lưu; thêm cặp app đã tự nhận -> báo không cần ghép; bỏ ghép -> lần tải sau lại thành mục cần điều chỉnh, phiếu đã có giữ nguyên giá.
- [x] AC-330 (BR-237): Sales không ghép, không bỏ được; hai người SO cùng trả lời 1 cặp -> người sau được báo.
- [x] AC-331 (BR-234): mã Chưa chốt, file không khớp cả hai nguồn -> phiếu nháp theo nguồn lệch ít nhất, có nêu tên nguồn.
- [x] AC-332 (BR-232): đổi nguồn trên phiếu, sợi thuộc cặp "Đang dùng" -> giữ giá đã nhập.
- [x] AC-333 (UC-103, UC-104): tải nhiều file, 1 file lệch tên sợi -> file khác vẫn tạo được; chi tiết file lệch có bảng cặp và nút gửi.
- [x] AC-335 (BR-238): mã Chưa chốt có WFX và Peace khác sợi ngang: file theo Peace -> phiếu dùng Peace; file theo WFX -> phiếu dùng WFX, không lỗi; lọc "Hai nguồn khác sợi" có mã đó, file xuất có đúng dòng khác; mã chỉ khác cách ghi (BR-235) không nằm trong danh sách.
- [x] AC-334 (hồi quy BR-128, BR-129, BR-194): file khớp tên như cũ ra đúng phiếu, đúng giá như trước; hai dòng cùng sợi khác độ săn lấy đúng giá từng dòng.
- [x] AC-336 (BR-239): hai nguồn cùng sợi, định mức lệch 0,5% -> tự điền WFX; lệch 1% -> Chưa chốt; khác sợi dù lệch 0,5% -> Chưa chốt; WFX thiếu số, Peace đủ -> tự điền Peace; cả hai thiếu -> Thiếu số; chỉ khác tên cùng chi số -> Chờ xác nhận tên sợi, SO ghép xong -> WFX.
- [x] AC-337 (UC-118, BR-240): SO chốt, PD chốt đều được; Sales không chốt được; đổi nguồn đã chốt mà thiếu lý do -> không lưu; hai người cùng chốt 1 mã -> người sau được báo.
- [x] AC-338 (BR-240): đã chốt Peace, tải lại file có số như cũ -> giữ Đã chốt; số khác -> Cần xem lại, phiếu mới vẫn lấy Peace.
- [x] AC-339 (BR-241 a): mã chuẩn Peace -> phiếu nhập tay và phiếu từ Excel đều dùng Peace, không có nút đổi nguồn; file theo sợi WFX -> nháp Peace có mục cần điều chỉnh.
- [x] AC-340 (BR-241 b, c): mã Chưa chốt -> gửi duyệt được, Sales và người duyệt thấy giá vốn, GP% theo cả hai nguồn.
- [x] AC-341 (BR-241 d): chốt nguồn khác nguồn phiếu đang dùng -> phiếu Nháp không tự đổi, có nút cập nhật; phiếu Chờ duyệt, Đã duyệt giữ nguyên.
- [x] AC-342 (BR-242): file mẫu EM33720025 -> tạo được phiếu nháp; đầu phiếu, giá các sợi khớp, nhuộm, chi phí, giá bán lấy theo file; sợi không khớp trống giá và nằm trong Cần điều chỉnh kèm giá trong file.
- [x] AC-343 (BR-242): cấp màu không có trong danh sách, ô số ghi chữ, sợi chưa có giá -> tạo nháp, mỗi chỗ 1 mục; thiếu thị trường / số lượng -> phải chọn trên khung tải; sai mẫu, chưa có tỷ giá -> không tạo.
- [x] AC-344 (UC-119, BR-243): còn mục -> "Tạm tính", không gửi duyệt được (cả khi gọi thẳng); "Dùng giá này" chép giá, thuế, sợi cặn đúng dòng cùng hướng; "Bỏ" -> không tính vào giá; hết mục -> gửi duyệt được. Sao chép phiếu còn mục -> bản sao còn mục.
- [x] AC-345 (BR-244): một đợt có 1 file đúng, 1 lệch sợi, 1 thiếu khách hàng, 1 sai mẫu, 1 trùng -> ✅, 🟡, ⚠️, ⛔ và file trùng không tích sẵn; tạo -> phiếu đều là Nháp, đúng số mục, file ⛔ có lý do; lọc "Còn mục cần điều chỉnh" ra đúng phiếu.
- [x] AC-346 (hồi quy): file không lỗi ra phiếu, giá như trước, không có mục nào; phiếu có trước bản này tính lại, gửi duyệt như trước.
- [x] AC-350 (BR-242 thêm 2026-12-31): file lệch sợi -> dòng sợi trống giá để sẵn VND; mã vải chưa có, SO nhập mã có sợi khác tên -> dòng mới để sẵn VND; Sales đổi sang USD thì giữ USD khi tính lại; phiếu nhập tay vẫn để sẵn USD.
- [x] AC-349 (BR-06 sửa 2026-12-31): sợi "ARAMID 10/2 (50Cn/50Kr) se sẳn", độ săn "0.0000T/M" -> không tick Se, không có dòng Se, cone; sợi thường độ săn "0.0000T/M" -> không tick Se; độ săn "400T/M" -> vẫn tick; Sales tick tay thì giữ.
- [x] AC-348 (BR-242): file thật ES35150126 (Mộc + Gia Công, không giá sợi, mã chưa có trong app) -> tạo nháp Gia công dệt, thông số và sợi theo file, tính được giá; lưu, tính lại được; không gửi duyệt được; SO nhập mã -> tính lại lấy số của mã, hết mục, gửi duyệt được.
- [x] AC-347 (BR-245): file ghi "Gia công dệt", sợi lệch tên, không có giá -> tạo nháp, chỉ có mục lệch sợi, xử lý xong gửi duyệt được không cần giá sợi; file ghi "Mộc" + "Gia Công" -> tự thành Gia công dệt, không đòi giá sợi; "Mộc" + "Sản Xuất" -> vẫn Mộc; file ghi "Mộc", Sales đổi thành "Gia công dệt" -> kiểm lại, không đòi giá sợi, phiếu là Gia công dệt; tải nhiều file cũng vậy.

## 10. Open questions (Câu hỏi mở)
- Giả định: Tham số chung: sales sửa được trên từng phiếu mọi tham số trừ độ co tối thiểu, ngưỡng GP / OP và số ngày
  hiệu lực giá sợi (chỉ SO sửa).
- Giả định: Số costsheet dạng `CS-<mã KH>-YYYY-NNNNN`, số thứ tự chung trong năm; mã KH tự tạo từ 4 chữ cái đầu tên
  khách hàng nếu chưa có, SO sửa được.
- Giả định: Trưởng team, trưởng đơn vị được tự duyệt phiếu của chính mình.
- Giả định: Tài khoản, quyền màn hình, vai trò và team do quản trị viên cấp trên `/admin` (giống ứng dụng Tính giá
  sợi); ứng dụng không có màn hình quản lý người dùng riêng.
- Giả định: Lãi vay đơn hàng trả chậm được trừ vào OP (theo người dùng); vì vậy kết quả OP% sẽ khác file Excel cũ khi
  lãi vay > 0.
- Giả định: "Có pre-setting" tạm thời chỉ là lý do cho độ co thấp, tính như bình thường; quy tắc riêng sẽ bổ sung khi
  chốt.
- Giả định: Nhãn in giống sheet PRINT (luôn thông số thành phẩm, tối đa 4 nhãn / trang).
- Giả định: Sales chỉ sửa thông số vải trên phiếu khi mã vải nguồn "Nhập tay"; thông số sửa chỉ lưu trong phiếu, không
  đổi dữ liệu gốc.
- Giả định: Đếm 5 ngày làm việc: thứ 2-6, trừ ngày lễ SO nhập, không tính ngày nhập giá.
- Giả định: Trong đợt 1, giá hóa chất Coating / Santa / Bonding / Soaping / tính năng đặc biệt TCDN và chi phí phát
  sinh do sales nhập tay; đợt 2 sẽ lấy tự động từ báo giá ngành.
- Giả định: Bảng quy trình sản xuất tham khảo TCDN (sheet "QT sản xuất") chưa có ở đợt 1; đợt 4 tự cập nhật từ dữ liệu
  ngành.
- Giả định: Một OC chỉ được chốt ở 1 costsheet; cùng Main OC có thể có nhiều Summary OC ở các costsheet khác nhau.
- Giả định: Gửi duyệt phiên bản ≥ 2 mà không đổi giá bán, giá vốn, GP% thì duyệt tự động.
- Giả định (triển khai): Thêm UC-31..UC-39 cho các bảng và bước xem trước mà màn hình cần; các UC này chỉ áp dụng BR có
  sẵn.
- Giả định (triển khai): Khi bảng còn trống, app tạo sẵn bộ định mức, bộ tham số, hệ số mã ES17020213 / ES17020413 và
  các danh mục theo số của file Excel, hiệu lực 2026-01-01.
- Giả định (triển khai): BR-20 hệ số nhân công Se làm đúng như file Excel: chia cho số người phân bổ theo cọc
  (round(33 × số cọc ÷ tổng cọc)), không chia thêm số ca; làm theo câu chữ tài liệu thì lệch nặng so với 4 file thật.
- Giả định (triển khai): BR-20 bấm đốt carbon có tính phí (tốc độ 400, 28 cọc theo bảng định mức). Trong 4 file Excel
  thật phần này bị lỗi công thức nên bằng 0; vì vậy mã có sợi "+ CB" cho GP% thấp hơn file cũ 0,01–0,03 điểm %. Bài
  kiểm tra AC-09 đặt phí bấm đốt = 0 để so đúng với file. (sửa 2026-11-30: thay bằng giả định của mở rộng 2026-11-30
  bên dưới)
- Giả định (triển khai): BR-25 mọi chi phí hóa chất công đoạn ngoài quy trình TCDN chia (1 − tiêu hao) như tài liệu;
  dòng "Kiểm trung gian" Excel tự thêm khi có WR không làm vì tài liệu không nêu.
- Giả định (triển khai): BR-27 Vải Nhuộm dùng cùng công thức thanh lý B/C cho cả HCM và TCDN.
- Giả định (triển khai): Quyền: không có người đăng nhập (chạy kiểm thử) = mọi vai trò; quản trị viên mở mọi ứng dụng =
  SO + Trưởng đơn vị. Người không có vai trò SO chỉ xem các màn hình Phòng SO (PD vẫn thêm / sửa mã vải).
- Giả định (triển khai): Ngày nhập giá sợi (BR-44) đổi thành hôm nay khi sửa giá / đơn vị giá hoặc bấm xác nhận; sao
  chép và phiên bản mới giữ ngày cũ.
- Giả định (triển khai): Tỷ lệ % hiện trên màn hình nhân 100 (ví dụ 2,4%), lưu dạng 0..1.
- Giả định (triển khai): Các thẻ trong màn hình Costsheet luôn tải sẵn (không tải khi mở thẻ) để không mất số đang gõ.
- Giả định (triển khai): "Gửi duyệt" lưu số đang nhập rồi gửi duyệt trong một lần bấm.
- Giả định (triển khai): Xuất Excel khi không có dòng nào vẫn có 1 dòng trống để giữ tiêu đề cột.
- Mở rộng 2026-11-23: chi số (dòng Se, cone) và độ săn gõ tự do; app tự đổi chi số chuyển đổi theo quy luật sheet "Dữ
  liệu" (BR-81), tự xác định hệ sợi (BR-83), thêm bảng spandex trong bộ định mức (4.5.13, BR-84), độ săn 50-3.000
  (BR-82). Phiếu đã lưu không đổi.
- Mở rộng 2026-11-23: Phòng SO toàn quyền trên costsheet (lập để thử, sửa, duyệt, tự duyệt; BR-31, BR-51..BR-53, BR-85);
  phiếu do người chỉ có vai trò SO lập thuộc team "SO", không lẫn vào FS1 / FS2. Phiếu đã lưu giữ nguyên team.
- Mở rộng 2026-11-23: Hệ số số lượng (BR-23) hiện rõ ở đầu thẻ Ngành Dệt kèm lý do, và trong bảng công đoạn (cột "Nhân
  hệ số SL", "Thành tiền sau hệ số"); cách tính không đổi.
- Giả định (triển khai, mở rộng 2026-11-23): Đọc chi số từ tên sợi (BR-86):
  - filament "…nD/fF/k" -> "nD", thêm "/k" khi k ≥ 2;
  - spun "N/1" -> "N", "N/k" -> "N/k";
  - bỏ phần tỷ lệ trong ngoặc như "(65/35)";
  - các phần nối bằng " + " theo thứ tự trong tên; có chữ carbon thì thêm " + CB";
  - ví dụ "WHITE CACBON 20D/3F/1" -> "20D + CB", "TC 45/2 (65/35)" -> "45/2".
- Giả định (triển khai, mở rộng 2026-11-23): "SP 40/2" dùng spandex 40 (bỏ "/2"), khớp chi số "40/2 + SP 40/2" của danh
  sách.
- Mở rộng 2026-11-26: bảng cone thay 2 ô cone 1 / cone 2 (4.14a); app tự xác định sợi se chung (carbon, spandex đi
  kèm sợi chính) / se riêng (các sợi chính khác nhau) và gợi ý mỗi cone 1 dòng (BR-100, thay BR-87); bảng chỉ hiện khi
  có Se Ngang. Quy luật kiểm trên 163 mã vải có ≥ 2 sợi se ngang (EF27920021 se chung, EF15690111 se riêng). Phiếu đã
  lưu giữ số cone cũ.
- Giả định (mở rộng 2026-11-26): Sợi phụ nhận biết theo tên sợi (danh sách chữ ở BR-100 a); sợi carbon / spandex có tên
  khác danh sách thì sales tự gộp trong bảng cone.
- Giả định (mở rộng 2026-11-26, sửa 2026-12-04: nay theo BR-159, hai sợi này se chung thành 1 sợi "75D/2"): Hai sợi chính khác loại nhưng cùng chi số và cùng độ săn (như EC 75D và EY 75D) gộp 1
  dòng cone vì dòng Se cũng gộp như vậy; tiền cone như nhau vì tính theo kg × định mức của chi số.
- Giả định (triển khai, mở rộng 2026-11-26): Phiếu lưu trước được chuyển sang bảng cone ngay khi mở (không cần cập
  nhật dữ liệu); lần lưu tiếp theo ghi bảng cone. Hai sợi chính cùng chi số và độ săn đã gộp 1 dòng Se (BR-86) nên
  carbon đi kèm được gộp vào cả dòng đó (ví dụ EF32090024: "150D + 20D"); sales tách lại trong bảng cone nếu cần.
- Giả định (triển khai, mở rộng 2026-11-26): Hai bài kiểm tra cũ của AC-60 (BR-87) được đổi theo BR-100 vì BR-87 đã bỏ;
  phần AC-60 vẫn đúng (1 chi số -> điền sẵn, sales sửa thì giữ) vẫn được kiểm tra.
- Mở rộng 2026-11-27: sắp xếp lại Màn hình 2 cho dễ thấy chỗ nhập: Thông tin đơn chỉ hiện ô chính + mục "Thông tin
  thêm"; Chuỗi nhu cầu thành thẻ riêng; ✏️ trên thẻ có ô nhập; dải xanh "Nhập liệu" / xám "Chỉ xem"; dòng hướng dẫn 4
  bước. Không đổi dữ liệu, quy tắc, công thức (AC-89..AC-93).
- Giả định (mở rộng 2026-11-27): "Khung nhập liệu màu khác" làm bằng dải tiêu đề nền xanh vì ứng dụng không tô được cả
  nền khung; thẻ Giá bán & lợi nhuận cũng mang ✏️ vì sales nhập giá bán ở đó.
- Mở rộng 2026-11-27 (sau khi dùng thử): nhập giá sợi phải chờ sau mỗi ô -> bảng nhập nhiều dòng nhập liền, nút "Áp
  dụng & tính" dưới bảng (người dùng chọn cách a); UC-16 sửa, AC-94.
- Mở rộng 2026-11-27 (duyệt hàng loạt): Màn hình 3 - bảng Chờ tôi duyệt nhiều cột để Trưởng team nhìn bên ngoài mà
  duyệt, tick nhiều phiếu + "Duyệt các phiếu đã chọn" (UC-47), trả lại ngay trên bảng (UC-22); phiếu gia công nhuộm cũng
  duyệt nhiều phiếu (UC-48); cột Cần chú ý (BR-101), so phiên bản đã duyệt (BR-103), quy tắc duyệt nhiều phiếu (BR-102);
  AC-95..AC-100. Không có khung xem nhanh (người dùng chọn 6b). Không đổi dữ liệu đã lưu.
- Giả định (mở rộng 2026-11-27, duyệt hàng loạt): "Ngày gửi duyệt" lấy từ lần "Gửi duyệt" gần nhất trong lịch sử phiếu;
  phiếu duyệt tự động không vào bảng này vì không qua Chờ duyệt.
- Mở rộng 2026-11-30 (bấm đốt): BR-20 sửa câu chữ - thời gian bấm đốt không chia hiệu suất, tốc độ và số cọc lấy từ dòng
  "BẤM ĐỐT - CARBON" của bộ định mức theo ngày tính giá (người dùng chọn 1a, 2a); cách tính và kết quả không đổi; phiếu
  đã lưu giữ nguyên số; AC-101, AC-102.
- Giả định (mở rộng 2026-11-30): Bấm đốt carbon tính theo tốc độ, số cọc của dòng BẤM ĐỐT - CARBON trong bộ định mức
  (trên dữ liệu dev: 400 trước 30/11/2026, 350 ngày 30/11/2026, 300 từ 01/12/2026; 28 cọc). File Excel mới (EF2551) có
  tính bấm đốt, tốc độ 350 gõ thẳng trong công thức ô AT3 sheet "DM Se 2025" (bảng "DM 2025" ô G27 ghi 400); 4 file cũ thì
  không, vì lỗi công thức.
- Mở rộng 2026-11-30 (rút lại): chủ phiếu / SO rút costsheet và phiếu gia công đang Chờ duyệt về Nháp (UC-49, UC-50,
  BR-104; BR-30, BR-99 sửa), lý do không bắt buộc, lịch sử costsheet ghi "Rút lại"; không thêm "gỡ duyệt" (người dùng
  chọn 8a: phiếu đã duyệt muốn sửa thì Tạo phiên bản mới); AC-103..AC-106. Không đổi dữ liệu đã lưu.
- Mở rộng 2026-11-30 (quy trình chuẩn): thẻ Nhuộm (Màn hình 2) và Chi tiết dòng (Màn hình 8) hiện dòng "Quy trình chuẩn"
  như ô D90 sheet CostSheet file TCDN (UC-51, BR-105, AC-107..AC-109); chỉ xem, không đổi cách tính, không đổi dữ liệu đã lưu.
- Mở rộng 2026-11-30 (Process reference): SO tải file quy trình ngành theo mã hàng / OC (F-10, 4.25, 4.26, UC-52, UC-53);
  thẻ Nhuộm và Chi tiết dòng hiện "Process reference" (UC-54, BR-107) và nút lấy công đoạn ngoài quy trình (UC-55, BR-108,
  BR-109); AC-110..AC-115. Không đổi cách tính, không đổi dữ liệu đã lưu (chỉ thêm bảng mới).
- Giả định (mở rộng 2026-11-30, Process reference): người tải file bây giờ là SO; sau này giao cho ngành Nhuộm TCDN (cần
  vai trò mới, làm cùng phần "duyệt giá ngành" – đợt sau). Bảng đổi tên BR-108 lấy từ sheet "Tên Công Đoạn" file TCDN, các
  tên ngành viết khác (Squeezing, Drying, Pre-Setting, Curring, Peaching, Enzym, Brushing, Kimo, DWR) do AI ghép
  theo nghĩa, người dùng xác nhận; Rapid = máy nhuộm cao áp nói chung -> Dyeing (người dùng); Wicking = tính năng, Laminating = gia công ngoài (người dùng). Bảng đổi tên cố định
  trong app; muốn sửa thì làm mở rộng.
- Để sau (người dùng chọn 2026-11-30): phần duyệt giá ngành so quy trình thật của OC với công đoạn Sales đã nhập và báo
  ngành kiểm tra.
- Giả định (mở rộng 2026-11-30, quy trình chuẩn): người dùng chốt chuỗi Yarn dyed "Chuẩn Bị-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói" khi bộ định mức để trống ô này;
  khi Phòng SO điền ô đó ở bộ định mức mới thì app dùng chữ trong bộ định mức. HCM hiện nhãn với giá trị trống theo yêu cầu.
- Giả định (mở rộng 2026-11-30, rút lại): phiếu gia công nhuộm không có lịch sử thao tác nên hộp xác nhận không có ô lý
  do; người duyệt không được báo riêng (ứng dụng không gửi email), phiếu chỉ biến khỏi bảng "Chờ tôi duyệt".
- Giả định (triển khai, mở rộng 2026-11-23): Chi số "34/2 + CB" trong danh sách là 333 (đã làm tròn), công thức ra 332,71;
  vì số trong danh sách được ưu tiên nên kết quả không đổi.
- Giả định (triển khai, mở rộng 2026-11-23): Người có SO và cả 2 team, hoặc chỉ có SO, lập phiếu thuộc team "SO". Khách
  hàng do người chỉ có SO thêm có team "Chung".
- Giả định (triển khai, mở rộng 2026-11-23): Dòng Se gợi ý chỉ tạo 1 lần; sales xóa hết dòng thì không tạo lại.
- (thay bởi BR-89..BR-91 từ 2026-11-25) Giả định (triển khai, đổi giao diện 2026-11-23): "Chọn gia công thì không hiện Dệt và Sợi" được hiểu theo cách tính
  hiện có: chỉ khi Hình thức bán = Vải Nhuộm thì chi phí Dệt và Sợi bằng 0, nên mới ẩn 2 thẻ đó. Loại đơn hàng "Gia
  Công" hiện vẫn tính sợi và dệt như file Excel. Đơn sales gia công nhuộm (khách đưa mộc) hiện chọn Hình thức bán = Vải
  Nhuộm và giá mộc = 0. Phiếu gia công nhiều mã / nhiều OC trên 1 lần tính thuộc đợt 3 (NGC). Muốn Loại đơn "Gia Công"
  tự bỏ chi phí sợi và dệt thì cần đổi quy tắc tính (Prompt 05).
- Giả định (triển khai, đổi giao diện 2026-11-23): Thanh lý B/C hiện thành 1 dòng riêng (số âm) trong Chuỗi nhu cầu, để
  tổng khớp đơn giá.
- Mở rộng 2026-11-23 (sửa 5 điểm):
  - bảng định mức chia thẻ Dệt / Nhuộm HCM / Nhuộm TCDN / Danh mục;
  - công đoạn ngoài quy trình TCDN chỉ còn 28 công đoạn có định mức;
  - cone 1 điền sẵn SL và chi số (BR-87);
  - phiếu tự tính khi đổi ô, bỏ nút "Tính lại" (UC-16);
  - dòng Se gợi ý tự cập nhật (BR-86 sửa).
- Mở rộng 2026-11-25:
  - tham số chia theo ngành;
  - discount sản lượng thành bảng 4.6.1 theo bậc như quy định công ty (bỏ chia đều cho bộ mới);
  - % B/C thành bảng 4.6.2;
  - giá thanh lý mặc định 0;
  - tạo sẵn bộ tham số hiệu lực 25/11/2026; bộ cũ giữ nguyên.
- Mở rộng 2026-11-25 (2 loại gia công): Hình thức bán thêm Gia công dệt (chỉ tính chi phí dệt, hiện số kg sợi khách
  giao) và Gia công nhuộm (chỉ tính chi phí nhuộm, hiện số mét mộc khách giao); không trừ thanh lý B/C; % B/C có 2 dòng
  mới; chọn gia công thì Loại đơn tự thành "Gia Công". Thay giả định "đổi giao diện 2026-11-23" về Loại đơn Gia Công.
- Mở rộng 2026-11-25 (phiếu gia công nhuộm nhiều mã): Màn hình 8 mới; phiếu nhiều dòng mã hàng / OC, mã hàng và độ co
  sales gõ, tính đúng file NGC (hệ số vận hành, hóa chất công đoạn không chia độ co, số lần xử lý thêm, báo giá riêng),
  duyệt 1 lần cả phiếu, xuất Excel như sheet Output; đơn vị gia công mặc định TCDN, vẫn chọn được HCM. Gia công dệt giữ
  như costsheet thường (không nhập giá sợi). Sửa BR-02 (chữ G đầu mã).
- Giả định (mở rộng 2026-11-25, phiếu gia công): Phiếu gia công nhuộm 1 mã trên Màn hình 2 (Hình thức bán = Gia công
  nhuộm) vẫn giữ để không mất dữ liệu; cách làm chính cho hàng nhận gia công là Màn hình 8.
- Giả định (mở rộng 2026-11-25, phiếu gia công): Tỷ giá lấy theo tháng như costsheet (file NGC gõ tay); giá nhận gia
  công nhập đ/m.
- Giả định (mở rộng 2026-11-25, phiếu gia công): Hóa chất bảng × số lần xử lý thêm (không phải 1 + n) đúng như file NGC.
- Giả định (triển khai, phiếu gia công 2026-11-25): WR trên phiếu gia công tính như costsheet TCDN hiện có. Đã đối
  chiếu file NGC: giá hóa chất WR theo nhóm g/m2 và 6 khoản của dòng WR giống bộ định mức; chỉ khác 2 điểm: (1) file NGC
  không chia 6 khoản WR cho (1 − tiêu hao 1%), app có chia (lệch khoảng 4,6 đ/m); (2) file NGC tự cộng thêm chi phí
  Kiểm Trung Gian (khoảng 82 đ/m) mỗi khi có WR, app thì không (sales tick Kiểm Trung Gian nếu có). Chờ người dùng chốt.
- Giả định (triển khai, sửa lỗi 2026-11-25, người dùng chốt): WR chạy trên máy tenter nên chi phí WR vẫn ÷ (1 − 1%);
  tiêu hao nhuộm KHÔNG cộng 1% của WR (4% tiêu chuẩn = 3% nhuộm + 1% hoàn tất); chọn WR thì app tự thêm dòng "Kiểm
  trước WR" (Kiểm Trung Gian) như file TCDN (dòng 104), tiêu hao của dòng này cộng vào tiêu hao nhuộm; sales tick thêm
  Kiểm Trung Gian thì tính thêm 1 dòng như file. Áp dụng cho costsheet TCDN và phiếu gia công nhuộm TCDN.
- Giả định (triển khai, phiếu gia công 2026-11-25): Thông báo lỗi mã vải (BR-02) giữ nguyên câu cũ, vì đã được kiểm
  tra trong bài kiểm thử cũ; chỉ sửa cách bỏ chữ G.
- Giả định (triển khai, phiếu gia công 2026-11-25): Excel F-09 có 2 sheet (`Thông tin`, `Output`) thay vì đầu phiếu nằm
  trên cùng sheet Output.
- Giả định (mở rộng 2026-11-25, gia công): Mỗi phiếu gia công 1 mã vải; nhiều mã / nhiều OC trình 1 lần làm ở đợt 3
  (NGC), trước mắt dùng "Sao chép".
- Giả định (mở rộng 2026-11-25, gia công): Ngưỡng GP% / OP% của phiếu gia công dùng chung ngưỡng của bộ tham số.
- Giả định (triển khai, gia công 2026-11-25): Ở khung "Tạo costsheet mới", chọn gia công mà để Loại đơn mặc định "Sản
  Xuất" thì app lưu Loại đơn "Gia Công"; chọn Loại đơn khác thì giữ lựa chọn đó.
- Giả định (triển khai, gia công 2026-11-25): Phiếu Vải Nhuộm vẫn kiểm tra giá sợi như trước (không đổi); chỉ 2 loại gia
  công bỏ kiểm tra giá sợi và hạn giá sợi.
- Giả định (mở rộng 2026-11-25, gia công): Gia công dệt vẫn tính chi phí Se (nếu có) và gia công ngoài, vì đây là chi phí
  của ngành Dệt.
- Giả định (mở rộng 2026-11-25): Quy định ghi "loại đơn căn cứ mã OC trên ERP"; app vẫn dùng ô Loại đơn hàng sales chọn
  (chưa tự suy ra từ OC).
- Giả định (mở rộng 2026-11-25): Độ co tối thiểu giữ một số chung 5% (không tách theo nhà máy / nguyên liệu).
- Giả định (triển khai, mở rộng 2026-11-25):
  - Bộ tham số ban đầu khi cài mới (01/01/2026) giữ giá thanh lý 15.000 / 5.000 và cách chia đều kiểu Excel, để 4 costsheet thật vẫn khớp; giá thanh lý = 0 nằm ở bộ hiệu lực 25/11/2026.
  - Bộ 25/11/2026 chỉ tự tạo khi đã có bộ cũ trước ngày đó (máy đang dùng); máy cài mới thì SO tự lưu bộ mới.
  - Bảng Dệt ghi đúng "1 < SL < 5.000" nên 0–1 m mộc không khớp dòng nào: hệ số 1 kèm cảnh báo.
  - Sửa tay các tham số rời cũ trên phiếu chỉ còn tác dụng với bộ tham số lưu trước 25/11/2026.
  - Chưa chọn hình thức bán thì % B/C lấy dòng Vải Thành Phẩm.
- Giả định (triển khai, sửa 5 điểm 2026-11-23):
  - Ô cone 1 để trống luôn lấy theo gợi ý (xóa ô thì gợi ý quay lại).
  - Không gợi ý cone cho Vải Nhuộm.
  - Dòng "Có thay đổi chưa lưu" chỉ mất khi lưu, kể cả khi sales gõ lại số cũ.
  - Gợi ý dòng Se mà sales đã sửa hoặc xóa thì không tạo lại.
- Giả định (mở rộng 2026-11-23): Tự tính chạy cho cả phiếu sau mỗi thay đổi (khoảng 1 giây); nếu chậm sẽ cân nhắc quay
  lại nút bấm.
- Giả định (mở rộng 2026-11-23): Phiếu team "SO" vẫn hiện trong Danh sách costsheet và xuất Excel (lọc Team = SO để
  tách); không có màn hình hay luồng riêng cho phiếu thử.
- Giả định (mở rộng 2026-11-23): Danh sách 56 chi số và 17 độ săn cũ giữ làm gợi ý; số chuyển đổi trong danh sách được
  ưu tiên hơn công thức.
- Giả định (mở rộng 2026-11-23): Chỉ dùng hằng số 5.316 cho spun và 20 cho CB như file Excel; nếu cần đổi thì làm thành
  tham số ở lần mở rộng sau.
- Giả định (triển khai): Phần kiểm tra mẫu ("ping") do khung tạo sẵn được giữ lại (không có màn hình nào dùng) vì bài
  kiểm thử đi kèm không được phép xóa.
- Mở rộng 2026-12-02 (duyệt giá ngành, đợt 1: Nhuộm HCM và Nhuộm TCDN): vai trò ngành, Màn hình 9 "Duyệt giá ngành", Màn
  hình 10 "Yêu cầu Sales", nhóm "Ngành yêu cầu" ở Việc chờ tôi, dòng "Kiểm của ngành" trên phiếu (4.27..4.29, F-11, F-12,
  UC-56..UC-64, BR-110..BR-118, AC-116..AC-123). Không đổi cách tính, luồng duyệt của Sales, dữ liệu đã lưu (thêm bảng mới;
  quy trình ngành thêm 2 cột có giá trị mặc định).
- Giả định (mở rộng 2026-12-02, người dùng chốt): kiểm của ngành không chặn Duyệt / Chốt đơn; báo cả thiếu lẫn dư; áp dụng
  costsheet và phiếu gia công (theo dòng); phiếu Chờ duyệt bị từ chối -> Trả lại; phiếu đã duyệt bị từ chối -> Sales tạo
  phiên bản mới; duyệt hàng loạt gồm cả dòng có lệch mà ngành không đánh Từ chối; ô để trống thì không so.
- Không làm được (docs/capabilities.md): gửi email cho Sales / ngành. Thay bằng báo trong app (Việc chờ tôi, Màn hình 9 / 10)
  và xuất Excel F-12 để tự gửi.
- Giả định (triển khai 2026-12-02): người có vai trò ngành xem được (chỉ xem) costsheet / phiếu gia công của nhà máy mình để bấm "Mở phiếu"; phiếu gia công chưa lưu lúc gửi duyệt nên "Ngày gửi duyệt" của dòng gia công là lúc phiếu đổi gần nhất; trang "Duyệt giá ngành" và "Yêu cầu Sales" cần quản trị viên cấp quyền màn hình như các trang khác.
- Giả định (triển khai 2026-12-02, báo cáo doanh thu): GC ngoài của phần nhuộm = các dòng "Gia công ngoài" / "Gia công" của kết quả tính (app tính chúng vào Vật tư, báo cáo tách ra); GC ngoài của phần dệt = các công đoạn "Gia công …" chia cho mét mộc; OC chưa duyệt nhưng đang Chờ duyệt vẫn lấy đơn giá (khi không có phiếu đã duyệt); ngành Dệt HCM chưa gửi được yêu cầu Sales (làm cùng duyệt giá ngành Dệt).
- Mở rộng 2026-12-02 (duyệt giá ngành Dệt, người dùng "ok" toàn bộ đề xuất 1a 2a 3a 4a 5a): BR-125, BR-126, AC-131..AC-133; Màn hình 9 / 10 / 11 có thêm ngành "Dệt HCM"; không đổi dữ liệu đã lưu.
- Để sau (người dùng chọn 2026-12-02): so công đoạn bên
  Nhuộm HCM khi có file mẫu và bảng đổi tên công đoạn HCM; dòng Process reference cho HCM.

- Mở rộng 2026-12-02 (báo cáo doanh thu ngành): vai trò `NGANH_DET_HCM`, Màn hình 11 "Báo cáo doanh thu" (4.30, F-13, F-14,
  UC-65..UC-68, BR-119..BR-124, AC-124..AC-130) cho Nhuộm HCM (phần vải dệt), Nhuộm TCDN và Dệt HCM. Không đổi cách tính
  giá, không đổi dữ liệu đã lưu (thêm bảng mới).
- Giả định (mở rộng 2026-12-02, người dùng chốt 1a 2a 3a 4a 5b 6a): sản lượng do ngành tải; đơn giá theo phiếu Sales đã
  duyệt; loại hàng tự suy ra; USD theo tỷ giá tháng; làm cả 3 ngành; có chốt tháng. Phần vải đan trong báo cáo Nhuộm HCM
  không có trong app (app chỉ tính giá vải dệt). OC không có phiếu (hàng HT…) lấy đ/m từ file nếu ngành điền.
- Mở rộng 2026-12-02 (tải costsheet từ Excel, người dùng chọn 1a 2a 3a 4a 5a 6b, vòng 2 "ok" toàn bộ đề xuất): 4.31,
  F-15, UC-69..UC-71, BR-127..BR-130, Màn hình 1 nút "Tải costsheet từ Excel", Màn hình 2 phần "So sánh với file Excel",
  AC-134..AC-139. Không đổi cách tính giá, không đổi dữ liệu đã lưu (thêm bảng mới 4.31).
- Giả định (triển khai 2026-12-02, tải từ Excel): ô Excel đọc theo vị trí của 2 mẫu (khách hàng E4, thị trường H4, loại đơn L4, PO D5, style F5, hình thức bán H5, ngày giao L5, giá mộc H6, ngày tính giá L6, mã vải D9, số mét D11, tỷ giá D13; sợi dòng 21-38 cột D tên, E giá, F tỷ lệ, K sợi cặn, O Se, P Hồ; Se dòng 51-68; cone G73 / G74; nhuộm TCDN D86 / G86 / dòng 92-113, HCM D88 / F88 / J88 / dòng 91-109; giá bán cột F, tham số cột H của phần Giá bán); ô giá bán / chi phí của file là VND; số 0 ở ô giá bán = chưa nhập; "Chi phí phát sinh" TCDN loại "Nhuộm" -> Nhuộm, loại khác -> Partial, tiêu hao lấy ô F90; công đoạn ngành chỉ so cho TCDN (HCM chưa có quy trình ngành).
- Sửa 2026-12-02 vòng 3 (người dùng "ok" 1a 2a 3a 4a): tick Se / Hồ, bảng Se, cone do app tự xác định, file chỉ để so; thêm BR-131 điểm bất thường (4.31b), AC-140.
- Mở rộng 2026-12-03 (tải costsheet từ Excel, vòng 4 sau khi thử 13 file DT T10; người dùng chọn 1a 2a 3a 4a 5a): BR-86 sửa
  (sợi carbon se chung với sợi chính trong bảng Se, chi số spun se đôi lấy theo tên sợi của mã vải, áp dụng cho mọi phiếu kể
  cả phiếu làm tay), BR-127 sửa (tìm trang tính giá theo tiêu đề, Sales chọn khi có nhiều trang; báo rõ mẫu cũ trước 2025 và
  file gia công nhuộm), BR-129 sửa (tên khách hàng viết tắt); AC-141..AC-145; AC-57, AC-62, AC-137 sửa. Không đổi dữ liệu
  đã lưu, không thêm bảng.
  - Giả định: phiếu đang có dòng Se do app gợi ý (chưa sửa tay) sẽ đổi theo cách gộp mới ở lần "Tính lại" kế tiếp; dòng Se
    Sales đã sửa / tự thêm, phiếu đã gửi duyệt hoặc đã duyệt giữ nguyên. Ba bài kiểm tra cũ của AC-57, AC-62 (tách dòng
    carbon) và AC-137 (trang tên khác bị từ chối) được đổi theo quy tắc mới vì người dùng đã đổi quy tắc đó.
  - Giả định: tải file gia công nhuộm (thư mục GC) chưa làm, để đợt sau (người dùng chọn 5a).
- Giả định (tải từ Excel): giá trị danh sách trong file (thị trường, nguyên liệu, cấp màu, công đoạn…) so không phân biệt
  hoa thường, bỏ dấu cách thừa; cấp màu TCDN tiếng Anh (White…) và HCM tiếng Việt (Trắng…) như file; ô có lỗi công thức
  (#N/A…) ở phần kết quả chỉ làm trống ô Excel của bảng so sánh.
- Mở rộng 2026-12-03 (**đợt 2 – báo giá ngành Nhuộm TCDN**; người dùng "ok" toàn bộ đề xuất 2 vòng, riêng: bảng đơn giá hóa
  chất do **SO** tải; tính đủ mọi hóa chất trong toa (1a); Santa thiếu số yard = "Chưa đủ toa" (2a); Bonding khổ mặc định
  60 inch sửa được (3a); báo giá từng mặt hàng tính tiêu hao / co **như costsheet** (4a); đơn giá theo phút do SO quản lý trong
  bộ định mức, nạp sẵn bản đang áp dụng (5a); đơn giá < 500 = USD, file mẫu thêm cột Loại tiền tự điền (6a)): vai trò
  `TCDN_BAO_GIA_HC`, `TCDN_BAO_GIA_QT`, `TRUONG_NGANH_TCDN`; 4.5.14, 4.32..4.35, 4.16 / 4.22 thêm trường; F-05 thêm sheet,
  F-16..F-19; UC-72..UC-89; BR-132..BR-147; Màn hình 12..15, Màn hình 2 / 3 / 5 / 8 sửa; AC-146..AC-161. Không đổi cách tính
  của phiếu đã có; dữ liệu đã lưu giữ nguyên (trường mới để trống = gõ tay như trước; thêm bảng mới).
  - Giả định: báo giá hóa chất tải từ file F-17 lưu thẳng **Đã duyệt** (đang dùng thật), nguồn "File ban đầu"; giá app tính
    lại theo bảng đơn giá hóa chất của SO, dòng khác giá file được liệt kê để ngành kiểm.
  - Giả định: USD của báo giá dùng tỷ giá tháng của ngày tính (4.4), không dùng ô tỷ giá riêng của file (D8 = 25.930); giá USD
    của hóa chất mua dùng tỷ giá của bảng đơn giá hóa chất (SO nhập, mặc định tỷ giá tháng).
  - Giả định: các sheet `HC CPB Tenter`, `Cost per m not shrinkage` của file báo giá hóa chất không đưa vào (costsheet đã có
    bảng hóa chất CPB / Tenter 4.5.11 và quy trình chuẩn 4.5.10). Sheet `Cation&AK` làm thành loại "Thuốc nhuộm đặc biệt"
    (BR-147, người dùng chọn 8a ở vòng giao diện, cùng câu trả lời "ok").
  - Giả định: Sales chọn giá chỉ cho phiếu TCDN; phiếu HCM không đổi. Giá đã chọn không tự đổi khi báo giá đổi (BR-139).
  - Giả định (triển khai, thử file thật 2026-12-03): hóa chất pha (WP20) luôn tính theo thành phần như ô DK2 của file, kể
    cả khi bảng đơn giá có dòng cùng tên (file đơn giá có dòng WP20 76.782 đ/kg, file báo giá dùng 70.819); dòng Bonding
    chỉ ghi gam keo / m (cột R, khổ 60 inch) -> gam keo / m2 = R ÷ 1,524; mã trùng trong file (CT-325 ở 2 dòng) -> dòng sau
    nhận mã mới và cả hai nằm trong bảng "khác giá file".
  - Giả định: trưởng ngành TCDN duyệt được báo giá do chính mình lập; trưởng ngành không lập báo giá trừ khi có thêm vai trò
    người báo giá.
- Mở rộng 2026-12-03 (**email**; người dùng chọn đề xuất 2 vòng, riêng: báo cáo doanh thu **không gửi theo lịch** mà gửi khi
  ngành lưu báo cáo sau bước kiểm tra; email buổi sáng **thứ Hai..thứ Sáu**): 4.36..4.38; UC-90..UC-96; BR-148..BR-158; BR-115
  sửa; Màn hình 16, 17, Màn hình 3 / 8 / 13 sửa; AC-162..AC-173. Việc chính và cách tính không đổi; dữ liệu đã lưu giữ
  nguyên (thêm 3 bảng mới, chưa ai có email -> chưa ai nhận cho tới khi SO / từng người điền).
  - Giả định: hộp thư chung của ứng dụng do IT cấp, quản trị viên điền một lần (người dùng đang xin IT); quản trị viên bật
    việc tự gửi email buổi sáng một lần. Email buổi sáng chỉ chạy khi ứng dụng đặt trên máy chủ công ty.
  - Giả định: người duyệt nhận E-01 / E-03 là trưởng team của team phiếu và trưởng đơn vị (BR-53), không gửi SO (SO duyệt
    thay được nhưng không phải người duyệt chính).
  - Giả định: gửi email cho khách hàng (địa chỉ ngoài công ty) được, trừ khi IT giới hạn chỉ gửi trong công ty; khi đó email
    báo "không gửi được" kèm lý do.
  - Giả định: email chỉ báo tin và có đường dẫn; mọi thao tác (duyệt, trả lại…) vẫn làm trong app, không bấm duyệt trong email.
- Giả định (triển khai, email 2026-12-03): "Gửi lại" dùng đúng tiêu đề và nội dung đã lưu; người nhận được tính lại theo
  email hiện có của những người nhận cũ (email gửi bằng tay: gửi lại đúng các địa chỉ cũ); file đính kèm (F-09, F-14, F-18)
  được tạo lại từ số liệu hiện tại.
- Giả định (triển khai, email 2026-12-03): đường dẫn trong email mở thẳng costsheet hoặc phiếu gia công; các email khác mở
  đúng màn hình (Việc chờ tôi, Báo giá hóa chất, Yêu cầu Sales…).
- Giả định (triển khai, email 2026-12-03): email "Việc chờ tôi" buổi sáng cho Sales chỉ liệt kê yêu cầu báo giá đã được trả
  lời (từ chối hoặc đã có giá, chưa dùng); ngày lễ trong lịch nghỉ và thứ Bảy, Chủ nhật không gửi.
- Giả định (triển khai, email 2026-12-03): E-11 (đơn giá hóa chất mới) đếm số báo giá hóa chất đã duyệt bị đổi giá.
- Giả định (triển khai, email 2026-12-03): "cập nhật lần n" của E-12 = số lần lưu báo cáo tháng đó trước đây + 1.
- Giả định (triển khai, email 2026-12-03): bảng của khung dùng chung không tô đỏ cả dòng được, nên dòng chưa gửi được có dấu
  🔴 ở cột Trạng thái và dải đỏ phía trên bảng.
- Mở rộng 2026-12-04 (**sợi ngang se chung**, người dùng chọn 1a 2a 3a 4a): BR-159 mới; BR-86, BR-100 b sửa; Màn hình 2 thẻ
  Ngành Dệt thêm dòng nhắc; AC-174..AC-180, AC-85 sửa. Kiểm trên 2.829 mã vải bằng chính app (sau khi làm): 26 mã đổi (20 mã 2 sợi khác
  tên, 6 mã 2 sợi cùng tên), 3 mã chỉ hiện nhắc "Kiểm tra se chung" (EF27880121, EF27990121, EF28410021); mã sợi
  chia 2 dòng 50%, tỷ lệ chênh và sợi ghép có dấu "+" không đổi. Dữ liệu đã lưu giữ nguyên.
  - Giả định: ngưỡng "gần bằng nhau" 10%: trong dữ liệu, các nhóm se chung chênh tối đa 5%, các nhóm khác chênh từ 38%.
  - Giả định: sau khi sửa, AI tạo phiên bản 2 của CS-TOYO-2026-00013 (Se "75D/2", cone "75D/2") và gửi duyệt để người
    dùng duyệt lại; phiên bản 1 đã duyệt giữ nguyên.
- Mở rộng 2026-12-08 (**thanh lý B/C mới + thuế (%) từng dòng sợi**, theo email sales và file Excel 2026 12 08; người
  dùng "ok" toàn bộ đề xuất a): BR-27, BR-19, BR-128 b sửa; BR-160 mới; trường tax_rate (4.12, mặc định 0); Màn hình 2
  thẻ Sợi thêm cột Thuế (%) và Tiền thuế (đ), Chuỗi nhu cầu ghi thuế và số mét B/C bán được; AC-181..AC-188. Kế hoạch:
  `docs/plans/woven_costing-extension-20261208-bcthue.md`.
  - Giả định: giá thanh lý mộc B/C dùng chung bc_fabric_price với TP B/C (như ô L43 của file Excel).
  - Giả định: mức thuế do Sales tự nhập theo xác nhận của Xuất nhập khẩu / Kế toán; app không có bảng thuế, không có ô
    xuất xứ.
  - Giả định: bộ tham số đang dùng (25/11/2026) có giá thanh lý TP B/C = 0, nên phần B/C chỉ đổi số khi giá này > 0.
- Mở rộng 2026-12-08 (b) (**việc 4–7**: tải costsheet trống khách hàng, mở + duyệt ngành ngay trên phiếu, "Không duyệt"
  phiếu gia công, tải phiếu gia công nhuộm từ Excel; người dùng "ok" 1a..7a, việc 5 thêm A a, B a): BR-129 sửa; BR-161..
  BR-168, UC-97..UC-100, F-20, 4.39 (bảng mới) mới; Màn hình 1, 2, 8, 9 sửa; AC-189..AC-200. Kế hoạch:
  `docs/plans/woven_costing-extension-20261208-viec4-7.md`.
  - Giả định: chỉ nhận mẫu gia công TCDN; mẫu HCM làm khi có file mẫu.
  - Giả định: tỷ trọng màu (Blended) không có trong file NGC, Sales nhập trên app trước khi gửi duyệt.
  - Giả định: SO thấy khung duyệt ngành như ở Màn hình 9 (chọn ngành).
- Mở rộng 2026-12-09 (**1 OC = 1 costsheet, gom Lưu OC + Chốt đơn, báo cáo doanh thu chọn phiếu chốt đơn + gửi yêu cầu
  Sales từng dòng + tính lại, dấu * ô bắt buộc, giá mộc mua ngoài luôn hiện + VND / USD**; người dùng "ok" toàn bộ đề
  xuất 1a..11a): UC-15, UC-20, UC-21, UC-24, UC-27, UC-60, UC-66, BR-40, BR-120, AC-24, AC-26 sửa; UC-101,
  BR-169..BR-176, AC-201..AC-216, trường greige_buy_currency / greige_buy_input (4.11) mới; 4.28 thêm ngành Dệt HCM;
  Màn hình 1, 2, 10, 11 sửa. Kế hoạch: `docs/plans/woven_costing-extension-20261209-oc.md`.
  - Giả định: "bản in và file Excel" của câu 10 = file Excel danh sách costsheet (F-08); app không có bản in riêng cho
    1 costsheet (nhãn F-07 là thông số vải, không thêm giá).
  - Giả định: quy tắc 1 OC = 1 costsheet không áp cho dòng phiếu gia công nhuộm (mỗi dòng có OC riêng, BR-99).
  - Giả định: các costsheet đang trùng OC (ví dụ trong dữ liệu thử) không bị app tự sửa; Sales / SO lọc "OC trùng" để xử
    lý.
  - Giả định: Lưu nháp / Gửi duyệt phiếu Nháp có ô OC cũng kiểm BR-169 (cùng thông báo).
- Mở rộng 2026-12-09 (b) (**nút chọn Tiếng Việt / English**; người dùng chọn 1a, 2a, 3a, email 2 thứ tiếng 4b-a, 5a, 6b,
  7a, vòng 2: 1b, 2a, 3a): UC-102, BR-177..BR-182, 4.40 (bảng mới), AC-217..AC-226 mới; mục 5 thêm "Ngôn ngữ của file";
  Màn hình 1..17 và menu sửa. Kế hoạch: `docs/plans/woven_costing-extension-20261209-ngonngu.md`. Từ điển:
  `bao-cao/Từ điển Việt - Anh app Tính giá vải dệt.xlsx`.
  - Giả định: email báo giá TCDN (E-09, E-10) không tính là "email duyệt" của câu 4b-a (người dùng nêu costsheet và phiếu
    gia công), giữ tiếng Việt.
  - Giả định: thẻ ứng dụng ở Trang chủ ("Tính giá vải dệt") và tên app giữ tiếng Việt (phần chung của hệ thống).
  - Giả định: file đính kèm email tự động giữ tiếng Việt (không có "người bấm").
  - Giả định: lịch sử phiếu, lịch sử email hiện tên việc / trạng thái theo ngôn ngữ người xem; nội dung người dùng gõ giữ
    nguyên.
  - Giả định (triển khai 2026-12-10): ô sửa trực tiếp trong bảng (dạng Excel) giữ giá trị lưu như cũ (ví dụ lựa chọn trong
    ô sổ xuống vẫn là chữ tiếng Việt), chỉ tiêu đề cột đổi; bảng chỉ xem thì đổi cả giá trị danh sách.
  - Giả định (triển khai 2026-12-10): chữ ghép từ nhiều phần không có sẵn nguyên câu trong từ điển được dịch từng phần;
    phần nào từ điển không có thì giữ tiếng Việt (BR-182). Tên cột của file mẫu nhắc trong dòng hướng dẫn giữ tiếng Việt
    (đúng tên cột trong file).
  - Giả định (triển khai 2026-12-10): từ điển thêm 2 dòng không có trong bản nháp: "Trang chủ" -> "Home" (đầu trang) và
    tiêu đề email E-02 "Costsheet {label} {word}"; cả hai đã ghi vào file từ điển (ô nền xanh lá).
  - Người dùng nhắc (2026-12-10) theo trang hướng dẫn từ điển đã sửa: "Ngành" -> "factory" (Factory price review, menu
    nhóm "Factory", Dyeing HCM factory…), "Báo cáo doanh thu" -> "Factory Revenue report", "Trưởng đơn vị" / "Trưởng ngành
    TCDN" -> "HOD" / "TCDN HOD"; 131 dòng từ điển đổi theo (ô nền xanh lá).
  - Người dùng yêu cầu (2026-12-10): "Loại tiền" -> "Currency" và "Dệt" -> "Weaving" trên màn hình (từ điển trước ghi
    "Không dịch"); câu hướng dẫn tải file vẫn ghi đúng tên cột "Loại tiền" của file mẫu.
  - Giả định (triển khai 2026-12-10): tên mục menu tiếng Anh dùng số nhiều cho danh sách (Customers, Dyeing jobs, Quote
    requests); tiêu đề lớn đầu trang dùng cùng tên.

- Mở rộng 2026-12-10 (**tải nhiều file costsheet Excel một lần, tối đa 30 file**; người dùng chọn Cách 1, 30 file, vòng 1
  "làm theo bước 05" = toàn bộ đề xuất 2a..7a; câu 1 người dùng sửa: app tự nhận Loại giá từ ô F&I của file): UC-103, UC-104, BR-183..BR-187 mới, BR-127 sửa, F-21 mới, AC-227..AC-234;
  Màn hình 1 sửa. Kế hoạch: `docs/plans/woven_costing-extension-20261210-nhieufile.md`.
  - Giả định: "file đã tạo phiếu" so theo tên file (4.31 lưu tên file, không lưu nội dung file); file đổi tên coi là file
    mới.
  - Giả định: đợt tải không lưu thành bản ghi riêng; mỗi phiếu tạo ra có bản ghi 4.31 như tải 1 file, nên tra lại được
    phiếu nào tạo từ file nào.
  - Giả định: phiếu gia công nhuộm (F-20) vẫn tải từng file.
  - Giả định: ô F&I lớn hơn 0 thì nhận là CIF (loại có F&I phổ biến nhất); CIP / CPT Sales chọn lại ở dòng.
  - Giả định: chữ mới trên màn hình được thêm vào từ điển Việt – Anh (BR-182) cùng đợt này (39 dòng, ô nền xanh lá
    ở trang "01 Danh sách costsheet" của file từ điển).
  - Giả định (triển khai 2026-12-10): bảng sửa trong ô không khóa được ô tích theo từng dòng, nên dòng ⛔ hoặc ⚠️ chưa
    chọn vẫn tích được nhưng không được tạo (dòng nhắc ngay trên bảng; nút "Tạo các phiếu nháp" chỉ đếm dòng hợp lệ).
  - Giả định (triển khai 2026-12-10): xem chi tiết 1 file bằng ô chọn "Xem chi tiết file" ngay dưới bảng (bảng sửa trong
    ô không chọn dòng được); file nhiều trang tính giá chọn trang ở đó rồi bấm "Kiểm tra lại file này".
  - Giả định (triển khai 2026-12-10): đổi Loại giá ở một dòng không cần kiểm lại file (giá bán và GP % không đổi theo
    loại giá); phiếu tạo ra dùng loại giá đã đổi. Cột Khách hàng, Loại giá đứng ngay sau Trạng thái cho dễ sửa (khung
    hẹp); nút "Thêm khách hàng" dưới bảng; sau khi tạo, ô chọn file được làm trống, nút "Đóng kết quả" ẩn bảng kết quả.

- Mở rộng 2026-12-14 (**Team Dệt**; người dùng "làm theo bước 05", vòng 1: 1c, 2a, 3a, 4a + "kèm mail của member gửi duyệt",
  5a, 6a; vòng 2 "ok" = 1a, 2a, 3a; khi làm, bản sao cho người gửi duyệt đổi thành "Mỗi người tự bật" (người dùng
  chọn) để Sales FS1 / FS2 giữ như cũ): BR-188..BR-191 mới; BR-51, BR-52, BR-53, BR-121, BR-125, BR-148, BR-149 sửa; mục 2,
  4.10, 4.11, Màn hình 1, 2, 9 sửa; AC-235..AC-241. Kế hoạch: `docs/plans/woven_costing-extension-20261214-teamdet.md`.
  - Giả định: tên vai trò trên trang quản trị "Team Dệt", giá trị lưu "DET" (giống số yêu cầu `YC-DET-…`), màn hình hiện
    "Dệt"; Loại hàng trong báo cáo doanh thu ngành Nhuộm ghi "DET" / "DET-GC".
  - Giả định: khách hàng do người team Dệt thêm thuộc nhóm "Chung" (như người team SO).
  - Giả định: quản trị viên tự cấp quyền: chị Hải = Sales + Team Dệt (giữ Ngành Dệt HCM), chị Thơ = Trưởng team + Team Dệt;
    app không tự đổi quyền của ai.
- Mở rộng 2026-12-14 (b) (email phiếu gia công chờ duyệt): BR-192, BR-193 mới; BR-151 sửa; UC-92 thêm 2 quy tắc; AC-242..AC-245. Mẫu đã duyệt: file "Mẫu email phiếu gia công chờ duyệt - 14-12-2026.pdf". Kế hoạch: `docs/plans/woven_costing-extension-20261214-emailtable.md`.
  - Giả định: phần ký tên lấy người bấm gửi duyệt và email của họ đã lưu trong app; app không xem được hộp thư nào thực sự gửi đi (phần chung của hệ thống chọn), nên khi Sales gửi bằng hộp thư của chính họ thì hai tên trùng nhau.
  - Giả định: email "phiếu gia công đã duyệt / bị trả lại" (E-04) và các email khác giữ như cũ; không đổi dữ liệu đã lưu, không thêm màn hình.
- Mở rộng 2026-12-18 (giá sợi theo hình thức bán): BR-194 mới; BR-42, BR-129 sửa; UC-20, UC-69 thêm BR-194; AC-246..AC-251 (AC-251 thêm cùng ngày: Se / Hồ). Lý do: file Vải Nhuộm "EF32690124TLNRX400-BLUEJAY-8956.2.3.4" không tải được vì đòi giá sợi. Kế hoạch: `docs/plans/woven_costing-extension-20261218-yarnprice.md`.
  - Giả định: tải nhiều file một lần (UC-103) dùng cùng quy định như tải một file.
  - Giả định: không đổi màn hình (thẻ Sợi vẫn ẩn với Vải Nhuộm / Gia công nhuộm), không đổi dữ liệu đã lưu.
- Mở rộng 2026-12-21 (báo cáo doanh thu ngành – đợt 1: Nhuộm TCDN): 4.41, UC-105..UC-108, BR-195..BR-204, F-22 mới; 4.28,
  4.30, 4.30a, F-13, F-14, BR-120, BR-122, BR-123, UC-65, UC-66, UC-68, Màn hình 6, 11 sửa; AC-252..AC-264. Lý do thêm
  kế hoạch (người dùng): ngành có kế hoạch sản xuất trước, tải lên để gửi đồng loạt cho Sales các OC chưa có costsheet, và
  lưu các bản ở từng thời điểm để so số thực hiện với số dự kiến ban đầu. So với file mẫu
  `Format/BCDT NN TCDN - Tháng 10_2026.xlsx`. Kế hoạch: `docs/plans/woven_costing-extension-20261221-bcdt.md`.
  - Giả định: so sánh chỉ trong cùng ngành × tháng; không so giữa các tháng.
  - Giả định: phần chung của màn hình (nguồn đơn giá, hàng gia công, trạng thái + duyệt trên báo cáo, tổng doanh thu, tỷ giá
    năm, bố cục Excel) áp cho cả 3 ngành; phần riêng TCDN (so công đoạn, cột Nhuộm? / GC?) chỉ Nhuộm TCDN và HCM. Nhuộm HCM
    và Dệt HCM sẽ được so với file mẫu của ngành ở các đợt kế tiếp và có thể sửa thêm.
  - Giả định: file mẫu ghi GC? = "công đoạn" cho cả dòng chỉ có GC ngoài; app ghi "full" cho dòng này theo định nghĩa người
    dùng chọn (6a).
  - Giả định: các cột "Lock", "Vải / Khăn / NGC" và ô I8 ở sheet BCDT_SO của file mẫu là ghi chú tay, không đưa vào file app.
  - Lúc làm (2026-12-21): sheet BCDT_SO ghi số VND đã tính sẵn (không dùng công thức SUMIFS như BR-201 ghi) để số khớp
    đúng màn hình và các báo cáo đã lưu trước đó; sheet chi tiết vẫn có công thức =SUM và =Số met × đ/m như mẫu.
  - Lúc làm: gợi ý "Nhập OC cho phiếu" (BR-202) chỉ tìm costsheet chưa ghi OC; dòng phiếu gia công nhuộm chưa gợi ý ở lần này.
  - Lúc làm: "Tổng doanh thu" trên màn hình, Excel và bảng các tháng = DT hàng công ty + DT nhận gia công + Chênh lệch GC
    (BR-122 sửa); ô tỷ giá tháng cũ của báo cáo vẫn giữ, cột USD dùng tỷ giá báo cáo ngành của năm (BR-200).
  - Lúc làm: dòng có chỗ lệch được đánh dấu 🟠 ở cột Chỗ lệch (bảng trên màn hình không tô màu được từng dòng).
  - Lúc làm: kết quả kiểm của phiếu bị từ chối vẫn hiện "Từ chối" ở cột Ngành kiểm dù phiếu đã rời danh sách chờ kiểm.
- Mở rộng 2026-12-22 (email costsheet chờ duyệt theo mẫu): BR-205, BR-206 mới; BR-151, BR-193 sửa; UC-20 thêm 2 quy tắc;
  AC-265..AC-268. Mẫu đã duyệt: file "Mẫu email costsheet chờ duyệt - 14-12-2026.pdf" (người dùng chọn 1a, 2a, 3a, 4a).
  Kế hoạch: `docs/plans/woven_costing-extension-20261222-costsheetmail.md`.
  - Giả định: mẫu PDF không có phiếu Vải Nhuộm; với Vải Nhuộm bảng chi phí thêm dòng "Mộc mua" (giá mộc mua × số mét mộc)
    vì đây là một phần giá vốn.
  - Giả định: gửi theo từng ngành (người nhận chính + CC) chưa làm ở lần này; người nhận E-01 giữ như BR-148.
  - Lúc làm: **BR-206 (ký tên E-01) chưa làm** – điều kiện nghiệm thu cũ AC-244 (2026-12-14) đang yêu cầu email E-01 không
    ký tên và không được tự sửa; chờ người phụ trách khung sườn đồng ý bỏ phần đó của AC-244 thì mới làm AC-267.
  - Lúc làm: các bảng mới nằm sau bảng thông tin chính, mỗi bảng có tiêu đề riêng; đơn giá bán nhập USD hiện 2 số lẻ
    ("2,26 USD") ở E-01 (E-02 vẫn như cũ, làm tròn).
- Mở rộng 2026-12-22 (b) (email: tiếng Anh ghi USD, số canh phải): BR-207, BR-208 mới; BR-151, BR-205, UC-20 sửa;
  AC-269..AC-271. Người dùng chọn 1a, 2a, 3b, 4a. Kế hoạch: `docs/plans/woven_costing-extension-20261222-emailusd.md`.
  - Giả định: tỷ giá dùng đổi USD là tỷ giá đã lưu trong kết quả tính của phiếu (giống cột USD/m đã có).
  - Giả định: email cũ trong Lịch sử email khi "Gửi lại" vẫn giữ nội dung lần đầu (BR-157); chỉ cách canh số mới.
  - Lúc làm: **BR-208 (canh phải số trong bảng email) chưa làm** – cách vẽ bảng trong email thuộc phần khung sườn
    chung, app không tự đổi được; chờ người phụ trách khung sườn thêm cách canh cột thì mới làm AC-270.
- Mở rộng 2026-12-22 (c) (Team Gia công nhuộm): BR-209..BR-211 mới; BR-51, BR-52, BR-53, BR-190, 4.11 team, UC-40,
  UC-45, Màn hình 8 sửa; AC-272..AC-275. Người dùng "ok" theo đề xuất (1a, 2a, 3a, 4a, 5a, 6a). Kế hoạch:
  `docs/plans/woven_costing-extension-20261222-gcnteam.md`.
  - Giả định: 3a và 4a gộp lại – FS không lập phiếu gia công mới nhưng vẫn làm nốt phiếu cũ của mình đang Nháp / Bị
    trả lại / Chờ duyệt (người dùng chọn 4a cho phiếu cũ).
  - Giả định: FS chỉ bị chặn lập phiếu gia công mới khi đã có ít nhất 1 tài khoản được gán GCN (BR-210), để chuyển
    giao không bị gián đoạn.
  - Giả định: quản trị viên tự gán vai trò GCN cho người của nhóm và cấp quyền màn hình "Gia công nhuộm" như hiện nay.
- Mở rộng 2026-12-22 (d) (báo cáo doanh thu ngành – đợt 2: Dệt HCM): BR-212..BR-216 mới; 4.30a, F-13, F-14, UC-65, UC-66,
  UC-68, BR-121, BR-198, Màn hình 11 sửa; AC-276..AC-283. Người dùng "Theo đề xuất" cho 7 câu (1a, 2a, 3a, 4a, 5a, 6a,
  7a). Kế hoạch: `docs/plans/woven_costing-extension-20261222-bcdtdet.md`.
  - Giả định: dòng NGC se nhận cột giá nhận gia công tên "Giá nhận GC" hoặc "Giá vốn" (tên cột trong file mẫu Dệt).
  - Giả định: chỗ lệch báo cáo Dệt so cả thông số vải (BR-126 b) như màn hình Duyệt giá ngành Dệt.
  - Giả định: quy trình ngắn tự ghi khi file để trống theo kiểu trong file mẫu: có Hồ thì không ghi "Mắc".
  - Giả định: báo cáo Dệt đã chốt giữ nguyên chữ và số; báo cáo Nháp đổi khi "Tính lại báo cáo" (dòng NGC se chỉ có khi
    tải lại file).
- Mở rộng 2026-12-22 (e) (Trưởng team Gia công nhuộm duyệt mọi phiếu gia công): BR-217 mới, BR-53 sửa; AC-284.
  Người dùng báo màn "Việc chờ tôi" của trưởng team Gia công nhuộm trống vì phiếu chờ duyệt đều do Sales FS lập;
  người dùng "Đồng ý, sửa".
- Sửa lỗi 2026-12-23 (BR-86, sợi carbon trong bảng Dòng Se): người dùng "Đồng ý, sửa đi".
  - Giả định (triển khai): sợi của mã vải đã ghép sẵn carbon với sợi chính (tên có dấu "+", ví dụ
    "WHITE C 20D + DTY 75D/36F/1") là một dòng Se riêng "75D + CB", SL = tổng SL Se ước tính các phần của chính sợi đó;
    không gộp vào sợi 75D thường (EM04150201: "75D + CB" 8,91 kg và "75D" 969,85 kg, trước đây 1 dòng 978,76 kg).
  - Giả định (triển khai): sợi carbon là một sợi riêng của mã vải vẫn ghép với sợi chính khớp chiều dài nhất như trước,
    ưu tiên sợi chính chưa có carbon.

- Mở rộng 2026-12-24 (bảng chờ duyệt: bộ lọc, số trung bình của nhóm, xác nhận GP dưới ngưỡng): UC-109, UC-110,
  BR-218..BR-221, 4.19a mới; Màn hình 2, 3, 8, UC-47, UC-48 sửa; AC-285..AC-292. Người dùng chọn 1a, 2a, 3c, 4a, 5a, 6a.
  Kế hoạch: `docs/plans/woven_costing-extension-20261224-gpconfirm.md`.
  - Giả định: chỉ GP dưới ngưỡng mới bật cửa sổ cảnh báo; OP dưới ngưỡng vẫn nhắc như trước.
  - Giả định: phiếu gia công nhuộm xét %GP cả phiếu; dòng lẻ dưới ngưỡng vẫn chỉ nêu ở "Cần chú ý".
  - Giả định: phiếu gia công có Số OC ở từng dòng mã hàng nên lọc được theo Số OC.
- Mở rộng 2026-12-24 (b) (Kiêm gia công nhuộm: một tài khoản lập cả costsheet và phiếu gia công nhuộm): BR-222, BR-223
  mới; BR-51, BR-52, BR-210, Màn hình 8 sửa; AC-293..AC-297. Người dùng chọn 1a, 2a, 3a, 4a. Kế hoạch:
  `docs/plans/woven_costing-extension-20261224-kiemgcn.md`.
  - Giả định: quản trị viên tự tick "Kiêm gia công nhuộm" và cấp màn hình "Gia công nhuộm" cho người cần.
  - Giả định: người có SO và 1 team FS được tick ô kiêm thì phiếu gia công thuộc team GCN; chỉ có SO thì vẫn "SO".

- Sửa lỗi 2026-12-25 (giá hóa chất bằng 0): BR-25, BR-92, BR-166 sửa theo yêu cầu người dùng và cách tính của file NGC.
  - Giả định: Santa khô (không dùng hóa chất) cũng hiện cảnh báo thiếu giá, vì app không phân biệt được với quên nhập.
  - Giả định: phiếu đã tạo không tự đổi công đoạn; phiếu tải từ file trước đây có ô 0 thì Sales thêm lại công đoạn.

- Mở rộng 2026-12-25 (hệ số theo khách hàng, yêu cầu của Sales cho khách Caimei): 4.7a, UC-111, BR-224, BR-225 mới; BR-24,
  Màn hình 2, 5 sửa; AC-298..AC-304. Kế hoạch: `docs/plans/woven_costing-extension-20261225-hesokhach.md`.
  - Giả định: "Mắc" trong bảng của Sales là Mắc phân băng, "Mắc -Hồ" là Mắc Hồ, "Lương" là khoản mục Nhân công.
  - Giả định: hóa chất hồ của Caimei nhân 1,5 rồi mới nhân hệ số hóa chất hồ chung (1,11) như cách tính hệ số mã hàng.
  - Giả định: costsheet tải từ file Excel cũng được áp dụng; file không có hệ số này nên phần so sánh với file sẽ báo chênh lệch.

- Mở rộng 2026-12-28 (người nhận báo cáo doanh thu theo ngành, kiểm tra trước khi gửi): 4.42, UC-112, UC-113, BR-226..BR-229
  mới; BR-149, BR-155, BR-157, UC-65, UC-67, UC-92, UC-101, Màn hình 11, 16 sửa; AC-305..AC-313. Người dùng chọn 1a (chốt
  tháng gửi bản chính thức), 2a (tick sẵn cả danh sách), 3a (chỉ bớt, không thêm). Kế hoạch:
  `docs/plans/woven_costing-extension-20261228-nguoinhan.md`.
  - Giả định: "Chỉ gửi cho tôi" gửi được cho cả người bấm không có tên trong danh sách mặc định.
  - Giả định: chỉ email báo cáo doanh thu đổi; các nhóm email khác giữ người nhận theo vai trò.
  - Giả định: người đã tự tắt loại email này vẫn không nhận, dù SO đưa vào danh sách.

- Mở rộng 2026-12-30 (chọn nguồn mã vải WFX / Peace): 4.1a, UC-114, BR-230..BR-234 mới; 4.11, BR-01, BR-126, BR-129, UC-01,
  UC-03, UC-04, UC-15, UC-16, Màn hình 2, 4 sửa; AC-314..AC-324. Người dùng chọn 1a, 2a, 3a, 4a, 5a. Kế hoạch:
  `docs/plans/woven_costing-extension-20261230-nguonvai.md`.
  - Giả định: số bằng 1 ở khổ, mật độ, g/m là số ghi tạm nên coi như thiếu (mã SQ00080024 trên WFX).
  - Giả định: file Excel có sợi chỉ khớp Peace thì dùng Peace thay vì từ chối file.
  - Giả định: phiếu gia công nhuộm không đổi, vì Sales tự gõ thông số vải.
  - Giả định: Sales tự chọn Peace thì dải vàng ghi "Sales chọn dùng Peace.".
  - Giả định: file Excel đang để sẵn Peace (vì WFX thiếu số) mà sợi chỉ khớp WFX thì vẫn báo lỗi sợi, không quay về bộ WFX thiếu số.
  - Giả định: chỉ tải file Weaving control của một nguồn thì dòng sợi đã lưu của nguồn đó giữ nguyên.
  - Giả định: nhãn vải in như trước (ưu tiên Peace).

- Mở rộng 2026-12-30 (b) (tên sợi tương đương): 4.43, UC-115..UC-117, BR-235..BR-238 mới; BR-129, BR-232, BR-234, UC-30, UC-69, UC-70,
  UC-103, UC-104, Màn hình 1, 3, 4 sửa; AC-325..AC-335. Người dùng chọn 1a (chỉ SO ghép), 2a (áp dụng mọi mã vải). Kế hoạch:
  `docs/plans/woven_costing-extension-20261230-tensoi.md`.
  - Giả định: SO nhận việc ở Việc chờ tôi, không thêm loại email mới.
  - Giả định: Sales chỉ gửi được cặp app gợi ý; cặp khác chi số do SO tự thêm.
  - Giả định: tên sợi ở phiếu gia công nhuộm không liên quan (phiếu này không có bảng sợi).

- Mở rộng 2026-12-30 (c) (nguồn chuẩn, phiếu nháp cần điều chỉnh, trạng thái tải nhiều file; làm chung với (b)): 4.44, 4.45, UC-118, UC-119,
  BR-239..BR-245, AC-336..AC-348 mới; BR-42, BR-129, BR-184, BR-187, BR-231, BR-232, BR-234, BR-238, UC-69, UC-70, UC-115, Màn hình 1, 2, 4 sửa.
  Người dùng "đồng ý": SO / PD chốt ở màn hình mã vải, giống nhau thì tự điền WFX, mã chưa chốt vẫn gửi duyệt được, mã đã chốt chỉ SO / PD đổi, file sai
  vẫn tạo nháp. Kế hoạch: `docs/plans/woven_costing-extension-20261230-tensoi.md`.
  - Giả định: "giống nhau" = cùng sợi và định mức sợi lệch dưới 1%.
  - Giả định: phiếu nháp dùng khác nguồn chuẩn chỉ được nhắc, không bị chặn gửi duyệt.
  - Giả định: phiếu sau khi tải vẫn là "Nháp", số mục cần điều chỉnh hiện ở cột riêng.
  - Giả định: mã app tự điền nguồn thì màn hình không có nút đổi nguồn; chỉ mã SO / PD đã chốt mới bị từ chối hẳn khi đổi.
  - Giả định: "lệch định mức" tính cả khi tổng bằng nhau nhưng tỷ lệ giữa các sợi lệch (ví dụ TL18780414: tổng bằng nhau, tỷ lệ sợi lệch 5,53%).
  - Quy tắc cũ "có lỗi thì không tạo phiếu" vẫn có trong app cho lần gọi không xin tạo nháp; màn hình luôn xin tạo nháp.

## 11. Implementation map (filled by the AI)
| Spec item | Code |
|---|---|
| Section 4 | `backend/features/woven_costing/models/` (fabric, master, norm_set, seed_norms, parameter_set, costsheet, costsheet_input, costsheet_result, enums, access) |
| Mở rộng 2026-12-02 (tải costsheet từ Excel): 4.31, F-15, UC-69..UC-71, BR-127..BR-131, Screen 1 / 2; AC-134..AC-140 | `models/costsheet_import.py`, migration `migrations/0005_costsheet_import_table_tai_tu_excel.py`, `builders/costsheet_excel_reader.py` (đọc sheet CostSheet), `business/costsheet_import_business.py` (BR-127..BR-131), `repositories/costsheet_import_repository.py`, `builders/costsheet_import_builders.py`, `dto/costsheet_import_dto.py`, services `preview_costsheet_import`, `create_costsheet_from_excel`, `get_costsheet_import`, `models/access.py` (UC-69, UC-70); `frontend/.../pages/costsheet_list_page.py` (khung Tải costsheet từ Excel), `pages/costsheet_page.py` (So sánh với file Excel), `components/excel_import.py`; test `tests/test_costsheet_import_20261202.py` |
| Mở rộng 2026-12-08 (thanh lý B/C mới + thuế (%) từng dòng sợi): BR-27, BR-19, BR-128 b sửa; BR-160 mới; 4.12, 4.20, UC-16, UC-19, UC-69, Screen 2 (thẻ Sợi, Chuỗi nhu cầu); AC-181..AC-188 | `models/costsheet_input.py` (YarnLine.tax_rate), `models/costsheet_result.py` (tax_amount, yarn_tax_total, bc_meters), `business/yarn_cost_business.py` (thuế, YarnTaxRule BR-160), `business/pricing_business.py` (bc_meters, bc_liquidation), `business/costing_business.py`, `business/costsheet_business.py` (check_yarn_tax), `business/costsheet_import_business.py` + `models/costsheet_import.py` (cột N), `business/hint_business.py`, `builders/costsheet_input_builder.py`, `builders/costsheet_response_builder.py`, `builders/demand_chain_builder.py`, `builders/costsheet_import_builders.py`, `dto/costsheet_dto.py`, `dto/costsheet_import_dto.py`, `services/calculate_costsheet_service.py`; `frontend/.../components/costsheet_tabs.py` (cột Thuế (%), Tiền thuế (đ)), `pages/costsheet_list_page.py` (xem trước khi tải file); không đổi bảng dữ liệu (trường mới có mặc định); test `tests/test_bc_tax_20261208.py`, `tests/test_ac09_real_costsheets.py` (số mới theo Excel 2026 12 08 + số cũ khi đặt lại công thức cũ), `tests/test_singeing_20261130.py` |
| Mở rộng 2026-12-08 (b) (việc 4–7): BR-129 sửa, BR-161..BR-168, 4.39, F-20, UC-97..UC-100, UC-43 (BR-164), Screen 1 / 2 / 8 / 9; AC-189..AC-200 | Việc 4: `business/costsheet_import_business.py` (customer_problem, customer_missing, khách Sales chọn), `models/costsheet_import.py`, `dto/costsheet_import_dto.py` (customer_name, customer_missing, file_customer), `builders/costsheet_import_builders.py`, services `preview_costsheet_import`, `create_costsheet_from_excel`; `frontend/.../pages/costsheet_list_page.py` (ô Khách hàng). Việc 5: `repositories/department_data.py` (load_doc_review_sources), `services/get_doc_pending_reviews_service.py`, `dto/department_dto.py` (DocPendingReviewResponse), controller `get_doc_pending_reviews`; `frontend/.../components/department_box.py`, `pages/department_review_page.py` (cột Mở), `pages/costsheet_page.py`, `pages/dyeing_job_page.py`. Việc 6: `frontend/.../pages/dyeing_job_page.py` (nút Không duyệt, khung Hủy phiếu). Việc 7: `models/dyeing_job_import.py`, migration `migrations/0008_dyeing_job_import_table_tai_phieu_gia_cong.py`, `repositories/dyeing_job_import_repository.py`, `builders/dyeing_job_excel_reader.py` (sheet Input / Output), `business/dyeing_job_import_business.py` (BR-165..BR-168), `builders/dyeing_job_import_builders.py`, `dto/dyeing_job_import_dto.py`, services `preview_dyeing_job_import`, `create_dyeing_job_from_excel`, `get_dyeing_job_import`, `models/access.py` (UC-97, UC-98); `frontend/.../components/job_import.py`, `pages/dyeing_job_page.py`; test `tests/test_viec4_7_20261208.py`, đổi theo BR-161 `tests/test_costsheet_import_20261202.py` (AC-135), `tests/test_costsheet_import_20261203.py` (AC-142) |
| Mở rộng 2026-12-09 (OC, báo cáo doanh thu, ô bắt buộc, giá mộc VND / USD): BR-169..BR-176, UC-101, UC-15 / 20 / 21 / 24 / 27 / 60 / 65 / 66 sửa, AC-24 / AC-26 sửa, AC-201..AC-216 | `business/workflow_business.py` (OcOneCostsheetRule, oc_holder, ensure_oc_one_costsheet, closed_elsewhere, closes_on_approval), `business/approval_business.py` (close_on_approval, approved_message), `business/costsheet_business.py` (bỏ nút Chốt đơn, greige_price_vnd), `business/list_business.py` (duplicate_oc_keys, lọc OC trùng), `business/revenue_report_business.py` (BR-171 _best_sheet, shared_note, rows_of, newly_priced, missing_help), `services/save_oc_service.py`, `save_draft_service.py`, `create_costsheet_service.py`, `submit_costsheet_service.py`, `approve_costsheet(s)_service.py`, `calculate_costsheet_service.py` (giữ OC Nháp), `list_costsheets_service.py`, `create_sales_requests_service.py` (from_report), `get_revenue_report_service.py`, `preview_revenue_report_service.py`, `recalculate_revenue_report_service.py` (UC-101), `models/costsheet.py` (greige_buy_currency, greige_buy_input), `repositories/costing_data.py` (oc_closed_on), `builders/costsheet_input_builder.py`, `costsheet_response_builder.py` (oc_notice), `revenue_builders.py`, `dto_builders.py`, `document_builders.py` (F-08 cột giá mộc), controller `recalculate_revenue_report`; `frontend/features/woven_costing/components/labels.py` (req, required_note, mark_missing, reset_missing, missing_hint, missing_banner), `components/costsheet_order.py` (greige_box, order_missing), `components/costsheet_toolbar.py`, `components/costsheet_price.py`, `components/costsheet_tabs.py`, `pages/costsheet_page.py`, `pages/costsheet_list_page.py`, `pages/revenue_report_page.py`, `pages/dyeing_job_page.py`, `pages/sales_request_page.py`, `pages/quote_request_page.py`, `pages/chemical_quote_page.py`; không cần migration (phiếu lưu dạng một tài liệu); test `tests/test_oc_20261209.py`, sửa theo tài liệu `tests/test_costsheet_flow.py` (AC-26), `tests/test_department_review_20261202.py` (BR-170 b) |
| Mở rộng 2026-12-03 (tải từ Excel vòng 4): BR-86, BR-127, BR-129 sửa; AC-141..AC-145; AC-57, AC-62, AC-137 sửa | `business/hint_business.py` (twist_count, carbon_partners, suggest_twist_lines), `builders/costsheet_excel_reader.py` (tìm trang theo tiêu đề, sheet_name), `models/costsheet_import.py` (ExcelGrid.sheet_name / sheet_options / titles), `business/costsheet_import_business.py` (template, sheet_choice, customer), `builders/costsheet_import_builders.py` (SheetChoiceResponseBuilder), `dto/costsheet_import_dto.py` (sheet_name, sheet_options), services `preview_costsheet_import`, `create_costsheet_from_excel`; `frontend/.../pages/costsheet_list_page.py` (ô Trang tính giá); test `test_costsheet_import_20261203.py`, đổi theo quy tắc mới `test_extension_20261123.py` (AC-57), `test_fix5_20261123.py` (AC-62), `test_costsheet_import_20261202.py` (AC-137) |
| Mở rộng 2026-12-02 (duyệt giá ngành Dệt): BR-125, BR-126, AC-131..AC-133 | `models/enums.py` (Department.WEAVING_HCM), `models/access.py` (REVIEWERS), `business/access_business.py`, `business/department_review_business.py` (_weaving_item, weaving_steps, _weaving_gaps), `repositories/department_data.py`, `models/department_review.py`, `dto/department_dto.py`, `builders/department_builders.py`, `services/get_doc_review_service.py`; `pages/department_review_page.py`, `pages/revenue_report_page.py`; test `tests/test_weaving_review_20261202.py` |
| Mở rộng 2026-12-02 (báo cáo doanh thu ngành): 4.30, F-13, F-14, UC-65..UC-68, BR-119..BR-124, Screen 11; AC-124..AC-130 | `models/revenue_report.py`, `models/enums.py` (ReportDepartment, ReportStatus, NGANH_DET_HCM), `models/access.py`, migration `migrations/0004_revenue_report_table_bao_cao_doanh_thu.py`, `business/revenue_report_business.py`, `repositories/revenue_report_repository.py`, `builders/file_readers.py` (VolumeFileReaderBuilder), `builders/revenue_builders.py`, `dto/revenue_dto.py`, services `get_revenue_report`, `preview_revenue_report`, `save_revenue_report`, `lock_revenue_report`, `export_revenue_report`, `download_volume_template`; `frontend/.../pages/revenue_report_page.py`, `manifest.py`; test `tests/test_revenue_report_20261202.py` |
| Mở rộng 2026-12-02 (duyệt giá ngành): 4.27..4.29, F-11, F-12, UC-56..UC-64, BR-110..BR-118, Screen 9, Screen 10, Screen 2 / 3 / 5 / 8; AC-116..AC-123 | `models/department_review.py`, `models/enums.py` (Department, ReviewStatus…, vai trò NGANH_NHUOM_HCM / NGANH_NHUOM_TCDN), `models/access.py`, migration `migrations/0003_department_review_tables_duyet_gia_nganh.py`, `business/department_review_business.py`, `business/access_business.py` (ngành xem phiếu của nhà máy mình), `repositories/department_repository.py`, `repositories/department_data.py`, `builders/department_builders.py`, `builders/file_readers.py` (OcFileReaderBuilder), `dto/department_dto.py`, services `list_department_reviews`, `review_document`, `search_oc`, `create_sales_requests`, `list_sales_requests`, `close_sales_request`, `preview_oc_file`, `save_oc_file`, `list_oc_uploads`, `get_oc_upload`, `bulk_review_oc_file`, `get_doc_review`, `export_department`, `list_my_tasks` (nhóm Ngành yêu cầu), `get_process_ref` / `suggest_process_stages` (BR-107 + file OC); `frontend/.../pages/department_review_page.py`, `pages/sales_request_page.py`, `pages/my_tasks_page.py`, `pages/costsheet_page.py`, `pages/dyeing_job_page.py`, `pages/norm_parameter_page.py`, `components/navigation.py`, `manifest.py`; test `tests/test_department_review_20261202.py` |
| Mở rộng 2026-12-03 (đợt 2 – báo giá ngành Nhuộm TCDN): 4.5.14, 4.32..4.35, F-05 sheet mới, F-16..F-19, UC-72..UC-89, BR-132..BR-147, Screen 12..15, Screen 2 / 3 / 5 / 8; AC-146..AC-161 | `models/seed_quotes.py`, `models/norm_set.py` (TcdnMinuteRate), `models/chemical_price.py`, `models/chemical_quote.py`, `models/item_quote.py`, `models/quote_request.py`, `models/costsheet_input.py` (QuotePick), `models/dyeing_job.py`, `models/enums.py`, `models/access.py`, migration `migrations/0006_quote_tables_bao_gia_nganh_tcdn.py`, `business/chemical_price_business.py` (BR-132), `business/chemical_quote_business.py` (BR-133..BR-139, BR-146, BR-147), `business/item_quote_business.py` (BR-140, BR-141), `business/quote_pick_business.py` (BR-142, BR-143), `business/quote_request_business.py` (BR-144, BR-145), `business/dyeing_tcdn_business.py` (dòng "Sửa giá hóa chất"), `business/access_business.py`, `repositories/quote_repository.py`, `repositories/quote_data.py`, `builders/quote_builders.py`, `builders/quote_file_builders.py` (F-16..F-19), `builders/norm_file_builders.py`, `builders/costsheet_input_builder.py`, `builders/dyeing_job_builders.py`, `dto/quote_dto.py`, `dto/costsheet_dto.py`, `dto/dyeing_job_dto.py`, `dto/list_dto.py`, `dto/master_dto.py`, 27 services `*_chemical_*`, `*_quote*`, `*_item_quote*`, `submit_costsheet_service.py` / `submit_dyeing_job_service.py` (BR-142..BR-144), `list_my_tasks_service.py`, `preview_norm_set_service.py`, `view_norm_set_service.py`, `save_norm_set_service.py`; `frontend/.../pages/chemical_price_page.py`, `pages/chemical_quote_page.py`, `pages/item_quote_page.py`, `pages/quote_request_page.py`, `components/quote_picker.py`, `components/costsheet_dyeing.py`, `pages/costsheet_page.py`, `pages/dyeing_job_page.py`, `pages/my_tasks_page.py`, `pages/norm_parameter_page.py`, `manifest.py`; test `tests/test_quotes_20261203.py` |
| Mở rộng 2026-12-03 (email): 4.36..4.38, UC-90..UC-96, BR-148..BR-158, BR-115 sửa, Screen 16, 17, Screen 3 / 8 / 13; AC-162..AC-173 | `models/email.py` (RecipientEmail, EmailPreference, EmailLog, SWITCHABLE_TYPES, to_users), migration `migrations/0007_*` (3 bảng), `business/email_business.py` (BR-148..BR-158, người nhận E-01..E-14, nội dung email), `repositories/email_data.py` (deliver, notify, outcome_texts), `dto/email_dto.py`, `email_note` / `email_warning` trong `dto/common_dto.py`, `costsheet_dto.py`, `dyeing_job_dto.py`, `list_dto.py`, `department_dto.py`, `quote_dto.py`, `revenue_dto.py`; services mới `list_recipient_emails`, `save_recipient_email`, `delete_recipient_email`, `get_my_email_settings`, `save_my_email_settings`, `list_email_recipient_options`, `send_manual_email`, `list_email_log`, `resend_email`, `send_morning_tasks` (lịch 07:30 thứ Hai..thứ Sáu); gửi email trong `submit_costsheet`, `approve_costsheet(s)`, `return_costsheet`, `submit_dyeing_job`, `approve_dyeing_job(s)`, `return_dyeing_job`, `review_document`, `bulk_review_items`, `bulk_review_oc_file`, `create_sales_requests`, `create_quote_request`, `update_quote_request`, `submit_quotes`, `reprice_quotes`, `review_quotes`, `save_chemical_prices`, `save_revenue_report`; `models/access.py` (UC-90..UC-96); `frontend/.../pages/recipient_email_page.py`, `pages/email_log_page.py`, `components/email_dialog.py`, `components/email_settings.py`, `components/flash.py` (with_mail), `pages/my_tasks_page.py`, `pages/dyeing_job_page.py`, `pages/chemical_quote_page.py`, `pages/costsheet_page.py` (mở phiếu từ đường dẫn email), `manifest.py`; test `tests/test_email_20261203.py` |
| Mở rộng 2026-12-04 (sợi ngang se chung): BR-159, BR-86 / BR-100 b sửa, Screen 2 thẻ Ngành Dệt (dòng nhắc); AC-174..AC-180, AC-85 sửa | `models/costsheet_input.py` (YarnLine.raw_rate, trống với dòng lưu trước), `business/hint_business.py` (ticked_lines, weft_ply_groups, ply_warnings, suggest_twist_lines "<chi số>/n"; build_yarn_lines ghi raw_rate), `business/weaving_business.py` (cảnh báo BR-159), `builders/demand_chain_builder.py` (BR-159 -> thẻ Ngành Dệt); cone theo BR-100 không đổi mã (dòng Se "75D/2" là 1 sợi chính); test `tests/test_weft_ply_20261204.py` |
| Section 5 (F-01..F-04, F-06) | `builders/file_readers.py` |
| Section 5 (F-05) | `builders/norm_file_builders.py` |
| Section 5 (F-07, F-08) | `builders/document_builders.py` |
| UC-01..UC-39 | `WovenCostingController.<method>()` (names in `docs/plans/woven_costing-implementation-plan.md` §4) -> `services/<method>_service.py` |
| BR-01, BR-71 | `business/fabric_import_business.py` |
| BR-02..BR-04, BR-47, BR-72 | `business/fabric_business.py` |
| BR-05..BR-09 | `business/hint_business.py` |
| BR-10..BR-19, BR-21, BR-80 | `business/costing_business.py`, `quantity_business.py`, `yarn_cost_business.py` |
| BR-20 | `business/twist_business.py` |
| BR-22..BR-24 | `business/weaving_business.py`, `norm_lookup_business.py` |
| BR-25 | `business/dyeing_tcdn_business.py` |
| BR-26 | `business/dyeing_hcm_business.py` |
| BR-27..BR-29 | `business/pricing_business.py` |
| BR-30..BR-41 | `business/workflow_business.py`, `costsheet_business.py` |
| BR-42..BR-44 | `business/submission_business.py` |
| BR-45, BR-46 | `business/costsheet_business.py` |
| BR-50 | `business/customer_business.py` |
| BR-51..BR-53 | `business/access_business.py` |
| BR-60..BR-65, BR-70 | `business/master_business.py`, `norm_business.py` |
| BR-75 | `business/label_business.py` |
| BR-81..BR-84, BR-86 (mở rộng 2026-11-23) | `business/count_business.py`, `twist_business.py`, `hint_business.py`, `norm_lookup_business.py` |
| BR-85, BR-31 / BR-51..BR-53 sửa (mở rộng 2026-11-23) | `business/access_business.py`, `costsheet_business.py` |
| 4.5.13 Spandex, F-05 sheet 13 (mở rộng 2026-11-23) | `models/norm_set.py`, `builders/norm_file_builders.py`, `business/norm_business.py` |
| AC-44..AC-57 | `backend/features/woven_costing/tests/test_extension_20261123.py` |
| Đổi giao diện Màn hình 2 (2026-11-23): Chuỗi nhu cầu, cảnh báo theo thẻ | `builders/demand_chain_builder.py`, `frontend/features/woven_costing/components/costsheet_chain.py`, `pages/costsheet_page.py`; test `tests/test_ui_20261123.py` |
| Sửa 5 điểm (2026-11-23): BR-86 sửa, BR-87, UC-16 tự tính, danh sách công đoạn TCDN, bảng định mức chia thẻ; AC-58..AC-62 | `business/hint_business.py`, `weaving_business.py`, `costsheet_business.py`, `services/get_costsheet_options_service.py`, `builders/dto_builders.py`; `pages/costsheet_page.py`, `pages/norm_parameter_page.py`, `components/costsheet_weaving.py`, `costsheet_toolbar.py`, `working.py`; test `tests/test_fix5_20261123.py` |
| Mở rộng 2026-11-25: 4.6.1, 4.6.2, BR-16/23/25/26/46 sửa, BR-88; AC-63..AC-69 | `models/parameter_tables.py`, `business/discount_business.py`, `builders/parameter_builders.py`, `repositories/norm_repository.py`, `frontend/features/woven_costing/components/parameter_editor.py`, `components/costsheet_tabs.py`; test `tests/test_param_tables_20261125.py` |
| Mở rộng 2026-11-25 (gia công): 4.11 sale_form +2, 4.6.2 +2 dòng, BR-89..BR-91, BR sửa 13/14/16/17/18/19/22/23/25/26/27/42/88; AC-70..AC-75 | `models/enums.py` (NO_DYEING_FORMS, NO_WEAVING_FORMS, JOB_FORMS, BC_FALLBACK), `models/parameter_tables.py` (complete_bc_rows), `business/quantity_business.py`, `costing_business.py`, `weaving_business.py`, `dyeing_hcm_business.py`, `dyeing_tcdn_business.py`, `discount_business.py`, `submission_business.py`, `costsheet_business.py`, `builders/demand_chain_builder.py`, `costsheet_response_builder.py`, `parameter_builders.py`; `frontend/features/woven_costing/components/costsheet_order.py` (BR-91), `costsheet_price.py`, `pages/costsheet_page.py`; test `tests/test_gia_cong_20261125.py` |
| Mở rộng 2026-11-25 (phiếu gia công nhuộm): 4.21..4.24, UC-40..UC-46, BR-92..BR-99, BR-02 sửa, F-09, Screen 8; AC-76..AC-83 | `models/dyeing_job.py`, `models/parameter_tables.py` (OpRateRow), `business/dyeing_job_business.py` (DyeingJobTcdnBusiness, DyeingJobBusiness), `business/dyeing_tcdn_business.py` (stage_cost / standard_chemical), `business/fabric_business.py`, `builders/dyeing_job_builders.py`, `dto/dyeing_job_dto.py`, `repositories/dyeing_job_repository.py`, `services/*_dyeing_job*_service.py`, `services/list_my_tasks_service.py`, `migrations/0001_dyeing_job_order_table_phieu_gia_cong_.py`; `frontend/features/woven_costing/pages/dyeing_job_page.py`, `components/costsheet_dyeing.py` (job_line_dyeing), `components/parameter_editor.py`, `pages/my_tasks_page.py`; test `tests/test_dyeing_job_20261125.py` |
| Mở rộng 2026-11-26 (bảng cone): 4.14a, BR-100 (thay BR-87), BR-22 sửa phần Cone, UC-16, Screen 2 thẻ Ngành Dệt; AC-84..AC-88 (AC-60 thay thế) | `models/costsheet_input.py` (ConeLine, WeavingInput.cone_lines…), `models/costsheet.py` (Costsheet.cone_rows / cone_live: chuyển ô cone 1 / cone 2 cũ khi đọc), `business/cone_business.py` (ConeBusiness: suggest_lines, merge_lines, suggest_cone, check_warnings), `business/costsheet_business.py` (suggested_inputs), `business/weaving_business.py` (Cone 1..n), `dto/costsheet_dto.py` (ConeLineDTO), `builders/costsheet_response_builder.py`; `frontend/features/woven_costing/components/costsheet_weaving.py` (_cone_lines); test `tests/test_cone_split_20261125.py`, `tests/test_fix5_20261123.py` (AC-60 theo BR-100) |
| Đổi giao diện Màn hình 2 (2026-11-27): Thông tin đơn ô chính + "Thông tin thêm", thẻ Chuỗi nhu cầu, ✏️, dải "Nhập liệu" / "Chỉ xem", dòng hướng dẫn, bảng nhập liền + "Áp dụng & tính" (UC-16 sửa); AC-89..AC-94 | `frontend/features/woven_costing/components/marks.py` (heading, tab_label, guide, apply_table), `components/costsheet_order.py`, `components/costsheet_chain.py` (demand_chain_tab), `pages/costsheet_page.py`, `components/costsheet_price.py`, `costsheet_tabs.py`, `costsheet_weaving.py`, `costsheet_dyeing.py`; chỉ đổi màn hình nên kiểm bằng trình duyệt; hồi quy: toàn bộ test cũ (506) |
| Mở rộng 2026-11-27 (duyệt hàng loạt): UC-47, UC-48, UC-30 sửa, BR-101..BR-103, Screen 3; AC-95..AC-100 | `business/approval_business.py` (ApprovalBusiness: attention, job_attention, previous_approved, approved_sheet / approved_job, approve_history; UC-21 / UC-43 dùng chung), `builders/task_row_builder.py` (TaskRowBuilder, JobTaskRowBuilder), `dto/list_dto.py` (TaskRowDTO thêm cột, BulkApproveRequest / Response), `services/approve_costsheets_service.py`, `services/approve_dyeing_jobs_service.py`, `services/list_my_tasks_service.py`, `services/approve_costsheet_service.py`, `services/approve_dyeing_job_service.py`, controller `approve_costsheets` / `approve_dyeing_jobs`; `frontend/features/woven_costing/pages/my_tasks_page.py`; test `tests/test_bulk_approve_20261127.py` |
| Mở rộng 2026-11-30 (bấm đốt): BR-20 sửa câu chữ (không chia hiệu suất; tốc độ, số cọc từ bộ định mức); AC-101, AC-102 | `business/twist_business.py::TwistBusiness.singeing` (không đổi), `business/costsheet_business.py::norm_set_on` (không đổi); test `tests/test_singeing_20261130.py` |
| Mở rộng 2026-11-30 (rút lại): UC-49, UC-50, BR-104, BR-30 / BR-99 sửa, 4.19 "Rút lại", Screen 2, Screen 8; AC-103..AC-106 | `models/enums.py` (HistoryAction.RECALL, CostsheetAction.RECALL), `models/access.py` (UC-49, UC-50), `business/workflow_business.py` (TRANSITIONS Chờ duyệt -> Nháp, RecallStatusRule, RecallOwnerRule, ensure_recall, recall_reason), `business/costsheet_business.py` / `business/dyeing_job_business.py` (allowed_actions RECALL), `services/recall_costsheet_service.py`, `services/recall_dyeing_job_service.py`, controller `recall_costsheet` / `recall_dyeing_job`; `frontend/features/woven_costing/components/costsheet_toolbar.py`, `frontend/features/woven_costing/pages/dyeing_job_page.py`; test `tests/test_recall_20261130.py` |
| Mở rộng 2026-11-30 (quy trình chuẩn): UC-51, BR-105, 4.16, Screen 2, Screen 8; AC-107..AC-109 | `constants.py` (TCDN_YARN_DYED, YARN_DYED_STANDARD_PROCESS), `business/norm_lookup_business.py` (tcdn_standard_processes), `dto/list_dto.py` (StandardProcessRequest / Response), `services/get_standard_processes_service.py`, controller `get_standard_processes` (@cached_query); `frontend/features/woven_costing/components/costsheet_dyeing.py` (standard_process_line), `frontend/features/woven_costing/pages/costsheet_page.py`, `frontend/features/woven_costing/pages/dyeing_job_page.py`; test `tests/test_standard_process_20261130.py` |
| Mở rộng 2026-11-30 (Process reference): 4.25, 4.26, F-10, UC-52..UC-55, BR-106..BR-109, Screen 5, Screen 2, Screen 8; AC-110..AC-115 | `models/process_reference.py`, `constants.py` (COL_PR_*, PROCESS_STAGE_NAMES…), `builders/file_readers.py` (ProcessRefFileReaderBuilder), `builders/process_ref_builders.py`, `business/process_ref_business.py`, `repositories/process_ref_repository.py`, migration `migrations/0002_process_reference_tables_quy_trinh_nganh.py`, `dto/process_ref_dto.py`, services `preview_process_ref_service.py`, `save_process_ref_service.py`, `list_process_ref_uploads_service.py`, `get_process_ref_service.py`, `suggest_process_stages_service.py`, controller `preview_process_ref` / `save_process_ref` / `list_process_ref_uploads` / `get_process_reference` / `suggest_process_stages`, `models/access.py` (UC-52, UC-53, UC-55); `frontend/features/woven_costing/components/process_reference.py`, `components/costsheet_dyeing.py`, `pages/costsheet_page.py`, `pages/dyeing_job_page.py`, `pages/norm_parameter_page.py` (thẻ Quy trình ngành); test `tests/test_process_ref_20261130.py` |
| Mở rộng 2026-12-09 (b) (Tiếng Việt / English): UC-102, 4.40, BR-177..BR-182, Screen 1..17, menu; AC-217..AC-226 | 4.40: `models/user_language.py`, `repositories/user_language_repository.py`, migration `migrations/0009_user_language_table_ngon_ngu.py`; UC-102: `dto/language_dto.py`, services `get_my_language`, `set_my_language`, `get_translations`, controller cùng tên; BR-182: `business/translation_texts.py` (sinh từ file từ điển); BR-177 / BR-178: `business/translation_business.py`; BR-179: `builders/localize_builders.py` + 7 service xuất Excel (`export_costsheets`, `export_dyeing_job`, `export_revenue_report`, `export_department`, `export_chemical_quotes`, `export_sales_quote`, `export_item_quote`); BR-180: `business/email_business.py` (`bilingual`, E-01..E-05), `models/email.py` (MailNotice.english, words, SEPARATOR), `repositories/email_data.py` (lời chào tiếng Anh); màn hình: `frontend/.../components/i18n.py` (st, bảng, ô, số theo ngôn ngữ), `components/i18n_text.py`, `components/woven_page.py` (đầu trang, nút Tiếng Việt / English, câu báo lỗi), mọi trang kế thừa `WovenPage`; BR-181: `title` / `menu_group` ghi "<Việt> · <English>" trong `pages/*.py`, `woven_page.py` (_NamesInMyLanguage) trả phần theo ngôn ngữ người xem cho menu, nút chọn ở thanh bên trái; test `test_language_20261209.py`, đổi theo BR-180 `test_email_20261203.py` (AC-162 tiêu đề) |
| Mở rộng 2026-12-10 (tải nhiều file costsheet, tối đa 30): UC-103, UC-104, BR-183..BR-187, BR-127 / UC-69 sửa, F-21, Screen 1; AC-227..AC-234 | `business/costsheet_batch_business.py` (BR-183 FileCountRule, BR-184 status, BR-186 notes, BR-187 created_message), `business/costsheet_import_business.py::file_price_type` (BR-185), `models/enums.py` (BatchFileStatus), `models/access.py` (UC-103, UC-104), `dto/costsheet_import_dto.py` (CostsheetFilesRequest, CostsheetBatch*), `builders/costsheet_batch_builders.py` (F-21), `services/check_costsheet_files_service.py` (UC-103), `services/create_costsheets_from_files_service.py` (UC-104), `services/export_costsheet_batch_service.py` (F-21), `services/preview_costsheet_import_service.py` (auto_price_type), `frontend/.../components/costsheet_batch_import.py`, `pages/costsheet_list_page.py`, `business/translation_texts.py` (+39 dòng); test `tests/test_batch_import_20261210.py` |
| Mở rộng 2026-12-14 (Team Dệt): BR-188..BR-191, BR-51/52/53/121/125/148/149 sửa, 4.10, 4.11, 4.37, UC-91, Screen 1, 2, 3, 9; AC-235..AC-241 | `models/enums.py` (RoleCode.DET, Team.DET), `models/access.py` (TEAM_ROLES + DET, nhãn "Team Dệt"), `business/access_business.py` (TeamRule câu mới, WeavingTeamJobRule BR-190, `ensure_job_team`), `services/create_dyeing_job_service.py`, `copy_dyeing_job_service.py`, `create_dyeing_job_from_excel_service.py`, `preview_dyeing_job_import_service.py` (BR-190), `business/department_review_business.py` (`sheet_in_scope`, `weaving_team`, `weaving_not_needed` BR-189), `services/get_doc_review_service.py` ("Dệt HCM – Không cần (team Dệt)"), `models/email.py` (COPY_TYPE, AddressBook.copy_on_submit), `repositories/email_data.py` (address_book), `business/email_business.py` (`waiting_recipients`, `resolve(keep_actor)` BR-191), `services/submit_costsheet_service.py`, `submit_dyeing_job_service.py` (E-01 / E-03, câu "trưởng team Dệt"), `services/get_my_email_settings_service.py`, `save_my_email_settings_service.py`, `dto/email_dto.py` (copy_on_submit), `business/translation_texts.py`; giao diện: `components/labels.py` (`team_text`), `components/email_settings.py` (ô tick), `pages/costsheet_list_page.py`, `costsheet_page.py`, `my_tasks_page.py`; kiểm tra: `tests/test_team_det_20261214.py`; không đổi dữ liệu đã lưu (không cần bản nâng cấp dữ liệu) |
| Mở rộng 2026-12-14 (b) (email phiếu gia công chờ duyệt): BR-192, BR-193, BR-151 / UC-92 sửa; AC-242..AC-245 | `business/email_business.py` (`job_price_rows` BR-192 + dòng Tổng sau `capped`, `job_waiting(job, signer_name, signer_email)` BR-193), `models/email.py` (`MailNotice.signature`, ký một lần cuối email trong `mail_content`), `repositories/email_data.py` (`saved_address` 4.36), `services/submit_dyeing_job_service.py` (truyền tên + email người gửi duyệt), `business/translation_texts.py` (3 chữ mới); kiểm tra: `tests/test_email_table_20261214.py`; không đổi màn hình, không đổi dữ liệu đã lưu |
| Mở rộng 2026-12-18 (giá sợi theo hình thức bán): BR-194 mới; BR-42, BR-129 sửa; AC-246..AC-251 | `business/costsheet_import_business.py` (`_no_yarn` / `_file_yarns`: Vải Nhuộm, Gia công nhuộm bỏ qua bảng sợi của file trong `check`, `apply`, `_tick_anomalies`; `_check_yarns(..., need_price)` không bắt giá với Gia công dệt), `business/submission_business.py` (`NO_YARN_PRICE_FORMS` = gia công + Vải Nhuộm cho `missing_data` BR-42 và `expired_prices` BR-44; `missing_data` không đòi Se / Hồ với `NO_WEAVING_FORMS`, BR-194 d); kiểm tra: `tests/test_yarn_price_20261218.py`; không đổi màn hình, không đổi dữ liệu đã lưu |
| Mở rộng 2026-12-21 (báo cáo doanh thu ngành – Nhuộm TCDN): 4.41, UC-105..UC-108, BR-195..BR-204, F-22; AC-252..AC-264 | `models/enums.py` (ReportType, ReviewSource.REPORT), `models/master.py` (ReportExchangeRate 4.41), `models/revenue_report.py` (RevenueLine: doc_type, line_no, dyed, outsource_scope, gaps, file_values; RevenueTotals.outsourcing_full, grand_total; RevenueReport: report_type, plan_no, saved_by_name, saved_at, report_rate, label; CompareTotalRow, CompareOcRow, RevenueView), `models/access.py` (UC-105..UC-108), migration `migrations/0010_report_exchange_rate_table_ty_gia_bao_cao.py`, `repositories/master_repository.py` (ReportExchangeRateRepository, năm 2026 = 24.200), `repositories/revenue_report_repository.py` (Thực tế / Kế hoạch, version), `repositories/revenue_data.py` (revenue_sources, report_rate), `business/revenue_report_business.py` (BR-195 lines/is_ht, BR-196, BR-197 statuses/review_rows, BR-198 gaps, BR-199 dyed_flag/outsource_scope, BR-202 suggestions, BR-203 next_plan_no/version_label, BR-204 CompareRule compare_totals/compare_lines), `builders/revenue_builders.py` (RevenueResponseBuilder, RevenueExcelBuilder BR-201, RevenueCompareBuilder, RevenueCompareExcelBuilder F-22), `dto/revenue_dto.py`, `dto/master_dto.py`, services `save_revenue_plan_service.py` (UC-107), `review_revenue_lines_service.py` (UC-105), `compare_revenue_reports_service.py` + `export_revenue_compare_service.py` (UC-108), `save_report_rate_service.py` + `list_report_rates_service.py` (UC-106), `get/preview/save/recalculate/export_revenue_report_service.py`, `create_sales_requests_service.py` (BR-202), controller 6 hàm mới; màn hình `pages/revenue_report_page.py` (Loại Thực tế / Kế hoạch, bản kế hoạch, bảng duyệt, bảng gửi Sales, thẻ So sánh), `pages/exchange_rate_page.py` (Tỷ giá báo cáo ngành theo năm); kiểm tra: `tests/test_revenue_bcdt_20261221.py` |
| Mở rộng 2026-12-22 (email costsheet chờ duyệt theo mẫu): BR-205 mới, BR-206 chờ (xem mục 10); BR-151, UC-20 sửa; AC-265, AC-266, AC-268 | `business/email_business.py` (`costsheet_waiting` + `_waiting_facts`, `costsheet_cost_rows`, `costsheet_yarn_rows`, `costsheet_price_rows`; `bilingual` dịch cả các bảng thêm), `business/translation_texts.py` (11 chữ mới); kiểm tra: `tests/test_costsheet_mail_20261222.py`; không đổi màn hình, không đổi dữ liệu đã lưu |
| Mở rộng 2026-12-22 (b) (email: tiếng Anh ghi USD): BR-207, BR-151 sửa; AC-269, AC-271; BR-208 / AC-270 chờ (xem mục 10) | `business/email_business.py` (`in_usd`; `costsheet_waiting` dựng phần tiếng Anh từ bản USD: `_waiting_facts(usd=True)`, `_waiting_tables`, `costsheet_cost_rows` / `costsheet_yarn_rows` / `costsheet_price_rows` có `usd`; `bilingual(english_source=...)`; `_sheet_facts` ghi đơn giá USD 2 số lẻ), `business/translation_texts.py` (5 chữ mới); kiểm tra: `tests/test_email_usd_20261222.py`; không đổi màn hình, không đổi dữ liệu đã lưu |
| Mở rộng 2026-12-22 (c) (Team Gia công nhuộm): BR-209..BR-211; BR-51, BR-52, BR-53, BR-190, 4.11, UC-40, UC-45, Screen 8 sửa; AC-272..AC-275 | `models/enums.py` (`RoleCode.GCN`), `models/access.py` (nhãn "Team Gia công nhuộm", `TEAM_ROLES`), `business/access_business.py` (`JobTeamRule` BR-210, `JobOnlyTeamRule` BR-211, `ensure_team`, `job_refusal`, `can_make_jobs`, `ensure_job_team(gcn_in_use)`), `repositories/email_data.py` (`role_in_use`), services `create_dyeing_job`, `copy_dyeing_job`, `preview_dyeing_job_import`, `create_dyeing_job_from_excel` (BR-210), `list_dyeing_jobs` + `dto/dyeing_job_dto.py` (`can_create`), `business/translation_texts.py`; `frontend/.../pages/dyeing_job_page.py` (ẩn Tạo / Sao chép / tải file khi không lập được); kiểm tra: `tests/test_gcn_team_20261222.py`; không đổi dữ liệu đã lưu |
| Mở rộng 2026-12-22 (d) (báo cáo doanh thu ngành – Dệt HCM): BR-212..BR-216; 4.30a, F-13, F-14, UC-65, UC-66, UC-68, BR-121 / BR-198 / BR-199, Screen 11 sửa; AC-276..AC-283 | `models/revenue_report.py` (VolumeRow.unit_name / job_price, RevenueLine.unit_name, RevenueTotals.kg_volume), `constants.py` (COL_VOL_JOB_PRICE, NGC_SE_KIND), `builders/file_readers.py` (`is_ngc_se`, dòng NGC se không OC, lỗi thiếu Mặt hàng), `business/revenue_report_business.py` (BR-212 `kind`, BR-213 `ngc_se_line`, BR-214 `totals` / `compare_totals`, BR-215 `short_process` + `weaving_gaps`, `file_only`), `dto/revenue_dto.py`, `builders/revenue_builders.py` (BR-216 WEAVING_LEFT / WEAVING_RIGHT, công thức GP, BCDT_SO Dệt, file mẫu có Giá nhận GC), `business/translation_texts.py`; `frontend/.../pages/revenue_report_page.py` (2 ô sản lượng, dấu 🟦, cột ĐVT / Giá nhận GC); kiểm tra: `tests/test_revenue_det_20261222.py`; không đổi dữ liệu đã lưu. Giả định (triển khai): bảng không tô màu từng dòng được nên dòng NGC se đánh dấu 🟦 ở cột Loại hàng; trang BCDT_SO ghi số (không ghi công thức), giống báo cáo Nhuộm. |
| Mở rộng 2026-12-22 (e) (Trưởng team GCN duyệt mọi phiếu gia công): BR-217, BR-53 sửa; AC-284 | `business/access_business.py` (`leads_jobs`, `can_view`, `can_approve`); kiểm tra: `tests/test_gcn_lead_20261222.py`; không đổi màn hình, không đổi dữ liệu đã lưu |
| Mở rộng 2026-12-24 (bảng chờ duyệt: bộ lọc, số trung bình, xác nhận GP dưới ngưỡng): 4.19a, UC-109, UC-110, BR-218..BR-221; UC-47, UC-48, Screen 2 / 3 / 8 sửa; AC-285..AC-292 | `models/approval.py`, `models/costsheet.py` + `models/dyeing_job.py` (`gp_confirmation`), `business/approval_table_business.py` (BR-218, BR-219), `business/approval_business.py` (`GpConfirmedRule`, `confirm_low_gp`, `confirmation_comment`), `services/filter_approvals_service.py`, `services/average_approvals_service.py`, 4 service duyệt, `builders/task_row_builder.py` (`ApprovalItemBuilder`); màn hình: `components/approval_table.py`, `components/dialogs.py`, `components/costsheet_toolbar.py`, `pages/my_tasks_page.py`, `pages/costsheet_page.py`, `pages/dyeing_job_page.py`; kiểm tra: `tests/test_gp_confirm_20261224.py`; dữ liệu cũ giữ nguyên |
| Mở rộng 2026-12-24 (b) (Kiêm gia công nhuộm): BR-222, BR-223; BR-51, BR-52, BR-210, Screen 8 sửa; AC-293..AC-297 | `models/enums.py` (`RoleCode.KIEM_GCN`), `models/access.py` (nhãn), `business/access_business.py` (`makes_jobs_too`, `job_team`, `job_refusal`, `ensure_job_team`, `can_view`, `TeamRule.describe_violation`), `business/translation_texts.py`; kiểm tra: `tests/test_kiem_gcn_20261224.py`; không đổi bố cục màn hình, không đổi dữ liệu đã lưu |
| Mở rộng 2026-12-25 (hệ số theo khách hàng): 4.7a, UC-111, BR-224, BR-225; BR-24, Screen 2 / 5 sửa; AC-298..AC-304 | `models/master.py` (`CustomerFactorTable`, `CustomerFactorLine`, `NamedCustomerFactors`, `AppliedCustomerFactors`), `models/costing_data.py`, `models/costing_context.py`, `models/costsheet_result.py` (`customer_factors`, trống với phiếu cũ), migration `0011`; BR-224: `business/customer_factor_business.py` (`table_for`, `lines_for`), `business/weaving_business.py::_factor`, `business/norm_lookup_business.py::apply_customer_factors`; BR-225: `ensure_customer`, `ensure_lines`, `ensure_date_free`; `services/save_customer_factors_service.py`, `services/list_customer_factors_service.py`, `dto/customer_factor_dto.py`; màn hình: `components/customer_factors.py`; kiểm tra: `tests/test_customer_factors_20261225.py` |
| Mở rộng 2026-12-28 (người nhận báo cáo doanh thu theo ngành): 4.42, UC-112, UC-113, BR-226..BR-229; BR-149, BR-155, BR-157, UC-65, UC-67, UC-92, UC-101, Screen 11 / 16 sửa; AC-305..AC-313 | `models/email.py` (`RevenueRecipients`, `ReportRecipient`), migration `0012`; `business/revenue_recipient_business.py` (BR-226..BR-229), `business/email_business.py` (`resend`: gửi lại đúng người của lần đó); `repositories/email_repository.py` (`RevenueRecipientRepository`), `repositories/email_data.py` (`deliver_quietly`); `dto/email_dto.py`, `dto/revenue_dto.py` (`recipients`); services `list_/save_/reset_/get_report_recipients`, `save_/recalculate_/lock_revenue_report`; màn hình `components/report_recipients.py`, `revenue_report_page.py`, `recipient_email_page.py`; kiểm tra: `tests/test_report_recipients_20261228.py` |
| Mở rộng 2026-12-30 (b), (c) (tên sợi tương đương, nguồn chuẩn, phiếu nháp cần điều chỉnh, gia công dệt từ Excel): 4.43..4.45, UC-115..UC-119, BR-235..BR-245; BR-42, BR-128, BR-129, BR-184, BR-187, BR-231, BR-232, BR-234, Screen 1..4 sửa; AC-325..AC-348 | `models/yarn_names.py`, `models/standard_source.py` (`standard_of`, `gap_of`, `data_mark`), `models/adjustment.py`, `models/costsheet.py` (adjustments), migration `0014`, `repositories/standard_repository.py`; `business/standard_business.py` (BR-235..BR-237, BR-240), `business/adjustment_business.py` (BR-243), `business/fabric_source_business.py` (BR-241), `business/costsheet_import_business.py` (`draft`, `match_yarns`, `with_choices`, `file_snapshot`: BR-235, BR-236, BR-242, BR-245), `business/costsheet_batch_business.py` (BR-244), `business/submission_business.py`; services `save_standard_sources`, `get_source_status`, `save_yarn_names`, `decide_yarn_name`, `list_yarn_names`, `export_fabric_differences`, `resolve_adjustment`, `search_fabrics`, `list_my_tasks`, 4 services tải file; `dto/standard_dto.py`; màn hình: `components/adjust_box.py`, `components/standard_source.py`, `components/fabric_sources.py`, `components/costsheet_batch_import.py`, `pages/costsheet_list_page.py`, `pages/costsheet_page.py`, `pages/fabric_data_page.py`, `pages/my_tasks_page.py`; kiểm tra: `tests/test_standard_source_20261230.py`, `tests/test_adjust_draft_20261230.py` |
| Mở rộng 2026-12-30 (nguồn mã vải WFX / Peace): 4.1a, UC-114, BR-230..BR-234; 4.11, BR-01, BR-126, BR-129, UC-01, UC-03, UC-04, UC-15, UC-16, Screen 2 / 4 sửa; AC-314..AC-324 | `models/fabric_source.py` (`FabricSourceData`, `FabricSet`, `missing_of`, `reminder`), migration `0013`; BR-230: `business/fabric_import_business.py::merge`, `repositories/fabric_repository.py` (`FabricSourceRepository`, `load_fabric_set`), `services/save_fabric_service.py`; BR-231, BR-232: `business/fabric_source_business.py`, `business/costsheet_business.py` (`use_fabric`, `change_source`), `services/compare_fabric_source_service.py`, `services/change_fabric_source_service.py`; BR-233: `business/costsheet_business.py::refresh_fabric`; BR-234: `business/costsheet_import_business.py::source_for`; BR-126: `repositories/department_data.py`, `business/department_review_business.py`; màn hình: `components/fabric_sources.py`, `components/costsheet_order.py`, `pages/costsheet_page.py`, `pages/fabric_data_page.py`; kiểm tra: `tests/test_fabric_source_20261230.py` |
| Screen 1 | `frontend/features/woven_costing/pages/costsheet_list_page.py` |
| Screen 2 | `pages/costsheet_page.py` + `components/costsheet_*.py` |
| Screen 3 | `pages/my_tasks_page.py` |
| Screen 4 | `pages/fabric_data_page.py` |
| Screen 5 | `pages/norm_parameter_page.py` |
| Screen 6 | `pages/exchange_rate_page.py` |
| Screen 7 | `pages/customer_page.py` |
| Navigation, roles | `frontend/features/woven_costing/manifest.py` |
| Tests | `backend/features/woven_costing/tests/` (AC-09: `test_ac09_real_costsheets.py`) |
