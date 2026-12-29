# Các prompt: từ nghiệp vụ đến chức năng chạy trên server

Mỗi file prompt là **toàn bộ nội dung cần dán**: mở file → `Ctrl + A` → `Ctrl + C` → dán vào ô chat của AI (Claude Code,
Cursor...). Không cần sửa gì trong prompt. Nếu công cụ không cho dán dài, gõ một dòng:
`Đọc file docs/prompt/<tên file> và làm đúng từng bước trong đó.`

## Làm chức năng mới (3 bước)
| Bước | Prompt | Bạn làm gì | Kết quả |
|---|---|---|---|
| 0.5 | [00-discovery.md](00-discovery.md) | Kể công việc hiện tại và mong muốn, đính kèm file mẫu (Excel, Word, PDF). Trả lời "đúng rồi" ở bản tóm tắt | Ghi chép `docs/business/_sources/<chủ đề>-discovery.md` |
| 1 | [01-business-analysis.md](01-business-analysis.md) | Trả lời câu hỏi về cách ứng dụng hoạt động (không hỏi code). Trả lời "đồng ý" để chốt | Tài liệu nghiệp vụ `docs/business/<chức năng>.md`, trạng thái `Ready for implementation` |
| 2 | [02-implement-feature.md](02-implement-feature.md) | Trả lời **một lượt** về giao diện (hoặc gõ "ok") | AI tự làm backend + giao diện, tự kiểm tra, rồi hướng dẫn cách dùng |

## Khi đã có chức năng
| Khi nào | Prompt | Bạn làm gì | Kết quả |
|---|---|---|---|
| Có lỗi (màn hình báo lỗi, kết quả sai, app không chạy, không đăng nhập được) | [03-fix-error.md](03-fix-error.md) | Dán prompt kèm mô tả: bấm gì, màn hình hiện gì, hoặc ảnh chụp | AI tự tìm nguyên nhân thật (thư viện trên máy, dữ liệu trên máy, hay lỗi trong chức năng), sửa phần được phép sửa, kiểm tra lại, và nói rõ ai cần làm gì nếu không phải lỗi của chức năng |
| Lưu code lên GitHub, cập nhật bản mới nhất, gửi lên bản dùng thử | [04-sync-to-server.md](04-sync-to-server.md) | Trả lời **một lượt**: mô tả ngắn, cách đăng nhập GitHub (đăng nhập sẵn trên máy, mã truy cập, hoặc tự push). Sau đó bấm link, bấm *Create pull request*, đợi dấu kiểm tra xanh rồi bấm *Merge pull request* | Với từng ứng dụng: AI đặt lên bản mới nhất của nhóm (`dev`), sửa cho hợp khung sườn mới, kiểm tra, đẩy lên và **đưa link tạo Pull Request** (AI không tự tạo, không tự gộp). Gộp xong, bản dùng thử tự cập nhật |
| Đưa bản dùng thử lên bản chính thức | [06-release-to-prod.md](06-release-to-prod.md) | Xác nhận mọi người đã dùng thử, bấm link rồi bấm *Create pull request* | Người phụ trách đọc và duyệt, bản chính thức tự cập nhật |
| Muốn thêm vào một chức năng đã xong | [05-extend-feature.md](05-extend-feature.md) | AI đọc chức năng cũ, kể lại nó đang làm gì, rồi hỏi bạn muốn thêm gì. Trả lời câu hỏi, "đồng ý" ở bản tóm tắt, một lượt về giao diện | Tài liệu được cập nhật, phần mới được làm ngay trong chức năng cũ; phần cũ và dữ liệu cũ giữ nguyên |
| Chỉ muốn đổi giao diện | [02-implement-feature.md](02-implement-feature.md) | Gõ `Đổi giao diện chức năng <tên>` rồi dán prompt 2 trong cùng tin nhắn | Chỉ giao diện thay đổi, nghiệp vụ giữ nguyên |

Cấp quyền cho người dùng không cần prompt: quản trị viên làm trên trang `/admin` của ứng dụng
(chọn ứng dụng, tick màn hình cho từng người / nhóm).

## Các nhánh
Mọi ứng dụng đi **một đường duy nhất**: máy người làm → `dev` (bản dùng thử) → `prod` (bản chính thức).
- **Mỗi chức năng một nhánh riêng ngay trong repo này** - không fork repo trên GitHub, không clone lại, không chép thư
  mục. Ở bước 2 AI tự tạo nhánh `vibe/<tên-người-làm>-<chức-năng>-<ngàytháng>` từ `dev`. Phát triển thêm (prompt 5) theo
  cùng cách. Việc làm dở hoặc chỉ thử cho biết thì để ở nhánh này, không gửi Pull Request.
- `dev`: nhánh chung của nhóm = bản dùng thử trên server công ty, chỉ nhận qua Pull Request (không cần ai duyệt, người làm
  tự gộp khi dấu kiểm tra xanh). Chỉ gộp thứ đã dùng được.
- `prod`: bản chính thức; chỉ nhận **toàn bộ** `dev` qua Pull Request của prompt 6, người phụ trách đọc và gộp khi dấu
  kiểm tra xanh.
- `main`: không nằm trong đường đi này, chỉ người phụ trách khung sườn cập nhật. Không tạo nhánh từ `main`, không gửi Pull
  Request vào `main`.
- Không ai đẩy thẳng vào `main`, `dev`, `prod`.
- Prompt 4: AI đưa **link** tạo Pull Request vào `dev`. **Bạn tự bấm link rồi bấm *Create pull request*** (AI không tự tạo
  Pull Request), đợi dấu kiểm tra xanh rồi tự bấm *Merge pull request*. Dấu kiểm tra đỏ: dán prompt 3, rồi dán lại
  prompt 4 để gửi lại đúng nhánh đó.
- Prompt 6: AI đưa **link** tạo Pull Request từ `dev` lên `prod`; người phụ trách đọc và gộp.
- Gộp xong thì bản dùng thử / bản chính thức **tự cập nhật**, không ai phải chạy lệnh gì trên máy chủ.
- Đang mở app đúng lúc cập nhật thì trang có thể phải tải lại; phần đang nhập dở chưa bấm lưu sẽ mất. Đồng nghiệp vừa lưu mà
  bạn chưa thấy: đợi khoảng nửa phút rồi mở lại.
- Sửa gấp cũng đi `dev` rồi `prod`. Cần quay bản chính thức về phiên bản cũ: báo người phụ trách khung sườn.
- Ứng dụng chỉ một người dùng cũng đi đường này: quản trị viên cấp quyền ở `/admin`, người chưa được cấp thì không mở được.
- **Dữ liệu:** có ba nơi riêng: máy của bạn, bản dùng thử, bản chính thức. App chạy trên máy bạn chỉ lưu vào máy bạn, không
  ai khác thấy. Muốn thử với dữ liệu chung thì gộp vào `dev` rồi mở bản dùng thử (địa chỉ xin người phụ trách khung sườn). Dữ
  liệu nhập và quyền cấp ở nơi này không tự sang nơi khác, phải nhập và cấp lại.
- **Lịch tự động** chỉ chạy ở bản chính thức. Muốn thử ở bản dùng thử thì bấm nút làm cùng việc đó trên màn hình.

## Lần đầu cài trên máy
Lấy mã nguồn bản của nhóm: `git clone https://github.com/DuyNe07/TC-vibe-coding.git`, `cd TC-vibe-coding`,
`git checkout dev` (đã có thư mục: `git checkout dev` rồi `git pull`).
Trong PowerShell ở thư mục dự án: `powershell -ExecutionPolicy Bypass -File .\run.ps1`. Không cần điền gì thêm: app
tự tạo nơi lưu dữ liệu trên máy. Máy đã cài từ trước: file `.env` cũ còn các dòng `POSTGRES_*` thì xoá các dòng đó đi (app
đã bỏ qua chúng).

## Lưu ý
- **AI bị chặn viết code cho đến bước 2** (hoặc bước sửa lỗi / gửi lên server / phát triển thêm). Trước đó AI chỉ trao
  đổi và viết tài liệu, nên không "làm tắt" khi chưa hiểu đúng nghiệp vụ.
- **AI tự sửa khi gặp lỗi** trong phạm vi chức năng của nó, đến khi `scripts/check.py` và `scripts/doctor.py` đều đạt;
  không được sửa test hay giấu lỗi ([docs/rules/10-self-repair.md](../rules/10-self-repair.md)).
- Ở mỗi điểm dừng, AI chờ bạn trả lời. Sau lượt hỏi về giao diện, AI tự làm đến khi xong.
- Bị gián đoạn (hết lượt, mất mạng): dán lại đúng prompt đó, AI làm tiếp từ chỗ dở.
- Muốn biết app làm được gì: [docs/capabilities.md](../capabilities.md), hoặc hỏi AI ở bước 0.5.
- Trong Claude Code, khi AI xin quyền chạy lệnh / sửa file: chọn cho phép để AI làm tiếp.
