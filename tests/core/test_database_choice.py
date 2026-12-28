"""Which database the app uses: a builder's machine never reaches a shared one, whatever its .env says."""

import pytest

from backend.core import db
from backend.core.config import PROJECT_ROOT, get_settings

POSTGRES = "postgresql+asyncpg://user:secret@db.example:5432/trial"


@pytest.fixture(autouse=True)
def _old_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """A machine whose .env still holds the address of a server's database."""
    monkeypatch.delenv("APP_ON_SERVER", raising=False)
    values = {"database_url": "", "postgres_ip": "db.example", "postgres_port": 5432, "postgres_db": "trial",
              "postgres_user": "user", "postgres_password": "secret"}  # fmt: skip
    for name, value in values.items():
        monkeypatch.setattr(get_settings(), name, value)


def _local_file() -> str:
    return f"sqlite+aiosqlite:///{(get_settings().data_dir / 'app.db').as_posix()}"


def test_a_builders_machine_ignores_the_postgres_settings() -> None:
    assert db.database_url() == _local_file()


def test_a_builders_machine_ignores_a_postgres_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "database_url", POSTGRES)
    assert db.database_url() == _local_file()


def test_a_builders_machine_may_use_another_sqlite_file(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "database_url", "sqlite+aiosqlite:///other.db")
    assert db.database_url() == "sqlite+aiosqlite:///other.db"


def test_the_server_image_uses_its_postgres(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ON_SERVER", "1")
    assert db.database_url() == POSTGRES
    monkeypatch.setattr(get_settings(), "database_url", POSTGRES + "2")
    assert db.database_url() == POSTGRES + "2"


def test_only_the_server_image_sets_the_switch() -> None:
    """Without it both servers would silently start on an empty SQLite file."""
    dockerfile = (PROJECT_ROOT / "packaging" / "Dockerfile").read_text(encoding="utf-8")
    assert "APP_ON_SERVER=1" in " ".join(line for line in dockerfile.splitlines() if line.startswith("ENV "))
