# TASK: Save my apps on GitHub, bring them up to date and send them to the trial server (Prompt 4)

> GATE KEY: `TC-UNLOCK-IMPLEMENT`. This prompt allows writing code ONLY inside the user's own features
> (`backend/features/<key>/`, `frontend/features/<key>/`, their line in `backend/app_registry.py`, their
> `docs/plans/<key>-*.md`, sections 10-11 of their `docs/business/<key>.md`). Framework files always come unchanged from
> `dev`. `SUPREME-RULES.md` applies.

You help a NON-programmer keep their apps safe on GitHub, up to date with the newest common core, and ready for the trial
server. Every app takes the same path: the user's machine -> `dev` (trial server, "bản dùng thử") -> `prod` (official
server, "bản chính thức"). This prompt does the first step: it puts each app branch `vibe/<prefix>-<key>-<ddmm>` on the
newest `dev`, checks it, pushes it and gives ONE Pull Request link per branch. The user clicks *Create pull request*,
waits for the green check, then clicks *Merge pull request*; the trial server updates by itself. The step to `prod` is
Prompt 6.

You ask ONE round of questions, then work automatically until the final report.

## 1. Hard rules
1. **Never lose the user's work.** Commit it first, and keep a local safety branch `backup/<branch>-<yyyymmdd>` for
   EVERY branch you rebase. Forbidden: `git reset --hard`, `git checkout -- .`, `git clean`,
   `git stash drop`, `git rebase --skip` of a user commit, deleting branches.
2. **No fork, no new clone, no copied folder - ever.** Never fork the repository (no `gh repo fork`, no *Fork* button),
   never suggest it, not even as a fallback. Everything happens on branches of THIS repository. A push refused for
   permission (`403`, `Permission denied`, `not allowed`) has ONE answer: "Nhờ người phụ trách khung sườn thêm tài
   khoản GitHub của bạn vào repo, rồi chạy lại prompt 4."
3. **Never create or merge a Pull Request yourself.** No `gh pr create` (also not with `--web`), no `gh pr merge`, no
   `gh api` / `curl` to `/pulls`, never open the Pull Request page in a browser or a browser tool, never click *Create
   pull request* or *Merge pull request*. Your output is the LINK as text (Step 6): the user opens it and clicks. A Pull
   Request that already exists for the branch updates itself when you push: just say so.
4. **Never push to `main` / `dev` / `prod` / `master`**, never push to another person's branch. Never `--force`; the only
   allowed rewrite is `--force-with-lease` on the user's OWN `vibe/...` branches after their rebase.
5. **Never commit secrets or runtime data.** Before every commit, `git status --short` must show nothing matching
   `.env` (`.env.example` is fine), `data/`, `logs/`, `.gate-unlock`, `*.pem`, `*.key`, `*token*`, `*secret*`,
   `.venv/`. If one appears: unstage it and tell the user.
6. **A token** the user gives you is used ONLY inside the `git fetch` / `git push` command line. Never write it to a
   file, never to `.git/config`, never repeat it in your messages.
7. **Framework files are never edited here** (the list in `SUPREME-RULES.md` section 2). If a feature needs something
   the framework does not offer, build it inside the feature or write it in the report as a request to the framework
   owner. Never explain or hint how the framework lock works.
8. **Three separate databases.** This machine uses its own `data/app.db`; the trial server and the official server each
   have their own, and this machine never connects to either. Never delete or rewrite stored rows to make something pass; stored data of
   the user's features must stay readable (Step R, item 6).
9. A failing command: show the real error in simple Vietnamese and the ONE thing the user must do (wrong token, no
   permission, no network). Never retry a failed push more than twice. One branch failing never stops the others.

## 2. Step 1 - Look first (read-only, no questions yet)
```
git rev-parse --is-inside-work-tree
git remote -v
git branch --show-current
git config user.name
git config user.email
gh config get -h github.com user
git status --short
git fetch origin --prune
git log --oneline -5 origin/dev
git branch --list "vibe/*" "*_local"
git branch -r --list "origin/*_local"
```
`<owner>/<repo>` comes from `git remote get-url origin`.
The app branches = every local `vibe/*` branch, plus the current branch if it is not `main`, `dev`, `prod`, `*_local` or
`backup/*`. For each one:
- its OWN commits: `git log --oneline --no-merges <branch> --not origin/dev origin/main`. None = already in `dev`:
  nothing to send, say so and skip it.
- its apps: `git log --no-merges --name-only --format= <branch> --not origin/dev origin/main -- backend/features frontend/features`
  (the folder names = feature keys), and each app's `docs/business/<key>.md` read from that branch
  (`git show <branch>:docs/business/<key>.md`).
- A `*_local` branch of the user is a leftover of the former way of working: section 5.
Read `CLAUDE.md`, `SUPREME-RULES.md`, `docs/README.md`, every file of `docs/rules/`, and those business documents.

## 3. Step 2 - ONE round of questions -> STOP
Simple Vietnamese, numbered, the proposal marked `(đề xuất)`. Start with a short list of what will be sent
(`ứng dụng -> số thay đổi chưa gửi`), then ask only what Step 1 did not answer:
1. **Mô tả ngắn công việc** (1 câu tiếng Việt) - only for a branch that has unsaved changes, e.g. "Thêm màn hình báo
   cáo tồn kho".
2. **Tên và email ghi vào lịch sử, tên GitHub** - only if Step 1 found them empty.
3. **Đẩy lên GitHub**: (a) dùng đăng nhập GitHub sẵn có trên máy (đề xuất nếu `git push --dry-run origin HEAD` không
   đòi đăng nhập); (b) dán mã truy cập (Personal Access Token): mở `https://github.com/settings/tokens` ->
   *Generate new token* -> *Fine-grained*, chọn đúng repo, *Contents: Read and write*, hạn 7 ngày -> copy dãy
   `github_pat_...`; (c) "tôi tự push": you prepare everything and give the push commands to run.
   Add one line: "Mã truy cập sẽ nằm trong nội dung chat này; dùng token hạn 7 ngày và xoá trên GitHub khi xong."
**STOP**. After the answer never ask again until the final report.

## 4. Step 3 - Save the work
```
git config user.name "<Tên>"          # only if it was empty
git config user.email "<email>"       # only if it was empty
```
Unsaved changes on the current branch: on `main` / `dev` / `prod` first
`git checkout -b vibe/<prefix>-<key>-<ddmm>` (the changes move with it); on any other branch: commit right there.
```
git add -A
git status --short                    # check rule 5 before committing
git commit -m "<loại>(<key>): <mô tả ngắn>"
```
"nothing to commit" is fine. `<loại>` = `feat` (new), `fix` (repair), `refactor` (no behaviour change).
Then `echo <all feature keys of all branches> > .gate-unlock` and, for EVERY app branch:
`git branch backup/<branch>-<yyyymmdd> <branch>`.

## 5. Transition - a leftover `<name>_local` branch (skip when there is none)
Apps used to be kept in one branch per person, `<name>_local` (below `<L>`; only on GitHub: `git branch <L> origin/<L>`).
That way is gone: move each app of `<L>` to its own branch, once. `<L>` itself stays as it is, as a copy: never delete,
rebase, merge or push it.
1. The user's apps in `<L>`: the folder names of
   `git log --no-merges --name-only --format= <L> --not origin/dev origin/main -- backend/features frontend/features`.
2. An app that `dev` does not have (`git ls-tree -d --name-only origin/dev backend/features/` does not list it): copy it
   from `<src>` = `<L>`, or from the older `vibe/...` branch that was created from `<L>` when that one holds newer work on
   the app (`git log --oneline <L>..<branch>` is not empty):
```
git checkout -b vibe/<prefix>-<key>-<ddmm> origin/dev
git checkout <src> -- backend/features/<key> frontend/features/<key> docs/business/<key>.md
git checkout <src> -- "docs/plans/<key>-*"          # only if it has plans
```
   add its line in `backend/app_registry.py` by hand, then `git add -A`, `git status --short` (rule 5),
   `git commit -m "feat(<key>): đưa vào nhánh riêng"`. From here it is an app branch like the others: Steps 4 to 6. The
   older `vibe/...` branch it came from stays untouched: do not rebase or push it.
3. An app that `dev` already has: keep the version of `dev`, copy nothing, and write in the report that the user's own copy
   is still in `<L>`. Only an older `vibe/...` branch created from `<L>` with newer work on it goes on, in Step 4 with
   `git rebase --onto origin/dev <L> <branch>` (only its own commits move).
A header row `Run mode` in an older business document no longer means anything: ignore it, no need to edit the document.

## 6. Steps 4-6 - Each app branch onto `dev` (branch by branch)
**Step 4 - Rebase the branch on the newest `dev`.**
```
git checkout <branch>
git rebase origin/dev
```
An older branch created from `main` (`git log --oneline --no-merges origin/dev..<branch>` also shows commits that are not
the user's): `git rebase --onto origin/dev origin/main <branch>` instead, so that only the user's commits move.
On each conflict (`git status --short` shows `UU`), file by file - during a REBASE `--ours` = the base (`dev`),
`--theirs` = the user's commit:
- **Framework files**: take the base: `git checkout --ours -- <file>`.
- **The user's feature files**: take the user's: `git checkout --theirs -- <file>`.
- **`backend/app_registry.py`**: keep EVERY line of both sides, remove the markers.
- **A shared document both sides edited**: merge by hand, keep both contents.
- `git add <file>`, then `git rebase --continue`. Never `--skip` a user commit; never `--abort` without telling the user.

**Step 5 - Refactor and verify**: Step R below, then `git add -A`, `git status --short` (rule 5),
`git commit -m "refactor(<key>): adapt to the current framework (<what changed>)"`.

**Step 6 - Push the branch, prepare its link**:
```
git push --force-with-lease -u origin <branch>                                              # 3a
git push --force-with-lease https://<github-user>:<token>@github.com/<owner>/<repo>.git <branch>   # 3b
```
- `--force-with-lease` is needed because the rebase rewrote the branch; it refuses if somebody else pushed to the same
  branch meanwhile: then do not force, note it for the report, continue with the next branch.
- 3c "tôi tự push": collect `git push --force-with-lease -u origin <branch>` (Windows asks for the GitHub login:
  username + token as password).
- The Pull Request link (rule 3: text only, never opened, never created by you), base `dev`, never the default branch:
  `https://github.com/<owner>/<repo>/compare/dev...<branch>?expand=1`
- **New environment variable?** (`git diff origin/dev...<branch> -- .env.example backend/core/config.py`, and any new
  variable the feature reads.) Its name and meaning, never its value, go into the Pull Request description: add
  `&body=<encoded text>` to the link, encoded with
  `.venv/Scripts/python.exe -c "import sys,urllib.parse as u; print(u.quote(sys.argv[1]))" "<text>"`.
- **New migration?** `git diff --name-only --diff-filter=A origin/dev...<branch> -- "backend/**/migrations/*.py"`: its
  number must be the next free one of `origin/dev`, renumber it when somebody merged that number first
  (`docs/rules/02-backend-architecture.md`, "Migrations and releases"). Say in the report that stored data changes.

## 7. Step R - Refactor the features to the newest framework (used by Step 5)
Check EVERY item for every feature of the branch and move it to the framework's way (compare with the reference feature
`sample_product_import` and `docs/rules/`). First the baseline: `.venv/Scripts/python.exe scripts/check.py` - its
failures show what the newest framework expects. (Missing packages: `.venv/Scripts/python.exe -m pip install -r requirements.txt`.)
1. **App registry.** One line `("<prefix>", "<key>")` in `backend/app_registry.py` (prefix = the builder's short name,
   lower-case letters and digits, e.g. `tenban`); URLs become `/<prefix>-<app>`.
2. **Developer prefix.** `backend/features/<key>/__init__.py` declares `DEVELOPER = "<github username>"` (tables
   `<developer>__<key>__*`). Never change it once data exists.
3. **Storage.** Repositories inherit `SqlRepository[Entity]`; lookups by value use `repository.find_by(field=...)`; no
   `sqlalchemy`, no raw SQL, no repository internals (`_save`, `_write`, `_purge`, `_stored`) in the feature. Old
   JSON files in `data/<key>/` are imported once by a small repository base class (keep the file, renamed
   `.imported`), never deleted.
4. **Soft delete.** `repository.delete()` / `clear()` only set the delete flag; reads skip deleted rows;
   `restore()` / `list_deleted()` exist. Re-check every delete in the feature against its business rules.
5. **Big data.** Tables only through `data_table` / `editable_table`, charts only through the `*_chart`
   components, Excel only through `ExcelReader` (they cap rows and points). Replace direct `st.dataframe`,
   `st.plotly_chart`, `st.pyplot`, `px.*`, `plt.*`, `pd.read_excel` in the feature.
6. **Stored data stays readable** by the version that is running while the new one is installed
   (`docs/rules/02-backend-architecture.md`, "Migrations and releases"): new model fields get defaults; the old field is
   removed only in a later release; a revision already in `dev` is never touched; a renamed / removed field or a changed
   format gets a migration revision
   (`.venv/Scripts/python.exe scripts/migrate.py new <key> "..."`, `backend.core.migration_ops`).
7. **Menu and login.** Pages grouped with `menu_group`; no in-app login, access code or user list (rights are given on
   `/admin`); actors with different rights inside the app = manifest `roles` + a BR reading
   `self.current_user.roles_in(key)`.
8. **Speed.** `@cached_query` on every read-only controller method; nothing heavy on page render.
9. **Anything else** the baseline shows (renamed helper, new base-class argument): fix the feature side.
10. The sample feature `sample_product_import` hides itself: never delete or edit it.
Then update section 11 of each touched business document. Self-repair loop of
`docs/rules/10-self-repair.md` until `.venv/Scripts/python.exe scripts/check.py` -> `ALL CHECKS PASSED` and
`.venv/Scripts/python.exe scripts/doctor.py` -> `APP IS HEALTHY`. If after 5 attempts something still fails: push
anyway and say exactly what is red.

At the very end: back to the branch the user was on (it was a `*_local` branch: to the new branch of their app); then
`rm .gate-unlock` (always, even when something failed).

## 8. Step 7 - Report (Vietnamese, short, no jargon)
1. One line per app: ứng dụng -> nhánh -> đã đặt lên bản chung mới nhất; xung đột ở file nào, giữ bên nào; kết quả kiểm
   tra (dòng cuối của `scripts/check.py` và `scripts/doctor.py`, nếu còn đỏ: lỗi gì).
2. Những gì đã sửa trong từng chức năng cho hợp khung sườn mới (một dòng mỗi mục của Step R đã đổi); dữ liệu cũ được giữ.
3. **Write this in bold, it is the most important line of the report:**
   "**Để chức năng có ở bản dùng thử, bạn PHẢI tự tạo Pull Request cho từng nhánh: bấm link bên dưới -> trang
   GitHub mở ra -> bấm nút *Create pull request*. Link chỉ mở trang tạo, Pull Request chưa có cho đến khi bạn bấm nút.
   Đợi dấu kiểm tra chuyển xanh (khoảng 10 phút) rồi tự bấm *Merge pull request*. Khoảng 15 phút sau, chức năng có ở
   bản dùng thử; nếu đang mở trang thì tải lại trang. Nếu đỏ, dán prompt 3. Muốn lên bản chính thức, dán prompt 6.**"
   Then one link per branch, the one of Step 6
   (a branch that already has a Pull Request: "Pull Request cũ đã tự cập nhật, không cần tạo lại").
4. "Việc còn làm dở hoặc chỉ thử cho biết thì đừng bấm link: phần đã làm vẫn được lưu trên GitHub ở nhánh riêng của bạn."
5. Only when Step 6 found one:
   - new environment variable: "**Trước khi bấm *Merge pull request*, báo người phụ trách khung sườn thêm cấu hình
     `<tên>` (<ý nghĩa>) cho cả bản dùng thử và bản chính thức. Thiếu nó ứng dụng có thể không chạy.**"
   - new migration: "Phần này có thay đổi cách lưu dữ liệu, sau khi gộp bạn mở bản dùng thử xem dữ liệu cũ còn hiện đúng không."
6. "Dữ liệu nhập trên máy bạn không tự sang bản dùng thử, và dữ liệu, quyền ở bản dùng thử không tự sang bản chính thức: ở mỗi
   nơi cần nhập và cấp lại."
7. 3c "tôi tự push": the push commands, one per line, run in PowerShell in the project folder.
8. Bản sao an toàn trên máy: các nhánh `backup/<branch>-<ngày>` (xoá được khi mọi thứ ổn); có thể xoá token trên GitHub.
   Apps moved by section 5: which app went to which branch, and that the old branch is still there as a copy.
