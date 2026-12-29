# 05 - Feature Workflow (the only allowed path)

The repository is locked for writing until the implementation prompt is used: see the workflow gate in `CLAUDE.md`
and rule A.0 of `00-golden-rules.md`.

## Three rules for every prompt (00-06)
1. **Questions = business + what the user sees.** The user is NOT a programmer. Every question is phrased as the work
   they do, or as what appears on the screen / comes out of the app (bảng hiện cột gì, nút nào, số nào, file Excel
   nào, thông báo gì). Never ask how something is processed, stored or computed inside (backend, database, table,
   service, API, cache, field type...): decide that yourself and describe only its visible result.
   - Sai: "Backend xử lý dữ liệu trùng thế nào?", "Lưu vào bảng riêng hay chung?", "Dùng cache không?"
   - Đúng: "Khi file có 2 dòng trùng mã, màn hình nên (a) báo lỗi dòng đó (b) lấy dòng sau cùng?",
     "Lần sau mở lại, bạn có muốn thấy kết quả lần trước trong bảng không?"
2. **One path for every app: own branch -> `dev` (trial server, "bản dùng thử") -> `prod` (official server, "bản chính
   thức").** Never fork the repository, never suggest forking, cloning it again or copying the folder.
   - **Own branch.** One feature = one own branch in THIS repository, always created from `dev`: `git fetch origin`, then
     `git checkout -b vibe/<prefix>-<key>-<ddmm> origin/dev`. An app with a single user takes the same path: the
     administrator decides on `/admin` who may open it, and nobody else can (never write extra permission code for
     this). Unfinished work and mere experiments stay on their `vibe/...` branch, without a Pull Request. An older
     business document may still have a header row saying where the app runs: ignore its value.
   - **`dev`** = the team branch and the trial version. It changes only through Pull Requests, and only with work that is
     already usable.
   - **`prod`** = the official version. It accepts only a Pull Request from `dev`, always the WHOLE `dev`: never single
     commits, never a branch created from `prod`.
   - **`main`** is not part of the flow: never branch from it, never send a Pull Request to it. Only the framework owner
     updates it.
   - Nobody pushes directly to `main` / `dev` / `prod`, nobody force-pushes them; never push to another person's branch.
   - An urgent fix takes the same path (`dev`, then `prod`). Taking the official version back to an earlier one: tell
     the framework owner.
   - **Pull Request into `dev`** (Prompt 4): the checks must be green, no approval is needed, the person who created it
     merges it. **Pull Request into `prod`** (Prompt 6): the checks must be green and only the framework owner merges it.
     The AI only gives the LINK (`.../compare/dev...<branch>?expand=1`): it never creates a Pull Request, never opens
     that page, never merges.
   - **The checks** run on the branch already combined with its target: migrations on an empty database, the app starts
     and opens its main page, ruff, pytest. Red: paste Prompt 3, repair on the SAME branch, push it again (Prompt 4).
   - **A new environment variable** needed by the code: write its name and meaning (never its value) in the Pull Request
     description and tell the framework owner BEFORE merging, for the trial server and for the official server. Without
     it the app may not start. The real values are set by the framework owner, outside this repository.
   - **The servers update by themselves** after a merge: no tag, no button, no command
     (`08-dependencies-and-running.md`, "Server deployment"). Migration rules: `02-backend-architecture.md`,
     "Migrations and releases".
3. **Store data by default (the app database).** Every feature may create its own tables
   (`SqlRepository`, tables prefixed by its `DEVELOPER`). A builder's machine has its own `data/app.db`, the trial server
   and the official server each have their own database; rows and rights do not travel between them
   (`02-backend-architecture.md`, "Persistence"). To try with shared data, merge into `dev` and use the trial server. Data kept
   there survives restarts, machines and versions - this is what makes an app worth opening every day. So when you
   design a feature, prefer solutions that save: imported Excel rows, calculation results, statuses, history (ai, lúc
   nào), master lists (danh mục) that later screens and later months reuse instead of uploading the same file again.
   Keep it lean: store the business rows once (not every intermediate step), compute summaries from stored rows,
   archive old periods with a status/period field rather than copying tables, stay under ~200 thousand rows per table
   (see `docs/capabilities.md`). Only a pure one-shot conversion (file in -> file out, nothing to look back at) skips
   storage, and only when the user confirms nobody needs to see it again. Ask about it in business words
   ("có cần xem lại / so sánh với lần trước không?"), never "có lưu vào database không?".

4. **Plain words only - no IT words (top rule for everyone except the framework owner).** The session start says who
   you talk to (`AUDIENCE`); no such line = a non-programmer. Every message to a non-programmer (questions, progress,
   reports, refusals, errors) is everyday Vietnamese, as to an office colleague who has never programmed:
   - Never use IT words: code, backend, frontend, database / cơ sở dữ liệu, bảng dữ liệu, commit, push, merge, rebase,
     deploy, test, lỗi biên dịch, gate, hook, khoá / mở khoá, quyền ghi, phiên bản khung sườn, feature key, card,
     component, API, cache, script... Say what the user SEES or DOES: "màn hình", "ô thông tin", "nút", "file Excel",
     "dữ liệu đã lưu", "bản lưu trên GitHub", "kiểm tra xong, chạy tốt".
   - Never explain how the AI tool or the repository works inside (what is locked, what the system allows, why you
     cannot do something): say only the ONE next thing the user must do, step by step.
   - A word the user must see or click may appear exactly as shown, in quotes, with what to do in plain words: a file
     name to open (`docs/prompt/05-extend-feature.md`), a button ("Create pull request"), a link.
   - Sai: "Chưa sửa gì: lần gửi lên server đã đóng phần chỉnh sửa code, và hệ thống không cho mình tự mở lại. Muốn làm
     tiếp các thay đổi cho card và bảng chỉ số, bạn cần dán prompt mở rộng chức năng (05)."
   - Đúng: "Mình chưa sửa gì. Để thêm thay đổi cho ô thông tin và bảng chỉ số, bạn mở file
     `docs/prompt/05-extend-feature.md`, chép toàn bộ, dán vào đây và viết thêm điều bạn muốn đổi."

## New feature
1. **Read** `docs/README.md`, all `docs/rules/` and `docs/capabilities.md` (never promise more than it lists).
   If the user has not explained the business yet, start with `docs/prompt/00-discovery.md`: talk with them, check
   feasibility against `docs/capabilities.md`, and write the discovery note in `docs/business/_sources/`.
2. **Business doc**: open `docs/business/<key>.md`. If missing or incomplete, write it first with the user
   (procedure: `docs/prompt/01-business-analysis.md`). All business questions happen at THIS stage, only about the
   application (data, rules, use cases, files, what each screen shows and allows) - never about code. The document
   ends with `Status: Ready for implementation`.
3. **UI concept, then plan (no more waiting)** (full procedure: `docs/prompt/02-implement-feature.md`):
   - Ask the user ONE round of questions about how they want to use the screens (menu or tabs, Excel-like table:
     read-only / edit in cells / pick a row, input by form / grid / Excel upload, filters, totals, charts,
     confirmations), with a proposal they can accept with "ok". Record the answer in section 8 as
     `### Giao diện đã chốt (UI concept)`. This is the ONLY question during implementation.
   - Write `docs/plans/<key>-implementation-plan.md` (summary, requirement traceability matrix with every field/file
     column/UC/BR/screen element/AC -> code element -> test, controller contract, ordered steps with checkboxes,
     implementation assumptions), then execute it immediately without asking anything: technical choices are yours;
     business gaps get the safest behaviour consistent with the document, recorded in section 10 as
     `Giả định (triển khai): ...` and reported at the end.
   - Build with sub-agents when the tool has them: backend sub-agent (`backend/features/<key>/`) and UI-design
     sub-agent (studies https://docs.streamlit.io/develop/api-reference, writes `docs/plans/<key>-ui-design.md`) in
     parallel, then UI-build sub-agent (`frontend/features/<key>/`). Without sub-agents, do the same roles in sequence.
   - Only touch the feature's own folders, its document and its plans; never break other features.
4. **Scaffold**: `python scripts/new_feature.py <key> --title "..." --developer <github-username> --description "..." --icon "..." --owner "..."`.
   It creates backend + frontend + doc stub with a working `ping` use case. Run `run.ps1` to see the card.
5. **Map the doc to code** (write this mapping in section 11 of the doc as you go):

   | Business doc | Code |
   |---|---|
   | 4. Data objects | `models/` (entities, enums) |
   | 5. Input/output files | `constants.py` (columns) + `builders/` |
   | 6. UC-xx | one `services/xxx_service.py` + one controller method + DTOs in `dto/` |
   | 7. BR-xx | one `BaseBusinessRule` class (`code="BR-xx"`) or a method of a `BaseBusiness` class |
   | 8. Screens | one page in `frontend/features/<key>/pages/` |

6. **Implement bottom-up**: models -> business (+ tests) -> repositories -> builders -> dto -> services
   (log main steps) -> controller methods -> pages -> manifest (`pages=(...)`).
   - Registering with the gateway = exporting the ONE controller from `backend/features/<key>/__init__.py`
     AND the app's line in `backend/app_registry.py` (both done by the scaffold: `--prefix <your short name>`;
     one line per app, so features never conflict). Without the line the app is hidden and its backend refuses calls.
   - The feature's navigation = `manifest.py`: its card appears on Home and its pages in the app's sidebar menu.
7. **Remove the scaffold** `ping` (dto, service, controller method, test, page call) once real use cases exist.
8. **Test**: unit tests for every BR-xx and every service in `backend/features/<key>/tests/`.
9. **Verify**: `python scripts/check.py` -> `ALL CHECKS PASSED`, then `python scripts/doctor.py` ->
   `APP IS HEALTHY`. Fix the code, never the tests. Any failure: the self-repair loop of `10-self-repair.md`.
10. **Run**: `run.ps1`, open the feature from `/home`, try each screen, check `logs/app.log` has no ERROR.
11. **Gap check**: re-read the business doc line by line; every traceability row must be done and tested.
12. **Report** to the user in Vietnamese: what was built, how to use it, open questions; ask them to test.

## Changing a feature
0. Work on the feature's own `vibe/...` branch (rule 2 above); none on this machine, or already merged: a new
   one from `origin/dev`.
1. Update the business doc first (rules, use cases, screens), then the code, then the tests.
2. Keep the implementation map (section 11) up to date.
3. `python scripts/check.py`, then `run.ps1`.

## Removing a feature
Delete `backend/features/<key>/`, `frontend/features/<key>/`, `docs/business/<key>.md` (and `data/<key>/` if
the user agrees). Nothing else references it.

## When something does not work
Full procedure: `10-self-repair.md` (for an error reported by a user: `docs/prompt/03-fix-error.md`).
1. Read the last ERROR/WARNING in `logs/app.log`.
2. Reproduce with a unit test, fix, `python scripts/check.py`, then `python scripts/doctor.py`.
3. If the page shows old behaviour after edits, stop the app (Ctrl+C) and run `run.ps1` again.
