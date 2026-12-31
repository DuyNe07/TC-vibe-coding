# 02 - Backend Architecture

## Decisions
1. **All-in-one**: ONE Streamlit process. The backend is a Python package imported by the pages.
   No API server, no HTTP, no JSON between UI and backend. Do not add one.
2. **One gateway**: every page runs business actions through `backend.core.gateway.gateway`.
   It is the single, uniform calling mechanism (logs every call, and its `PermissionMiddleware` refuses a feature
   the logged-in user may not open; audit/caching are added there as middlewares without touching features).
3. **Each business is packaged**: a feature exposes ONE top layer - its controller - exported by the
   package root `backend/features/<key>/__init__.py`. Everything below it is internal to the feature.

```python
# frontend/features/leave_request/pages/submit_page.py
from backend.core.gateway import gateway
from backend.features.leave_request import LeaveRequestController  # the top layer only
from backend.features.leave_request.dto.submit_dto import SubmitLeaveRequest

leave = gateway.open(LeaveRequestController)
result = leave.submit(SubmitLeaveRequest(days=2, reason="Việc riêng"))  # typed result DTO
```

## Layers (top -> bottom), condensed per business

```
Page (frontend)
  │  gateway.open(XxxController).use_case(request_dto)
  ▼
Gateway (backend/core/gateway.py)          uniform mechanism: middlewares + log "<Controller>.<action> done in N ms"
  ▼
┌─ backend/features/<key>/ ──────────────────────────────────────────────────────────┐
│ 1. controllers/  XxxController       TOP layer, the only public entry of the business │
│        one method per use case:  return XxxService().handle(request)                 │
│ 2. services/     XxxService          one use case: orchestrates the layers below      │
│ 3. business/     rules BR-xx + decisions (pure)                                        │
│    builders/     conversions: file -> models, models -> DTO / Excel / Word             │
│    repositories/ load / save entities (table <developer>__<key>__<name>)              │
│ 4. models/       entities, value objects, enums                                        │
│    dto/          input / output of use cases (shared with the page)                    │
└────────────────────────────────────────────────────────────────────────────────────┘
```
A layer only calls the layers below it. Errors (`AppError`) bubble up; the gateway logs them and
`BasePage` shows the message to the user.

## Layer responsibilities

| Layer | Does | MUST NOT |
|---|---|---|
| `controllers/` | ONE class per feature; one method per use case, one line delegating to one service | Any other logic; be created by pages (use `gateway.open`) |
| `services/` | ONE use case: builder -> business -> repository -> builder; logs main steps | Call other services, contain business rules, touch the UI |
| `business/` | Business rules (BR-xx), decisions, calculations - pure functions of their inputs | Repositories, files, services, Streamlit |
| `builders/` | Conversions: uploaded file -> models, models -> response DTO, models -> files | Business decisions, repositories |
| `repositories/` | Save/load entities of one type, simple queries | Business rules |
| `models/` | Data shape, field constraints, self-contained properties (`total = qty * price`) | I/O, rules involving other objects |
| `dto/` | Input/output of use cases. May re-export model enums | Logic |

## Shared helpers (`backend/shared/`) - use them instead of the raw libraries
| Module | Gives you |
|---|---|
| `file_io` | `ExcelReader/ExcelWriter`, `WordReader/WordWriter/WordContent/WordTemplateRenderer`, `PdfTextReader` |
| `web` | `fetch_page(url)` -> `WebPage` (`.text()`, `.tables()`, `.links()`, `.find_texts(xpath)`), `fetch_file(url)` -> `(bytes, filename)`, `WebFetchError`. Public pages only (no login, no JavaScript); call it from `builders/` or `services/`, never from a page |
| `utils` | `strip_accents`, `normalize_key`, `parse_decimal` |

## Mail (`backend/core/mail/`) - the ONLY way to send e-mail
```python
from backend.core.mail import MailContent, MailMessage  # in a service (never in a page, a builder or business/)

content = MailContent().add_heading("Báo cáo sản xuất 03/12").add_paragraph("Kính gửi anh chị,").add_table(rows)
self.mailer.send(MailMessage(to=addresses, subject="Báo cáo sản xuất 03/12", content=content, attachments=[excel]))
```
- Two layers. Infrastructure `SmtpMailSender`: one mail -> the company mail server over SMTP (`APP_MAIL_HOST`,
  `APP_MAIL_PORT`, `APP_MAIL_SECURITY` in `.env`), checks recipients and sizes, and ends EVERY mail with the line
  "Email tự động từ app <link of the app>". Application `AppMailer` (= `self.mailer` of a service, already bound to the
  service's app): picks the mailbox and the app's link. Features use only `self.mailer`, `MailMessage`, `MailContent`,
  `SendAs`; never `smtplib`, never `SmtpMailSender`, never a mailbox or password of their own (no mail login form, no
  password field, no `.env` entry in a feature).
- **Which mailbox** (`self.mailer.send(message, send_as=SendAs.AUTO)`): `AUTO` (default) = the app's mailbox when an
  administrator saved one on `/admin`, tab "Email ứng dụng" (app on the server: it sends in its own name), otherwise
  the mailbox of the logged-in user, entered by themselves in "Email của tôi" in the sidebar (the report then
  goes out under their name). `SendAs.USER` / `SendAs.APP` force one when the business document says so. No mailbox
  -> `MailError` telling the user where to enter it: let it reach the page (or catch it for the feature's own wording).
- **Content:** `content` is a `str` (plain text) or a `MailContent` built from parts taken from the data:
  `add_heading`, `add_paragraph`, `add_table(rows)` (list of dicts; at most `MAIL_TABLE_MAX_ROWS` = 200 rows are
  written and the mail says how many were left out - attach the full data as Excel), `add_chart(rows, x=, y=,
  kind="bar" | "line", title=)` (a picture drawn on the server and shown inside the mail; `y` = one column or up to 6
  series; trimmed like the charts on screen), `add_image(png)`, `add_link(label, url)`. Never import matplotlib in a
  feature and never use the frontend chart components for a mail. Values
  are escaped; never write HTML by hand. Attachments are `FileDownloadDTO`s (the same objects a download button gets).
  The builder layer prepares `rows` / the content; the service sends.
- **Recipients** come from the feature: typed on the screen or kept in the feature's own table (a "Người nhận" screen).
  Limits: `APP_MAIL_MAX_RECIPIENTS` (100) per mail, `APP_MAIL_MAX_ATTACHMENT_MB` (20), optional
  `APP_MAIL_ALLOWED_DOMAINS` (only these recipient domains).
- **When:** a mail is sent inside a use case: one a user triggers (a button) or a `@scheduled` one (next section),
  never on page render. A use case that sends is not `@cached_query`. Log who it was sent to (count), not the body.
- **Tests** of a feature inject a fake: `AppMailer(key, sender=SmtpMailSender(fake_server))` is how `tests/core/
  test_mail.py` does it; a service takes `mailer: AppMailer | None = None` and uses `mailer or self.mailer`.
- Stored mailboxes (`core__mail_account`): passwords encrypted with the key of the installation
  (`APP_MAIL_SECRET_KEY`, else the generated file `data/mail.key`); an installation reads only the mailboxes saved on
  it, so a mailbox entered on a laptop is entered again on the trial server and on the official server.
  The table has its own migration chain
  `core_mail`: a later framework module never adds a revision to the `core` chain (it would stop every older checkout
  sharing the database).

## Scheduled jobs (`backend/core/jobs/`) - official server only
```python
from backend.core.base import EmptyRequest
from backend.core.jobs import scheduled


class DailyReportController(BaseController):
    @scheduled(at="17:30")                                   # every day; weekday="mon" / ("mon", "thu") = every week;
    def send_daily_report(self, request: EmptyRequest) -> SendReportResponse:   # day=1 = every month (31 = last day)
        """UC-07 Gửi báo cáo cuối ngày."""
        return SendDailyReportService().handle(request)
```
- A scheduled use case is an ordinary one (one controller method, one service, `EmptyRequest`, never
  `@cached_query`); a page may also call it from a button. Times are Việt Nam wall-clock times
  (`APP_JOBS_UTC_OFFSET_HOURS`, default 7). At most once a day: no hourly / every-N-minutes schedules. A wrong
  declaration fails when the app loads (`ConfigurationError`).
- **Only where `APP_JOBS_ENABLED=true`** (the official server alone): one clock thread per server process; its replicas
  share the database, so a run is taken with an INSERT on the primary key of `core__job_run` (`JobStore.claim`) and
  happens exactly once per job, runner and day. Builders' machines and the trial server never run jobs: to try one
  there, give the page a button that calls the same controller method.
- **A job is OFF until someone switches it on** (and a job switched on after today's time starts the next time):
  - app job (default): ONE run per slot with NO logged-in user (`self.current_user` is `None`). An administrator of the
    app switches it on at `/admin`, tab "Tác vụ tự động". Mail goes from the app's mailbox (`SendAs.AUTO`); recipients
    and what to check come from the feature's own tables.
  - `per_user=True`: one run per user who switched it on for THEMSELVES in "Lịch tự động của tôi" (sidebar), acting as
    that user: `self.current_user` is them and the gateway checks their rights. Its mail must leave under that
    person's name: pass `send_as=SendAs.USER` (their own mailbox) - the default `AUTO` would pick the app's mailbox
    as soon as an administrator saved one.
    `role="CODE"` (a role of the manifest) limits who may switch it on - e.g. the one person in charge of the app, whose
    weekly report then leaves under their own name. Nobody switches a job on for somebody else; a feature never runs
    code "as" a user it picked itself.
- **Failures:** a run that raises is recorded as failed (screens + `logs/app.log`) and NOT repeated - a second try
  could send the same mail twice; "Chạy ngay" runs it again by hand. A server that was down at the time runs the job
  later the same day; a missed day is not caught up. So a scheduled service must be safe to run late and should send
  its mail as its LAST step.
- A scheduled mail has no browser to take the app's address from: `APP_PUBLIC_URL` must be set on the official server.
- Tests: `Scheduler(jobs_of(XxxController)).tick(now)` with a chosen `now` (no sleeping, no thread) - see
  `tests/core/test_jobs.py`; a service is tested as any other.
- Tables `core__job_switch` / `core__job_run` have their own migration chain `core_jobs`.

## Allowed imports inside a feature (enforced by `tests/architecture/test_imports.py`)
`backend.core.*` and `backend.shared.*` are always allowed.

| From \ may import | models | dto | business | builders | repositories | services | constants | exceptions |
|---|---|---|---|---|---|---|---|---|
| models | ✔ | | | | | | | |
| constants | ✔ | | | | | | | |
| dto | ✔ | ✔ | | | | | | |
| business | ✔ | | ✔ | | | | ✔ | ✔ |
| builders | ✔ | ✔ | | ✔ | | | ✔ | ✔ |
| repositories | ✔ | | | | ✔ | | ✔ | ✔ |
| services | ✔ | ✔ | ✔ | ✔ | ✔ | ✘ | ✔ | ✔ |
| controllers | | ✔ | | | | ✔ | | |

Global rules:
- `backend/**` never imports `streamlit` or `frontend`.
- `backend/features/<A>` never imports `backend/features/<B>`.
- `backend/core` imports nothing from `shared` or `features`; `backend/shared` imports only `core`.
- Pages import only: `backend.core.*`, `backend.features.<same key>` (root = controller) and
  `backend.features.<same key>.dto.*`. Pages never write `XxxController()` - always `gateway.open(XxxController)`.

## Use case contract
- Input: one `BaseRequestDTO` subclass (`EmptyRequest` when there is no input).
- Output: one `BaseResponseDTO` subclass; lists are wrapped (`ItemListResponse(items=[...])`);
  generated files return `FileDownloadDTO`.
- Services receive dependencies with defaults so tests can inject them:
  `def __init__(self, repository: ItemRepository | None = None): self.repository = repository or ItemRepository()`

## Extending the calling mechanism (framework owners only)
```python
class AuditMiddleware(GatewayMiddleware):
    def handle(self, call, proceed):
        result = proceed(call)  # call.feature_key, call.name, call.request are available
        ...  # e.g. write an audit record
        return result


gateway.use(AuditMiddleware())  # registered once in the framework, never in a feature
```

## Errors
Raise, never return error codes.

| Situation | Raise |
|---|---|
| Bad input, wrong file type | `InvalidInputError` (automatic for DTO validation) |
| Business rule violated | `BusinessRuleViolation` (via `business.ensure_valid(...)` / `rule.check(...)`) |
| Record not found | `NotFoundError` (automatic in `repository.get_or_raise`) |
| Duplicate | `ConflictError` |
| File unreadable / wrong template | `FileProcessingError` or a subclass in `<feature>/exceptions.py` |
Any other exception is shown as an unexpected error with its traceback, and logged.

## Persistence
Default storage = the app database: `class ItemRepository(SqlRepository[Item]): pass` stores every `Item` as one
JSON document in table `<developer>__<feature_key>__item` (created automatically; `table_name = "..."` replaces `item`).
- THREE separate places, and nothing travels between them (rows entered and rights granted in one are entered / granted
  again in the next):
  - **a builder's machine: its own SQLite file `data/app.db`, always.** It starts empty and is seen by nobody else;
  - the **trial database** (PostgreSQL): only the trial server (`dev`);
  - the **official database** (PostgreSQL): only the official server (`prod`).
- **No machine other than the two servers connects to their databases.** A local run with unmerged code would migrate
  the shared data to a version `dev` does not know, and stop the trial server for everybody. `backend/core/db.py`
  enforces it: only the image built by Jenkins has `APP_ON_SERVER=1` (`packaging/Dockerfile`); without it the
  `POSTGRES_*` of an old `.env` are ignored (a line in the log says so). Never set that variable on another machine, never
  write a script that connects to a server's database.
- To try a feature with real shared data: merge it into `dev` (Prompt 4), then use the trial server.
- Inside a database every developer and every feature live together: each feature declares the GitHub username of
  its developer in `backend/features/<key>/__init__.py`: `DEVELOPER = "Xuan2894"` -> tables `xuan2894__<key>__...`
  (lower case, `-` -> `_`, at most 63 characters). Set by `scripts/new_feature.py --developer`; checked by
  `tests/architecture/test_structure.py`. Never change it once data exists (the tables would start empty).
- On the servers the database is given by `POSTGRES_IP/PORT/DB/USER/PASSWORD` or `APP_DATABASE_URL`, set by the framework
  owner outside this repository. Code must work on both SQLite and PostgreSQL. Tests always get a throw-away SQLite database (`conftest.py`).
- `backend/core/db.py` runs SQLAlchemy 2 **async** (asyncpg / aiosqlite) on one background event loop; repositories
  keep a plain sync API (`get`, `list_all`, `find`, `add`, `update`, `save`, `save_many`, `delete`, `clear`), so
  services stay synchronous. Features never import `sqlalchemy` or `backend.core.db` directly.
- **RAM cache (automatic).** A repository keeps its whole table in RAM after the first read; this process's writes
  clear it at once, other processes' writes show after `APP_DB_CACHE_SECONDS` (default 30). Entities read are
  shared: change them with `entity.model_copy(update={...})` and save, never in place.
- **Several replicas.** Both servers run several processes on one database, and two users may be on two of them. Never
  keep business data in a module-level variable or in a file, and never assume that this process saw the latest write.
- **Soft delete (SUPREME-RULES.md).** Every entity carries `is_deleted`, `deleted_at`, `deleted_by` (`BaseEntity`,
  kept out of `model_dump()` so DTOs built with `**entity.model_dump()` are unaffected; stored in the JSON document).
  `delete(id)` / `clear()` only set the flag (who + when from `self.current_user`); every read (`get`, `list_all`,
  `find`, `find_one`, `find_by`, `exists`, `count`) skips flagged rows; `restore(id)` clears the flag;
  `list_deleted()` lists them (e.g. a "Thùng rác" screen). Features never hard-delete (no SQL, no repository
  internals: `tests/architecture/test_data_safety.py`). In a migration, `update_documents(... -> None)` flags too.
- **Two people, one row.** Both servers run several replicas: a lock in RAM, or "largest number read + 1", is not
  enough. The framework does the work, a feature only declares it (all from `backend.core.base`):
  - Saving is refused (`StaleDataError`, message in Vietnamese) when the stored row is no longer the one that was read.
    Never catch it to save again.
  - A service that takes the next number, or checks other rows before it writes, names those repositories:
    `exclusive = (OrderRepository,)`. One run at a time over all replicas, on fresh data. Override `writes(request)` when
    some requests only preview; call `self.end_exclusive()` before a mail is sent. For a part of a service:
    `with exclusive_on(OrderRepository): ...`. First rows of an empty table: `self.seed_once(lambda: [...])`.
  - A form that shows stored values: the response carries `data_stamp=stamp_of([row])`, the save request brings it back,
    and the service calls `ensure_unchanged(request.data_stamp, [stored])` before it writes. The page side:
    rules 04, rule 10.
- **Lookups by value:** `repository.find_by(code="A01")` (several fields = AND) answers from an index built once per
  loaded table (dropped on any write) - use it instead of `find(lambda ...)` inside loops over big tables.
- **Volume guards (`get_settings()`, `.env`):** a table read with more than `APP_DB_WARN_ROWS` (200 000) rows logs a
  WARNING; `ExcelReader(max_rows=...)` refuses sheets over `APP_EXCEL_MAX_ROWS` (200 000) with a clear error.
- **Read-only use cases:** decorate the controller method with `@cached_query` (from `backend.core.base`). The gateway
  keeps the result in RAM (LRU, 256 results) until any data is written, so page reruns do not recompute lists, price
  tables or generated files. Never on a use case that writes, reads an uploaded file, or depends on the current user.
- `JsonFileRepository` (files in `data/<key>/`) remains for file-shaped data only; on the servers such files do not
  survive an update. `InMemoryRepository` for tests.
- **Migrations (Alembic, `backend/core/migrate.py`).** `python scripts/migrate.py` applies pending revisions (run.ps1
  and the Docker image run it before the app; `scripts/doctor.py` fails while some are pending). Each feature has its
  own chain in `backend/features/<key>/migrations/` with its own version table, so the features never
  see each other. Create a revision with `python scripts/migrate.py new <key> "what changes"` and fill `upgrade()` /
  `downgrade()` with `backend.core.migration_ops` (`feature_table`, `create_document_table`, `update_documents`,
  `rename_table`, `drop_table`); never import the feature's models in a revision.
  A revision is REQUIRED when stored data must change: a field renamed / removed / made required, a value format
  changed, a table no longer used. Until the schema is frozen ("chốt"), `APP_DB_AUTO_CREATE=true` (default) also
  creates new tables on first use; after "chốt" it is set to false and every new table needs a revision too
  (`create_document_table(ops.feature_table(key, "item"))`).
- **Migrations and releases.** On both servers the pending revisions run automatically BEFORE the app is replaced; when
  one fails, the old version keeps running.
  - During the update the old version still works on the migrated data, so after every revision the running version must
    still be able to read AND write: first add the new field with a default, remove the old field in a later release. A
    rename is the same: add the new field and copy the values now, remove the old one in a later release.
  - Never edit, renumber or delete a revision that is already in `dev`: write a new one.
  - `run.ps1` applies the revisions of your branch to `data/app.db` of your machine only. The trial database gets a
    revision when it is merged into `dev`, the official one when `dev` is merged into `prod`.
  - A revision that is not in `dev` yet takes the next free number of `dev`: when somebody else merged that number first,
    renumber yours (file name, `revision`, `down_revision`) after the rebase.
  - `Can't locate revision` on your machine = `data/app.db` was migrated by another branch: set the file aside
    (`docs/prompt/03-fix-error.md`, Step 3D).
  - The automatic checks migrate an EMPTY database only: problems caused by rows that already exist must be found on
    the trial server, before the release to `prod`.

## Users and permissions (framework: `backend/core/access.py`, `backend/core/current_user.py`)
- Login is required for every page. Built-in administrator: `u-admin` (first password `u-admin`).
- Master account `u-master` (above every administrator; created at start when `APP_MASTER_PASSWORD` is set in
  `.env`, first password = that value): opens everything, and is the ONLY account that creates, changes, deletes or
  promotes administrators and ticks their apps. Once a master exists, an administrator opens and manages only the apps
  the master ticked for them (`CurrentUser.admin_scoped`); without a master, administrators open everything.
  A login survives page reloads (F5): cookie `tc_session` -> table `core__session`, `APP_SESSION_HOURS` (default 12);
  logout or deactivating the user ends it.
- Apps are registered in `backend/app_registry.py` (rules 04, App registry): the gateway refuses every call of an
  unregistered app's controller.
- Rights are given **per app** (= feature). Permission keys: `"<feature_key>"` = the whole app (also its future pages),
  `"<feature_key>/<page_slug>"` = one page (landing page without slug: `"<feature_key>/main"`). A user's rights =
  personal keys + keys of all their groups (union). `AccessManager.set_rights_in_app(app_key, users, groups)` replaces
  the rights in ONE app of the given user / group ids and keeps their rights in other apps.
- **Public and private apps:** administrators set each app on `/admin`. Private (default) = only the people and groups
  ticked. Public = the chosen pages open for every account, also accounts created later
  (`set_rights_in_app(..., everyone={page keys})`, stored in one reserved group row; never a whole app or a role). It
  lets people OPEN the page; managing an app (rights, mailbox, jobs) asks `CurrentUser.can_manage_feature`,
  and inside a gateway call an administrator who does not manage the app has `is_admin = False`.
- Enforcement is automatic: the router registers only the pages the user may open (menu, Home and URLs), and the
  gateway refuses any controller call of a feature the user has no key on. Features write NO permission code.
- Administrators grant rights on the page "Người dùng & phân quyền", opened by typing the URL `/admin` (it is not in
  the menu; non-admins get no such page): pick an app, tick the screens per user / group in one grid, save.
  Accounts and groups (members) are managed in the other two tabs.
- The logged-in user is also known inside a dialog or fragment (`@st.dialog`, `@st.fragment`), which reruns alone:
  the UI keeps the `CurrentUser` of the last full run in the browser session and the backend reads it when the run
  set none (`set_session_user_source`, `frontend/core/auth.py`). A feature does nothing for this.
- `self.current_user` (services and pages) is the logged-in `CurrentUser` (`None` in tests): use it to record
  "who did it", never to re-implement access checks. Finer rules (e.g. "Sales only edits its own requests") are
  business rules BR-xx in `business/`, written in the business document.
- **Sign-up:** the login screen has a tab "Đăng ký" (full name, employee code, company e-mail of which only the part
  before the fixed `@...` is typed, password; that part is the user name). `sign_up()` (`backend/core/profile/sign_up.py`) makes an ordinary account that opens what
  `/admin` opened for everyone. Allowed domains: `APP_SIGNUP_EMAIL_DOMAINS` (empty = no sign-up). The address is not
  proven by a mail. A code the employee directory lists under another name is refused.
  A new account lands in the app whose manifest says `start_here=True`. A user name an administrator deleted or renamed
  cannot be signed up again (mailboxes, sessions and app data are kept under the name).
- **Who is this account in the company:** `EmployeeProfileManager().own()` (`backend.core.profile`) gives the employee code
  + e-mail of the logged-in user (`None` = not entered yet). Users enter it once (`save_own`) and may correct it only
  while it is unverified (`save_own(correct=True)`); afterwards administrators change it on `/admin`; one code
  belongs to one account. Table `core__employee_profile`, its own migration chain `core_profile`. Never store employee
  codes of accounts inside a feature.
- **Employee directory (shared by every app):** `backend.core.people`, table `core__employee`: code, name, unit. An app
  that loads an HR file publishes the people in it: `EmployeeDirectory().publish(Employee(...) ...)`; an older file never
  replaces a newer one. `current_employee()` (`backend.core.profile`) gives the logged-in user as an `Employee`, or
  `None` while the account is not identified: code verified, or listed in the directory under the name of the account.
  It is worked out on every read, so a new HR file identifies waiting accounts at once. `/admin`, tab "Nhân sự", shows
  who has an account and which accounts do not match. The identity is what the user typed at sign-up: use it to show
  people their own things, NEVER to grant a role or open somebody else's data because of the unit.
- **Roles inside an app.** When the business document gives actors different rights inside one app ("only Phòng SO
  edits master data", "Xưởng S1 only changes S1 data"), declare the actors as roles in the manifest:
  `roles=(("SO", "Phòng SO"), ("XS1", "Xưởng S1"), ...)`. The administrator ticks them per user / group on `/admin`
  (key `"<key>/@<CODE>"`). The business rule reads `self.current_user.roles_in("<key>")` (a set of codes); a `None`
  user is system code / tests (allowed); administrators get no role automatically, the rule decides (usually "admin =
  every role").
- **Rows shared inside a group** ("a team sees each other's rows, only the creator edits"): store `owner_username`
  and `group_id` (the id, never the group name) on each row. See: `row.group_id in self.current_user.group_ids or
  row.owner_username == username`; edit / delete: `row.owner_username == username` - checked in the service (or a
  BR-xx rule), not only by hiding buttons. Read with `repo.find_by(group_id=g)` per group (indexed), not `find(lambda)`
  over the whole table. Such a read depends on the user: never `@cached_query`. `group_ids` counts every live group
  of the user on `/admin`; when only groups with rights in this app should count, the business document says so.
  NEVER build a login, an access code, a "who are you" picker or a user list inside a feature: who acted
  is `self.current_user` (record `username` + `display_name`).
