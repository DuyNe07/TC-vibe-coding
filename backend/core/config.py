"""Typed application settings loaded from environment variables / .env (prefix ``APP_``)."""

import os
from functools import lru_cache
from pathlib import Path
from typing import ClassVar

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Global settings. Access them ONLY through ``get_settings()``."""

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", env_prefix="APP_", extra="ignore")

    name: ClassVar[str] = "TC AI App"  # the same everywhere: an APP_NAME left in some .env is ignored
    env: str = "local"
    log_level: str = "INFO"
    data_dir: Path = PROJECT_ROOT / "data"
    log_dir: Path = PROJECT_ROOT / "logs"

    # Built-in master account "u-master" (above every administrator): created at start-up when this is set, with this
    # first password (change it on /admin). Empty: no master, administrators open everything as before.
    master_password: str = ""
    # Sign-up on the login screen: only addresses of these domains ("congty.com.vn,abc.vn"). Empty = no sign-up, accounts
    # are created by administrators only.
    signup_email_domains: str = "thanhcong.com.vn"
    session_hours: int = 12  # a login survives page reloads (F5) for this long
    db_cache_seconds: int = 30  # RAM cache of tables / read-only use cases; changes by OTHER processes show after this
    # true until the schema is frozen ("chốt"): repositories create missing tables on first use.
    # false afterwards: only migrations (python scripts/migrate.py, backend/core/migrate.py) create or change tables.
    db_auto_create: bool = True

    # Volume guards (SUPREME-RULES.md): big data must never freeze the app or the browser.
    db_warn_rows: int = 200_000  # a table read with more rows logs a WARNING (it lives in RAM, filtered in Python)
    excel_max_rows: int = 200_000  # ExcelReader refuses bigger sheets with a clear message
    table_max_rows: int = 200_000  # data_table shows at most this many rows (the rest: filter or export)
    select_max_rows: int = 10_000  # data_table(selection=...) cannot be lazy: every row goes to the browser
    edit_max_rows: int = 5_000  # editable_table: bigger tables are shown read-only, rows returned unchanged
    chart_max_points: int = 5_000  # line / area / scatter charts are thinned to this many points per series
    chart_max_categories: int = 30  # bar / pie charts keep the biggest categories and group the rest as "Khác"

    # Mail (backend/core/mail): the company mail server (Outlook / Exchange, SMTP). Empty host = mail not configured.
    mail_host: str = ""  # e.g. smtp.office365.com (Microsoft 365) or the company's own Exchange server
    mail_port: int = 587
    mail_security: str = "starttls"  # "starttls" (port 587) | "ssl" (port 465) | "none" (internal relay, port 25)
    mail_verify_certificate: bool = True  # false only for an internal server with a self-signed certificate
    mail_timeout_seconds: int = 20
    mail_max_recipients: int = 100  # To + Cc + Bcc of ONE mail
    mail_max_attachment_mb: int = 20  # all attachments of ONE mail together
    mail_allowed_domains: str = ""  # "congty.com.vn,abc.vn" = only these recipient domains; empty = any address
    # Encrypts the mail passwords stored in the database. Empty: a key file data/mail.key is generated on this
    # installation (passwords saved on another installation must then be entered again here).
    mail_secret_key: str = ""
    # Address people open the app with (e.g. http://tc-apps.congty.vn), used for the link at the end of every mail.
    # Empty: the address in the browser of the user who triggers the mail.
    public_url: str = ""

    # Scheduled jobs (backend/core/jobs): use cases marked @scheduled run by themselves ONLY where this is true.
    # Set it on the official server alone: a builder's machine or the trial server with this on would run the jobs
    # (and send the mails) a second time.
    jobs_enabled: bool = False
    jobs_utc_offset_hours: float = 7  # the clock schedules are written in (7 = Việt Nam, no summer time)
    jobs_poll_seconds: int = 30  # how often the clock looks for a job that is due

    # Database (backend/core/db.py). On a server: APP_DATABASE_URL, else PostgreSQL from POSTGRES_*. Everywhere else
    # these are IGNORED: a builder's machine always keeps its data in its own SQLite file data/app.db.
    database_url: str = ""
    postgres_ip: str = Field("", validation_alias="POSTGRES_IP")
    postgres_port: int = Field(5432, validation_alias="POSTGRES_PORT")
    postgres_db: str = Field("", validation_alias="POSTGRES_DB")
    postgres_user: str = Field("", validation_alias="POSTGRES_USER")
    postgres_password: str = Field("", validation_alias="POSTGRES_PASSWORD")

    @property
    def on_server(self) -> bool:
        """True only in the image built by Jenkins (packaging/Dockerfile). Read from the real environment, never from
        ``.env``: an old ``.env`` on somebody's machine cannot reach a shared database."""
        return os.environ.get("APP_ON_SERVER") == "1"

    @field_validator("data_dir", "log_dir")
    @classmethod
    def _resolve_relative(cls, value: Path) -> Path:
        return value if value.is_absolute() else PROJECT_ROOT / value

    def feature_data_dir(self, feature_key: str) -> Path:
        """Folder where a feature stores its files: ``data/<feature_key>/`` (created on demand)."""
        path = self.data_dir / feature_key
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
