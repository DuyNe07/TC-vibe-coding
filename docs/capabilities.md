# Ứng dụng này làm được những gì (danh mục khả năng)

Dành cho người dùng nghiệp vụ và cho AI: trước khi hứa với người dùng điều gì, AI phải đối chiếu danh mục này.
Mỗi dòng "Làm được" đều đã có sẵn thư viện và lớp dùng chung trong khung sườn, không cần cài thêm gì.

## 1. File Excel (.xlsx, .xls, .csv) - dùng nhiều nhất
| Làm được | Ở đâu trong code |
|---|---|
| Đọc file người dùng tải lên, kiểm tra từng dòng theo quy tắc, báo dòng nào sai vì sao | `ExcelReader` (`backend/shared/file_io`) + `business/` (BR-xx) |
| Tạo **file mẫu** để người dùng tải về rồi điền | `ExcelWriter` trong một service "tải file mẫu" |
| Xuất báo cáo Excel (nhiều sheet, nhiều bảng, tiêu đề cột tiếng Việt) | `ExcelWriter` |
| Nhận nhiều file một lần, gộp lại, đối chiếu giữa các file | nhiều `ExcelReader` trong cùng một service |
| Chấp nhận tên cột viết khác nhau (có dấu / không dấu / hoa thường) | `normalize_key` (`backend/shared/utils`) |
| Giới hạn dung lượng và số dòng để không treo máy | `constants.py` của chức năng |

## 2. File Word (.docx) và PDF
| Làm được | Ở đâu |
|---|---|
| Đọc nội dung Word (đoạn văn, bảng) để lấy dữ liệu | `WordReader` |
| Tạo file Word mới (tiêu đề, đoạn văn, bảng) | `WordWriter` + `WordContent` |
| Điền dữ liệu vào **file Word mẫu** có chỗ trống (hợp đồng, quyết định, phiếu) | `WordTemplateRenderer` |
| Đọc chữ trong PDF để lấy số liệu | `PdfTextReader` |
| Không làm được: sửa trực tiếp PDF, đọc PDF chỉ là ảnh chụp (scan) | - |

## 3. Lưu dữ liệu trong ứng dụng
**Nên dùng cho hầu hết chức năng.** Mỗi chức năng tự tạo bảng của mình. Khi chạy trên máy người làm, dữ liệu chỉ nằm
trên máy đó; muốn thử với dữ liệu chung thì đưa lên bản dùng thử. Ở bản dùng thử và bản chính thức: dữ liệu còn nguyên khi tắt máy, đổi máy, cập nhật phiên bản; nhiều người
cùng xem; tháng sau mở lại dùng tiếp, không phải tải lại file. AI ưu tiên giải pháp có lưu dữ liệu (dữ liệu đã nhập,
kết quả tính, trạng thái, lịch sử, danh mục dùng lại) và lưu gọn: mỗi dòng nghiệp vụ lưu một lần, số tổng hợp tính lại
từ dữ liệu đã lưu, phân kỳ bằng một trường kỳ / trạng thái thay vì nhân bản bảng.

| Làm được | Ở đâu |
|---|---|
| Lưu danh sách/bản ghi lâu dài (thêm, sửa, xoá, tìm, lọc) trong cơ sở dữ liệu của ứng dụng | `SqlRepository` -> bảng `<github người làm>__<chức_năng>__<tên>` (dùng chung cho mọi người; máy người làm, bản dùng thử và bản chính thức có dữ liệu riêng, không tự chuyển từ nơi này sang nơi kia) |
| Xoá không mất dữ liệu: bản ghi bị xoá chỉ được đánh dấu (cờ xoá, ai xoá, lúc nào), có thể khôi phục / làm màn hình "Thùng rác" | `repository.delete` / `restore` / `list_deleted` |
| Trạng thái và luồng duyệt (ví dụ Nháp -> Đã gửi -> Đã duyệt) | enum trong `models/` + quy tắc chuyển trạng thái trong `business/` |
| Lịch sử thay đổi (ai sửa, lúc nào) nếu nghiệp vụ cần | thêm trường vào model, lấy người đang đăng nhập từ `self.current_user` |
| Không làm được: nối tới SQL Server / ERP / Google Sheets của hệ thống khác; nhiều người cùng gõ vào một dòng cùng lúc (người lưu sau được báo để tải lại trang, không ghi đè phần của người lưu trước) | - |

## 4. Giao diện (Streamlit)
| Làm được | Ở đâu |
|---|---|
| Bảng như Excel: lọc, sắp xếp, tìm, xem toàn màn hình, tải CSV | `data_table` |
| Sửa trực tiếp trong ô như Excel, thêm/xoá dòng rồi bấm Lưu | `editable_table` |
| Chọn một dòng để xem chi tiết / sửa | `data_table(selection="single")` |
| Form nhập liệu (chữ, số, ngày, chọn một / nhiều, bật tắt) | `st.text_input`, `st.number_input`, `st.date_input`, `st.selectbox`... |
| Ô số liệu tổng hợp (KPI); biểu đồ cột / đường / vùng / tròn, kết hợp cột + đường (2 trục), điểm / bong bóng, phân bố (histogram, hộp, violin), bản đồ nhiệt, thác nước, phễu, cây (treemap / sunburst), và mọi biểu đồ của seaborn / matplotlib (dạng ảnh); hiện số ngay trên cột / điểm (`labels=True`); tự gộp nhóm nhỏ vào "Khác", tự rút gọn khi quá nhiều điểm | `stat_row`, `bar_chart`, `line_chart`, `pie_chart`, `combo_chart`, `scatter_chart`, `histogram_chart`, `box_chart`, `heatmap_chart`, `waterfall_chart`, `funnel_chart`, `treemap_chart`, `pyplot_chart` |
| Kéo thả giống Trello: kéo một thẻ từ cột / ngày này sang cột / ngày khác, hoặc đổi thứ tự trong cột (dùng chuột; vẫn nên có nút làm cùng việc đó) | `DragBoard` |
| Lịch tháng / tuần, thời khoá biểu có kẻ ô, tiêu đề ghim khi cuộn, thẻ màu theo loại | `ruled_grid` + `DragBoard` |
| Lịch tô màu theo trạng thái từng ngày (kèm hai mốc giờ và số ngày mỗi trạng thái), cả tháng hoặc từng tuần, trên điện thoại tự thành danh sách | `month_days`, `week_days` |
| Căn chữ trái / giữa / phải trong nút bấm và ô nhập, cho một ô, một khối hoặc cả trang | `align_text` |
| Tải file lên, tải file về | `file_upload`, `download_button` |
| Hộp thoại xác nhận, tab, khối gấp gọn | `st.dialog`, `st.tabs`, `st.expander` |
| Mỗi chức năng là một ứng dụng: một thẻ ở Trang chủ, bấm vào thì menu bên trái hiện các màn hình của ứng dụng đó | `manifest.py` (`pages=(...)`) |
| Tài khoản master (cấp trên quản trị viên): chỉ master tạo / sửa / xoá quản trị viên và tick ứng dụng cho từng quản trị viên | có sẵn trong khung sườn (`/admin`) |
| Mã nhân viên và email của từng tài khoản: người dùng tự nhập một lần (hoặc lúc đăng ký), tự sửa khi mã chưa được đối chiếu, sau đó quản trị viên sửa ở `/admin` | `EmployeeProfileManager` (`backend/core/profile`) |
| Danh bạ nhân sự dùng chung: ứng dụng nạp file nhân sự thì tài khoản được đối chiếu mã + họ tên ngay; quản trị viên xem ai đã có tài khoản, ai chưa, tài khoản nào không khớp ở `/admin`, thẻ "Nhân sự"; ứng dụng khác lấy được mã, họ tên, phòng ban của người đang đăng nhập | `EmployeeDirectory` (`backend/core/people`), `current_employee()` (`backend/core/profile`) |
| Mỗi người làm có đường dẫn riêng cho các ứng dụng của mình, ví dụ `/tenban-ten-ung-dung` | `backend/app_registry.py` |
| Đăng nhập; nhân viên tự đăng ký tài khoản bằng email công ty (họ tên, mã nhân viên, mật khẩu; tên đăng nhập tự lấy từ email) và dùng ngay các màn hình đã mở cho mọi người; quản trị viên tạo tài khoản, nhóm người dùng và cấp quyền theo từng ứng dụng: chọn ứng dụng rồi tick màn hình cho từng người / nhóm (quyền = quyền cá nhân + quyền của các nhóm); đặt từng ứng dụng là công khai (mọi tài khoản đều mở được, kể cả tài khoản tạo sau này) hay riêng tư; dữ liệu chia theo nhóm: người cùng nhóm xem dữ liệu của nhau, chỉ người tạo được sửa / xoá | có sẵn trong khung sườn: trang "Người dùng & phân quyền", mở bằng địa chỉ `/admin` (không có trên menu) |
| Chức năng mẫu tự ẩn khi app đã có chức năng thật đầu tiên | có sẵn trong khung sườn |
| Menu bên trái của ứng dụng chia màn hình theo nhóm (ví dụ Sales, Phòng SO); chỉ hiện những gì người dùng được phép mở | `manifest.py` + `menu_group` của trang |
| Không làm được: đổi logo-màu riêng cho một chức năng, giao diện mobile riêng, tự động cập nhật theo thời gian thực | - |

## 5. Tính toán, xử lý bằng Python
Bất cứ tính toán nào Python làm được đều dùng được, miễn là viết trong `business/` (quy tắc, công thức) hoặc
`builders/` (biến đổi dữ liệu):
- cộng trừ nhân chia, phần trăm, làm tròn theo quy tắc kế toán (`Decimal`, không sai số);
- tính theo ngày tháng: số ngày làm việc, hạn xử lý, tuổi tồn kho;
- nhóm, tổng hợp, xếp hạng, so sánh giữa hai kỳ, đối chiếu hai danh sách (pandas);
- phân bổ, chia lô, tính giá bình quân, tính lương/thưởng theo công thức, kiểm tra trùng lặp;
- sinh mã tự động, chuẩn hoá tên (bỏ dấu, viết hoa), kiểm tra định dạng (mã số thuế, số điện thoại).

## 6. Lấy dữ liệu từ web (tải trang, "cào" dữ liệu)
| Làm được | Ở đâu |
|---|---|
| Tải một trang web công khai theo địa chỉ, lấy chữ, **bảng**, danh sách liên kết | `fetch_page` (`backend/shared/web`) -> `.text()`, `.tables()`, `.links()`, `.find_texts("//h2")` |
| Tải một file trên mạng (Excel, PDF) rồi xử lý như file người dùng tải lên | `fetch_file` + `ExcelReader` / `PdfTextReader` |
| Lặp qua danh sách địa chỉ người dùng nhập hoặc dán từ Excel, lưu kết quả và xuất Excel | service của chức năng: `fetch_page` -> `business/` -> `repositories/` -> `ExcelWriter` |
| Giới hạn an toàn: chỉ `http/https`, chờ tối đa 20 giây, tối đa 10 MB mỗi trang; lỗi báo rõ nguyên nhân (chức năng có thể bọc lại thành câu tiếng Việt của mình) | `WEB_TIMEOUT_SECONDS`, `WEB_MAX_BYTES`, `WebFetchError` |

Chưa làm được, và cách đi đường khác:
- **Tìm kiếm Google / Bing tự động:** không có sẵn. Google không cho tìm kiếm tự động miễn phí. Hai cách thay thế:
  (a) người dùng dán danh sách địa chỉ (hoặc một file Excel chứa địa chỉ) rồi app tự tải và bóc dữ liệu;
  (b) nếu đơn vị có khoá API của dịch vụ tìm kiếm (Google Custom Search, Bing...), AI có thể thêm: cần khoá đặt
  trong file `.env` và mạng nội bộ cho phép ra ngoài. Hãy nói rõ ở Prompt 0.5 nếu cần.
- **Trang cần đăng nhập, trang chỉ hiện dữ liệu sau khi chạy JavaScript, trang có CAPTCHA:** không lấy được (ứng dụng
  không mở trình duyệt thật).
- **Mạng công ty chặn ra ngoài (proxy):** nếu máy có proxy, đặt biến `HTTP_PROXY` / `HTTPS_PROXY` trong `.env`.
- Chỉ lấy dữ liệu công khai và đúng điều khoản của trang; không tải hàng loạt gây nghẽn trang của người khác.

## 7. Gửi email qua hộp thư công ty (Outlook)
| Làm được | Ở đâu |
|---|---|
| Gửi email khi người dùng bấm nút hoặc tự động theo lịch (mục 8): tiêu đề, nội dung ghép từ nhiều phần (tiêu đề mục, đoạn văn, **bảng số liệu**, **biểu đồ cột / đường**, đường dẫn), gửi tới nhiều người (To / Cc / Bcc), đính kèm file Excel / Word / PDF do ứng dụng tạo | `self.mailer.send(MailMessage(...))` trong một service, nội dung bằng `MailContent` (`backend.core.mail`) |
| Gửi **dưới tên người đang đăng nhập**: mỗi người tự điền địa chỉ email công ty và mật khẩu email một lần ở "Email của tôi" (menu trái, dưới tên mình), có nút gửi thử | có sẵn trong khung sườn |
| Gửi **dưới tên ứng dụng** (ứng dụng trên máy chủ đứng giữa tổng hợp rồi gửi): quản trị viên điền hộp thư của ứng dụng ở `/admin`, thẻ "Email ứng dụng". Có hộp thư ứng dụng thì dùng nó, chưa có thì dùng hộp thư của người đang đăng nhập | có sẵn trong khung sườn (`SendAs`) |
| Mọi email tự có dòng cuối "Email tự động từ app <đường dẫn ứng dụng>"; mật khẩu email được mã hoá khi lưu | có sẵn trong khung sườn |
| Danh sách người nhận lưu trong ứng dụng (ví dụ màn hình "Người nhận báo cáo") | bảng dữ liệu của chính chức năng (`SqlRepository`) |
| Giới hạn an toàn: tối đa 100 người nhận và 20 MB file đính kèm mỗi email, bảng trong email tối đa 200 dòng (nhiều hơn thì đính kèm Excel) | `APP_MAIL_MAX_RECIPIENTS`, `APP_MAIL_MAX_ATTACHMENT_MB`, `MAIL_TABLE_MAX_ROWS` |
| Không làm được: đọc hộp thư đến, gửi Zalo / Teams, gửi bằng dịch vụ email ngoài công ty | - |

## 8. Tự chạy theo lịch (chỉ ở bản chính thức)
Ở bản chính thức, ứng dụng có thể tự làm một việc đúng lịch, không cần ai mở ứng dụng. Máy người làm và bản dùng thử
**không** chạy lịch: muốn thử thì trên màn hình phải có nút bấm làm cùng việc đó.

| Làm được | Ở đâu |
|---|---|
| Tự chạy một việc **hằng ngày / hằng tuần (thứ mấy) / hằng tháng (ngày mấy, hoặc ngày cuối tháng)** vào một giờ định sẵn (giờ Việt Nam): tổng hợp dữ liệu, kiểm tra dữ liệu, gửi email báo cáo kèm bảng, biểu đồ, file Excel | `@scheduled(at="17:30", ...)` trên một việc của controller (`backend.core.jobs`) |
| Việc **của ứng dụng**: chạy một lần mỗi kỳ, gửi bằng hộp thư của ứng dụng (ví dụ báo cáo tuần gửi sếp). Quản trị viên bật / tắt ở `/admin`, thẻ "Tác vụ tự động" | có sẵn trong khung sườn |
| Việc **theo từng người**: mỗi người tự bật cho mình ở "Lịch tự động của tôi" (menu trái), việc chạy dưới tên người đó và gửi bằng hộp thư người đó tự điền (ví dụ cuối ngày tổng hợp các phiếu tôi tạo rồi gửi đi). Có thể giới hạn cho người giữ một vai trò của ứng dụng (ví dụ chỉ "người phụ trách") | `per_user=True`, `role="..."` |
| Xem lần chạy gần nhất, kết quả, lỗi; bấm "Chạy ngay" để chạy lại bằng tay | `/admin` thẻ "Tác vụ tự động"; mỗi người xem việc của mình ở "Lịch tự động của tôi" |
| Giới hạn: mỗi việc chạy đúng một lần mỗi kỳ; lỗi thì **không tự chạy lại** (tránh gửi trùng email) mà hiện rõ để bấm "Chạy ngay"; máy chủ tắt đúng giờ hẹn thì chạy bù trong cùng ngày, không bù ngày cũ; việc vừa bật sau giờ hẹn thì bắt đầu từ kỳ sau | có sẵn trong khung sườn |
| Không làm được: lịch dày hơn một lần mỗi ngày (mỗi giờ, mỗi 5 phút), chạy theo lịch trên máy người làm hoặc ở bản dùng thử | - |

## 9. Những việc ứng dụng không làm (đừng hứa với người dùng)
| Việc | Vì sao / thay thế |
|---|---|
| Gửi Zalo/Teams tự động, đọc email đến | Không có. Gửi email đi thì được (mục 7) |
| Chạy tự động nhiều lần trong ngày, hoặc theo lịch trên máy người làm / bản dùng thử | Lịch ngày / tuần / tháng chỉ có ở bản chính thức (mục 8). Thay bằng: người dùng bấm nút khi cần |
| Nối trực tiếp vào ERP / SQL / Google Sheets | Chưa có. Thay bằng: xuất file từ hệ thống kia rồi tải lên đây |
| Dùng cho hàng triệu dòng dữ liệu | Mỗi bản ghi lưu dạng một tài liệu JSON trong PostgreSQL, lọc trong Python; phù hợp đến khoảng 200 nghìn dòng mỗi bảng. Có giới hạn an toàn: file Excel tối đa 200 nghìn dòng, bảng hiển thị tối đa 200 nghìn dòng (bảng chọn dòng 10 nghìn, bảng sửa trực tiếp 5 nghìn), biểu đồ tự rút gọn |
| Đăng nhập bằng tài khoản Windows / Microsoft (SSO) | Chưa có. Tài khoản do quản trị viên tạo trong ứng dụng |
| Chạy trên điện thoại như app cài đặt | Chỉ là web nội bộ, mở bằng trình duyệt |

Cần một khả năng chưa có trong danh mục này? Không tự ý thêm thư viện: ghi vào tài liệu nghiệp vụ và hỏi người phụ
trách khung sườn (`requirements.txt` do khung sườn quản lý - xem `docs/rules/08-dependencies-and-running.md`).
