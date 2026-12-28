# TC-vibe-coding

Khung sườn để xây các công cụ nội bộ bằng **Streamlit** chỉ bằng cách ra lệnh cho AI ("vibe coding").
Bạn không cần biết lập trình: AI đọc bộ quy tắc trong `docs/` và luôn code theo đúng một cấu trúc.

## 1. Chạy ứng dụng

Yêu cầu: **Python 3.13** ([tải tại đây](https://www.python.org/downloads/), khi cài nhớ tick *Add python.exe to PATH*).
Nếu máy đang có môi trường `.venv` của phiên bản Python khác, `run.ps1` sẽ tự tạo lại và cài lại thư viện.

**Lần đầu: tạo file cấu hình `.env`** (máy người làm dùng **cơ sở dữ liệu thử**, chung với bản dùng thử; không bao giờ nối vào cơ sở
dữ liệu của bản chính thức):

```powershell
Copy-Item .env.example .env
notepad .env
```

Trong `.env`, điền 5 dòng kết nối cơ sở dữ liệu. Giá trị thật xin người phụ trách khung sườn (gửi riêng, không ghi
vào repo vì repo công khai):

```
POSTGRES_IP=<địa chỉ máy chủ>
POSTGRES_PORT=<cổng>
POSTGRES_DB=<tên cơ sở dữ liệu thử>
POSTGRES_USER=<tài khoản>
POSTGRES_PASSWORD=<mật khẩu>
```

`.env` chỉ nằm trên máy bạn và không bao giờ được đưa lên GitHub. Nếu để trống `POSTGRES_IP`, app sẽ chạy với cơ sở dữ
liệu tạm trên máy (`data/app.db`), dữ liệu không dùng chung với ai.

Mở **PowerShell** trong thư mục dự án và chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Script sẽ tự: kiểm tra/tạo môi trường `.venv` → cài thư viện (chỉ khi còn thiếu) → chạy app → mở trình duyệt
tại `http://localhost:8501/home`. Lần đầu mất vài phút để cài thư viện.
Đăng nhập lần đầu bằng `u-admin` / `u-admin` rồi đổi mật khẩu ngay. Trang tạo tài khoản và phân quyền không có trên menu:
gõ địa chỉ `http://localhost:8501/admin`.
Dừng ứng dụng: bấm `Ctrl + C` trong cửa sổ PowerShell.

Tuỳ chọn thêm vào cuối lệnh: `-Port 8600` (đổi cổng), `-NoBrowser` (không mở trình duyệt), `-Reinstall` (cài lại thư viện).

### Đưa lên bản dùng thử và bản chính thức

Mọi ứng dụng đi một đường duy nhất: **máy người làm → `dev` (bản dùng thử) → `prod` (bản chính thức)**.

1. Làm và chạy thử trên máy, ở nhánh riêng của chức năng.
2. Dán [prompt 4](docs/prompt/04-sync-to-server.md): AI đưa link. Bấm *Create pull request*, đợi dấu kiểm tra xanh rồi tự
   bấm *Merge pull request*. Bản dùng thử tự cập nhật.
3. Mọi người dùng thử.
4. Dán [prompt 6](docs/prompt/06-release-to-prod.md): AI đưa link, bấm *Create pull request*. Người phụ trách khung sườn đọc
   và gộp. Bản chính thức tự cập nhật.

Không cần gắn tag, không cần chạy lệnh nào trên máy chủ.
Bản dùng thử và bản chính thức có hai cơ sở dữ liệu riêng: dữ liệu nhập và quyền cấp ở bản dùng thử phải nhập và cấp lại ở
bản chính thức. Chi tiết: [docs/prompt/README.md](docs/prompt/README.md), mục "Các nhánh".

## 2. Thêm một chức năng mới (ra lệnh cho AI, 3 lượt)

Làm theo hướng dẫn trong [docs/prompt/README.md](docs/prompt/README.md). AI **không được phép viết code** cho đến
lượt 3, nên cứ trao đổi nghiệp vụ thoải mái ở hai lượt đầu. Xem app làm được những gì:
[docs/capabilities.md](docs/capabilities.md).

0. Dán **Prompt 0.5** ([docs/prompt/00-discovery.md](docs/prompt/00-discovery.md)): AI giới thiệu app làm được gì rồi
   hỏi - đáp với bạn về công việc hiện tại và mong muốn, cuối cùng tóm tắt lại để bạn xác nhận là hiểu đúng.
1. Cho AI học nghiệp vụ (giải thích, dán nội dung, đính kèm file mẫu), rồi dán **Prompt 1**
   ([docs/prompt/01-business-analysis.md](docs/prompt/01-business-analysis.md)): AI hỏi lại những chỗ chưa rõ
   (chỉ về cách ứng dụng hoạt động), viết tài liệu nghiệp vụ `docs/business/<ten_chuc_nang>.md` bằng tiếng Việt
   và chờ bạn chốt.
2. Dán **Prompt 2**
   ([docs/prompt/02-implement-feature.md](docs/prompt/02-implement-feature.md)): AI hỏi **một lượt** về cách bạn muốn
   dùng giao diện (bảng như Excel chỉ xem hay sửa trực tiếp, bộ lọc, số liệu tổng hợp...; gõ "ok" để dùng đề xuất).
   Sau đó AI tự lập kế hoạch, chia việc cho các AI phụ (backend / giao diện), chạy kiểm tra mà không hỏi gì thêm, rồi
   hướng dẫn bạn cách dùng.
3. Chạy lại `run.ps1` → ứng dụng mới xuất hiện ở Trang chủ; bấm vào thì menu bên trái hiện các màn hình của nó.

Chức năng mẫu **"Nhập sản phẩm từ Excel (mẫu)"** cho thấy một chức năng hoàn chỉnh
(tài liệu: `docs/business/sample_product_import.md`).

## 3. Khi có lỗi

Dán toàn bộ [docs/prompt/03-fix-error.md](docs/prompt/03-fix-error.md) vào chat, kèm mô tả lỗi (bấm gì, màn hình hiện gì)
hoặc ảnh chụp màn hình. AI sẽ tự đọc file log `logs/app.log`, tìm nguyên nhân, sửa trong phạm vi chức năng đó, chạy lại
toàn bộ kiểm tra rồi báo lại bằng tiếng Việt.

Lưu code lên GitHub và gửi lên bản dùng thử: dán
[docs/prompt/04-sync-to-server.md](docs/prompt/04-sync-to-server.md). Đưa bản dùng thử lên bản chính thức: dán
[docs/prompt/06-release-to-prod.md](docs/prompt/06-release-to-prod.md). Muốn thêm vào
một chức năng đã xong: dán [docs/prompt/05-extend-feature.md](docs/prompt/05-extend-feature.md) - AI đọc chức năng cũ
rồi hỏi bạn muốn thêm gì. Danh sách đầy đủ: [docs/prompt/README.md](docs/prompt/README.md).

Muốn tự kiểm tra xem app có khoẻ không: `.venv\Scripts\python.exe scripts\doctor.py` — lệnh này chạy toàn bộ kiểm
tra, nạp thử mọi chức năng và khởi động app; kết quả cuối phải là `APP IS HEALTHY`.

## 4. Cấu trúc thư mục (tóm tắt)

```
backend/            Xử lý nghiệp vụ (Python thuần)
  core/             Khung chung: lớp cơ sở, cấu hình, log  (không sửa)
  shared/           Đọc/ghi Excel, Word, PDF dùng chung
  features/<tên>/   Mỗi chức năng: models, dto, business, builders, repositories, services, controllers
frontend/           Giao diện Streamlit
  core/             Khung giao diện: header, menu, panel, footer  (không sửa)
  home/             Trang chủ /home
  features/<tên>/   Các trang của từng chức năng
docs/               Quy tắc bắt buộc cho AI (rules/) + tài liệu nghiệp vụ (business/)
scripts/            new_feature.py (tạo chức năng), check.py (kiểm tra)
run.ps1             Chạy ứng dụng (PowerShell)
```

Tất cả chạy trong **một** ứng dụng Streamlit, không có server API riêng. Giao diện gọi nghiệp vụ qua một
"gateway" chung; mỗi chức năng chỉ lộ ra một tầng trên cùng (controller), bên dưới được đóng gói riêng.

Nếu cần hỗ trợ, hãy liên hệ qua: luongvudinhduy03@gmail.com