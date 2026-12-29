# 08 - Dependencies and Running

## Running (users are not programmers: keep this working)
Open PowerShell in the project folder, then:
```
powershell -ExecutionPolicy Bypass -File .\run.ps1                        # normal run
powershell -ExecutionPolicy Bypass -File .\run.ps1 -Port 8600             # other port
powershell -ExecutionPolicy Bypass -File .\run.ps1 -NoBrowser             # do not open the browser
powershell -ExecutionPolicy Bypass -File .\run.ps1 -Reinstall             # force reinstalling packages
powershell -ExecutionPolicy Bypass -File .\run.ps1 -Watch                 # reload by itself when code changes
```
Without `-Watch` a code change needs a restart (Ctrl+C, run again): Streamlit's file watcher costs 2-3 seconds on the
first pages of a fresh server on Windows, so it is off by default (`.streamlit/config.toml`, `fileWatcherType`).
(`-ExecutionPolicy Bypass` is needed because Windows blocks unsigned scripts by default.)

`run.ps1` steps:
1. Check `.venv`; create it with Python 3.13 if missing (recreate it if it uses another Python version).
2. Install `requirements.txt` only when packages are missing or the file changed (hash stored in `.venv`).
3. Create `.env` from `.env.example` if missing, create `data/` and `logs/`, pick a free port.
4. Bring `data/app.db` (the database of this machine) up to date: `scripts/migrate.py` (Alembic revisions, docs/rules/02 "Migrations").
5. Start Streamlit (ONE process) and open `http://localhost:<port>/home` as soon as the server answers.
Stop with Ctrl+C.

Rules:
1. `run.ps1` is the ONLY launcher. Do not create other start scripts (.sh, .bat), Dockerfiles, Makefiles or servers.
2. Keep `run.ps1` ASCII-only (Windows PowerShell 5.1 reads scripts without BOM as ANSI) and compatible with
   PowerShell 5.1 (no `&&`, `??`, ternary).
3. If you change how the app starts, update `run.ps1` and verify it still opens `/home`.

## Dependencies
1. `requirements.txt` is the ONLY dependency file. Exact pins (`package==x.y.z`) + a comment saying why.
   Every pin must have a wheel for Python 3.13 (`.python-version`, `requires-python` in `pyproject.toml`); check with
   `python -m pip install --dry-run --only-binary=:all: --python-version 3.13 -r requirements.txt --target tmp`.
2. Before adding a library, check it is not already covered: Excel (pandas, openpyxl, xlrd), Word
   (python-docx, docxtpl), PDF (pypdf), public web pages (requests, lxml - via `backend/shared/web`), database
   (sqlalchemy async + asyncpg/aiosqlite - via `SqlRepository`),
   charts (plotly; matplotlib + seaborn via `pyplot_chart`), validation (pydantic), e-mail (stdlib `smtplib` +
   cryptography for the stored passwords - via `self.mailer`, `backend/core/mail`). What the app can do with them:
   `docs/capabilities.md`.
3. After adding one, run `run.ps1` again (it auto-installs) or `.venv/Scripts/python.exe -m pip install -r requirements.txt`.

## Server deployment (Jenkins)
- **Automatic.** Jenkins (`Jenkinsfile`) builds the image from `packaging/Dockerfile` (Python 3.13, `requirements.txt`;
  build context = repository root) and updates the trial server when `dev` changes, the official server when `prod`
  changes. Nobody sets a tag, starts a job in Jenkins or runs a command on a server.
- Both servers run on Kubernetes the same way: several replicas side by side (the number is set outside this repository
  and may change), each server on its own database. An update replaces the replicas one by one, so the app stays online;
  a user on a replaced replica only reloads the page.
- `data/` and `logs/` belong to ONE replica and are emptied by every update. Anything that must last or be seen by
  another user goes into the database.
- Migrations run before the app is replaced; when one fails, the old version keeps running (rules 02, "Migrations and
  releases").
- **Nobody, the AI included, deploys by hand.** The former build / deploy scripts, the docker compose file and the nginx
  configuration were removed: never bring them back, they would start a second official version on the same official
  database.
- What the app needs from the server it runs on (set outside this repository):
  - one user always reaches the same replica (a Streamlit session lives in the RAM of one replica), WebSocket passes
    through, uploads up to 200 MB are accepted (`maxUploadSize` in `.streamlit/config.toml`);
  - each replica is health-checked on `/_stcore/script-health-check` (port 8501): it runs `frontend/app.py` without a
    browser, so a replica whose app or database is broken is unhealthy, and the clock of the scheduled jobs starts even
    when nobody has opened the app yet;
  - `MIGRATE=0` on the replicas when a separate step already ran `scripts/migrate.py` (the image migrates at start by
    default); the same `APP_MAIL_SECRET_KEY` on every replica (without it each one creates its own `data/mail.key`).
- `packaging/Dockerfile` and `Jenkinsfile` are in use: never delete or rename them. `deployBranch: 'dev'` in
  `Jenkinsfile` is the branch of the trial server; that value is right.
- The settings of both servers are kept by the framework owner, outside this repository. New environment variable: name
  and meaning in the Pull Request description, and the framework owner told before merging (rules 05, rule 2).
- `.dockerignore` keeps `.env`, `.venv`, `data/`, `logs/` and `.git` out of the image. `run.ps1` stays the launcher on a
  builder's machine.

## Configuration
- `.env` (created from `.env.example`, git-ignored): `APP_NAME`, `APP_ENV`, `APP_LOG_LEVEL`, `APP_DATA_DIR`, `APP_PORT`.
  No database setting: a builder's machine always uses `data/app.db`. `POSTGRES_IP`, `POSTGRES_PORT`, `POSTGRES_DB`,
  `POSTGRES_USER`, `POSTGRES_PASSWORD` (or `APP_DATABASE_URL`) count only on the two servers, where the framework owner
  sets them; in a `.env` they are ignored, delete them. `APP_ON_SERVER=1` is set by `packaging/Dockerfile` alone (read
  from the environment, not from `.env`): never set it anywhere else. `APP_SESSION_HOURS` (default 12) = how long a login
  survives page reloads. `APP_MASTER_PASSWORD` = first password of the master account `u-master` (created at start
  when set; never reset afterwards). Volume caps: `APP_DB_WARN_ROWS`, `APP_EXCEL_MAX_ROWS`, `APP_TABLE_MAX_ROWS`,
  `APP_SELECT_MAX_ROWS`, `APP_EDIT_MAX_ROWS`, `APP_CHART_MAX_POINTS`, `APP_CHART_MAX_CATEGORIES`
  (`backend/core/config.py`).
- Mail (`backend/core/mail`, rules 02 "Mail"): `APP_MAIL_HOST` (empty = sending is refused with a clear message),
  `APP_MAIL_PORT` (587), `APP_MAIL_SECURITY` (`starttls` / `ssl` / `none`), `APP_MAIL_VERIFY_CERTIFICATE` (false only
  for an internal server with a self-signed certificate), `APP_MAIL_TIMEOUT_SECONDS`, `APP_MAIL_MAX_RECIPIENTS`,
  `APP_MAIL_MAX_ATTACHMENT_MB`, `APP_MAIL_ALLOWED_DOMAINS`, `APP_MAIL_SECRET_KEY` (encrypts stored mailbox passwords;
  empty = key file `data/mail.key`, never committed, never deleted), `APP_PUBLIC_URL` (address in the link at the end
  of every mail; empty = the address in the sender's browser). Mailbox passwords are never in `.env`: users and
  administrators enter them in the app.
- Scheduled jobs (`backend/core/jobs`, rules 02 "Scheduled jobs"): `APP_JOBS_ENABLED` (default false; true ONLY on
  the official server - never in a `.env` given to builders, never on the trial server), `APP_JOBS_UTC_OFFSET_HOURS` (7), `APP_JOBS_POLL_SECONDS` (30). With jobs on,
  `APP_PUBLIC_URL` is required for scheduled mails.
- Read settings with `get_settings()` (`backend/core/config.py`). New settings go there with a default.
- Streamlit options: `.streamlit/config.toml`.

## Runtime folders (git-ignored)
- `data/<feature_key>/` - files written by features (`data/app.db` = the database of this machine).
  On the two servers these files are temporary and private to one replica.
- `logs/app.log` - application log (see 09).
