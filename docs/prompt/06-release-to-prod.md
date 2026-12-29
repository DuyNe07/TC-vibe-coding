# TASK: Send what is on the trial server to the official server (Prompt 6)

> This prompt writes NO file and changes NO code: it only reads, then gives the user ONE link. `SUPREME-RULES.md`
> applies. Never create `.gate-unlock` here.

Everything goes one way: the user's machine -> `dev` (trial server) -> `prod` (official server). This prompt prepares
the last step: one Pull Request from `dev` to `prod`. The user creates it with one click; the framework owner reads and
merges it, and the official server updates by itself.

## 1. Hard rules
1. **Always the whole `dev`.** Never pick single commits, never another branch than `dev`, never a new branch.
2. **Never create or merge the Pull Request yourself**, never open its page. Your output is the link, as text.
3. Never push, commit, rebase, stash or switch branches. Only `git fetch` and commands that read.
4. The user is a non-programmer: plain everyday Vietnamese, no IT words (`docs/rules/05-feature-workflow.md` rule 4).
   Call `dev` "bản dùng thử" and `prod` "bản chính thức".

## 2. Step 1 - Look (no questions yet)
```
git remote get-url origin
git fetch origin --prune
git log --first-parent --format="%h | %an | %s | %b" origin/prod..origin/dev
git diff --name-only origin/prod...origin/dev
git diff --name-only --diff-filter=A origin/prod...origin/dev -- "backend/**/migrations/*.py" "backend/**/versions/*.py"
git diff origin/prod...origin/dev -- .env.example backend/core/config.py
curl.exe -s https://api.github.com/repos/<owner>/<repo>/commits/dev/status
```
- The first `git log` is empty: say "Bản chính thức đã giống bản dùng thử, chưa có gì mới để gửi." and stop.
- From the last command read the state of `continuous-integration/jenkins/branch`. `success` = the trial server runs the
  newest version. `pending` or missing: "Bản dùng thử đang được cập nhật, bạn đợi khoảng 15 phút rồi dán lại prompt
  này." and stop. `failure` / `error`: "Phiên bản mới nhất chưa lên được bản dùng thử (bản trước vẫn đang chạy) nên chưa
  gửi được, nhờ người phụ trách xem giúp." and stop. The command itself fails (no network): go on, and write "Chưa
  kiểm tra được trạng thái" in the description.
- Group the changes by app: the folder names under `backend/features/` and `frontend/features/`, with each app's title
  from `docs/business/<key>.md`. Anything outside those folders = "phần chung".
- New files from the migrations command = stored data changes shape. New settings in the `git diff` = the framework owner
  must add them on the official server BEFORE merging.

## 3. Step 2 - ONE question -> STOP
Show a short list: each app, who changed it, what changed (one line each, in business words). Then ask:
"Những thay đổi này sẽ lên bản chính thức **cùng một lúc**, gồm cả phần của đồng nghiệp. Mọi người đã dùng thử và thấy
chạy đúng chưa? (1) Rồi, gửi đi (2) Chưa". Answer 2: stop, nothing was sent.

## 4. Step 3 - Give the link
Title: `Release <yyyy-mm-dd>: <tên các ứng dụng>`. Description, at most 25 lines, Vietnamese:
```
## Thay đổi
- <ứng dụng>: <thay đổi> (<người làm>)

## Người phụ trách cần xem
- Dữ liệu đã lưu có đổi cấu trúc: Có (<ứng dụng>) / Không
- Cấu hình mới phải thêm TRƯỚC khi gộp: <tên biến, không ghi giá trị> / Không có
- Bản dùng thử: đang chạy tốt / Chưa kiểm tra được trạng thái
- Người xác nhận đã dùng thử: <tên>
```
Never write a password, a key or any setting's VALUE in it. Encode both texts for a link (this prints two lines):
```
.venv/Scripts/python.exe -c "import sys,urllib.parse as u; [print(u.quote(t)) for t in sys.argv[1:]]" "<title>" "<description>"
```
Then answer with this text, the link on its own line:
"**Bấm link dưới đây, trang GitHub mở ra, rồi bấm nút *Create pull request*. Xong là phần việc của bạn đã hết.** Người phụ
trách sẽ đọc và duyệt; khoảng 15 phút sau khi duyệt, bản chính thức có thay đổi mới.
**Dữ liệu đã nhập và quyền đã cấp ở bản dùng thử không tự sang bản chính thức:** khi có thay đổi mới, bạn nhập lại dữ liệu
cần dùng ở đó và nhờ quản trị viên cấp quyền ở trang `/admin` của bản chính thức.
Nếu trang hiện *View pull request* thì đã có người gửi trước rồi, bạn không cần làm gì thêm."

`https://github.com/<owner>/<repo>/compare/prod...dev?expand=1&title=<encoded title>&body=<encoded description>`
