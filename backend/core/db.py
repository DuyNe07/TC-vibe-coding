"""Database access: SQLAlchemy 2 async engine (PostgreSQL via asyncpg, SQLite via aiosqlite), callable from sync code.

Streamlit pages and services are synchronous. Every coroutine runs on ONE background event loop thread through
``run(...)``, so the async engine and its connection pool always live on the same loop::

    rows = db.run(fetch_rows())      # from sync code (repositories)

Features never use this module directly: they subclass ``SqlRepository`` (``backend.core.base``).
"""

import asyncio
import hashlib
import sqlite3
import threading
import time
from collections import defaultdict
from collections.abc import Callable, Coroutine, Hashable, Iterable, Iterator
from contextlib import contextmanager
from functools import cache, lru_cache
from pathlib import Path
from typing import Any, TypeVar

from sqlalchemy import JSON, URL, BigInteger, Column, MetaData, String, Table, func, inspect, literal, make_url, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from backend.core.config import get_settings
from backend.core.exceptions import BusyError, ConfigurationError
from backend.core.logger import get_logger

T = TypeVar("T")

# ponytail: one loop thread serialises all DB I/O - plenty for an internal app; use a pool of loops if it ever queues
_loop: asyncio.AbstractEventLoop | None = None
_engines: dict[str, AsyncEngine] = {}
_created_tables: set[tuple[str, str]] = set()
_guard = threading.Lock()
# RAM cache of whole tables: (database url, table) -> (loaded at, {id: entity}, {index key: index}). This process's
# writes clear it at once; writes by another process (another app instance on the same database) show after
# db_cache_seconds. Indexes (SqlRepository.find_by) live inside the entry, so they are dropped with it.
_tables: dict[tuple[str, str], tuple[float, dict[str, Any], dict[Hashable, Any]]] = {}
_version = 0  # +1 on every write: read-only use cases cached by the gateway are keyed by it


def _background_loop() -> asyncio.AbstractEventLoop:
    global _loop
    with _guard:
        if _loop is None:
            # Selector loop on every OS: Windows' default Proactor loop prints WinError 10054 tracebacks whenever
            # the server drops an idle connection.
            _loop = asyncio.SelectorEventLoop()
            threading.Thread(target=_loop.run_forever, name="tc-db-loop", daemon=True).start()
        return _loop


def run(coro: Coroutine[Any, Any, T]) -> T:
    """Run a coroutine on the database loop and wait for its result. Call it from sync code only."""
    return asyncio.run_coroutine_threadsafe(coro, _background_loop()).result()


def database_url() -> str:
    """On a server (``Settings.on_server``): APP_DATABASE_URL, else PostgreSQL from POSTGRES_*, else data/app.db.
    On every other machine: the SQLite file data/app.db (APP_DATABASE_URL may name another SQLite file, for tests),
    whatever else is configured. Unmerged code and migrations then never reach a database other people use.

    Called on every cached read: the URL is built once per distinct settings (lru_cache keyed on their values).
    """
    s = get_settings()
    return _url(s.on_server, s.database_url, s.postgres_ip, s.postgres_port, s.postgres_db, s.postgres_user,
                s.postgres_password, str(s.data_dir))  # fmt: skip


@lru_cache(maxsize=8)
def _url(
    on_server: bool, explicit: str, host: str, port: int, name: str, user: str, password: str, data_dir: str
) -> str:
    if explicit and (on_server or explicit.startswith("sqlite")):
        return explicit
    if not on_server and (explicit or host):
        get_logger(__name__).info("The database server in .env is ignored: this machine keeps its data in data/app.db")
    if on_server and host:
        return URL.create(
            "postgresql+asyncpg", username=user, password=password, host=host, port=port, database=name
        ).render_as_string(hide_password=False)
    folder = Path(data_dir)
    folder.mkdir(parents=True, exist_ok=True)
    return f"sqlite+aiosqlite:///{(folder / 'app.db').as_posix()}"


def engine() -> AsyncEngine:
    url = database_url()
    with _guard:
        if url not in _engines:
            # recycle before servers/firewalls cut idle connections; pre_ping replaces any that died anyway
            _engines[url] = create_async_engine(url, pool_pre_ping=True, pool_recycle=300)
        return _engines[url]


def data_version() -> int:
    return _version


def _entry(name: str) -> tuple[float, dict[str, Any], dict[Hashable, Any]] | None:
    hit = _tables.get((database_url(), name))
    return hit if hit and time.monotonic() - hit[0] < get_settings().db_cache_seconds else None


def cached_table(name: str) -> dict[str, Any] | None:
    """The rows of a table kept in RAM (shared: never change the dict), or None when not loaded / expired."""
    hit = _entry(name)
    return hit[1] if hit else None


def cache_table(name: str, items: dict[str, Any], version_before: int) -> None:
    if version_before == _version:  # no write happened while loading: the rows are current
        _tables[(database_url(), name)] = (time.monotonic(), items, {})


def table_index(name: str, key: Hashable, build: Callable[[], T]) -> T:
    """An index over a cached table (e.g. rows grouped by field values), built once per loaded table."""
    hit = _entry(name)
    if hit is None:
        return build()
    indexes = hit[2]
    if key not in indexes:
        indexes[key] = build()
    return indexes[key]  # type: ignore[no-any-return]


def table_changed(name: str) -> None:
    global _version
    _tables.pop((database_url(), name), None)
    _version += 1


LOCK_WAIT_SECONDS = 30.0
_LOCK_POLL_SECONDS = 0.1
_thread_locks: defaultdict[str, threading.Lock] = defaultdict(threading.Lock)
_held = threading.local()  # .names: what this thread already holds, so a nested call never waits for itself


@contextmanager
def exclusive(names: Iterable[str], wait: float = LOCK_WAIT_SECONDS) -> Iterator[None]:
    """Only one thread of ONE process works on these tables at a time, over every replica of the server, and it reads
    them fresh from the database. ``BusyError`` when somebody else keeps them longer than ``wait`` seconds.

    The database is the judge: PostgreSQL advisory locks of one open transaction (a replica that dies frees them); on
    SQLite the write lock of a small file next to the database. Threads of this process queue on a plain lock first,
    so they never use up the connection pool while they wait."""
    held: frozenset[str] = getattr(_held, "names", frozenset())
    wanted = sorted(set(names) - held)  # one order for everybody: two callers never wait for each other
    if not wanted:
        yield
        return
    deadline = time.monotonic() + wait
    taken: list[threading.Lock] = []
    release: Callable[[], None] | None = None
    try:
        for name in wanted:
            with _guard:
                lock = _thread_locks[name]
            if not lock.acquire(timeout=max(deadline - time.monotonic(), 0)):
                raise BusyError()
            taken.append(lock)
        release = _lock_in_database(wanted, deadline, nested=bool(held))
        _held.names = held | set(wanted)
        for name in wanted:
            table_changed(name)
        yield
    finally:
        _held.names = held
        if release is not None:
            release()
        for lock in reversed(taken):
            lock.release()


def _lock_in_database(names: list[str], deadline: float, nested: bool) -> Callable[[], None]:
    url = make_url(database_url())
    if url.get_backend_name() != "sqlite":
        connection = run(_advisory_locks(names, deadline))
        return lambda: run(connection.close())  # ends its transaction, which frees the locks
    if nested:  # one lock file for all names: this thread already has it
        return lambda: None
    file = sqlite3.connect(f"{url.database}.lock", timeout=max(deadline - time.monotonic(), 0), isolation_level=None)
    try:
        file.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as exc:
        file.close()
        raise BusyError() from exc
    return file.close


async def _advisory_locks(names: list[str], deadline: float) -> AsyncConnection:
    connection = await engine().connect()
    try:
        for name in names:
            key = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big", signed=True)
            statement = select(func.pg_try_advisory_xact_lock(literal(key, BigInteger)))
            while not (await connection.execute(statement)).scalar():
                if time.monotonic() >= deadline:
                    raise BusyError()
                await asyncio.sleep(_LOCK_POLL_SECONDS)
    except BaseException:
        await connection.close()
        raise
    return connection


def dispose_all() -> None:
    """Close every connection pool and forget cached rows (tests switch databases between runs)."""
    with _guard:
        engines = list(_engines.values())
        _engines.clear()
        _created_tables.clear()
        _tables.clear()
    _url.cache_clear()
    for item in engines:
        run(item.dispose())


@cache
def document_table(name: str) -> Table:
    """A table holding one JSON document per entity: ``id`` (primary key) + ``data``.

    The delete flag lives in the document (``is_deleted``, ``deleted_at``, ``deleted_by``: ``BaseEntity``), so no
    table ever needs a schema change for soft delete."""
    return Table(
        name,
        MetaData(),
        Column("id", String(64), primary_key=True),
        Column("data", JSON().with_variant(JSONB(), "postgresql"), nullable=False),
    )


async def _has_table(current: AsyncEngine, name: str) -> bool:
    async with current.connect() as connection:
        return await connection.run_sync(lambda sync: inspect(sync).has_table(name))


async def ensure_table(table: Table) -> None:
    """CREATE TABLE IF NOT EXISTS (only checks it exists when APP_DB_AUTO_CREATE is false), once per process and db."""
    current = engine()
    marker = (str(current.url), table.name)
    if marker in _created_tables:
        return
    if get_settings().db_auto_create:
        try:
            async with current.begin() as connection:
                await connection.run_sync(table.create, checkfirst=True)
        except DBAPIError:  # two replicas create it at the same moment: the slower one finds it there
            if not await _has_table(current, table.name):
                raise
    elif not await _has_table(current, table.name):
        raise ConfigurationError(
            f"Table {table.name!r} does not exist and APP_DB_AUTO_CREATE is false: add a migration revision "
            '(python scripts/migrate.py new <feature_key> "...") and run python scripts/migrate.py'
        )
    _created_tables.add(marker)
