"""Both servers run several replicas on one database (rules 02, "Several replicas"): two REAL processes here, because
two repositories of one process share its RAM and would hide every problem.

Runs on SQLite, and on PostgreSQL too where TEST_POSTGRES_URL names a throw-away database (the checks of a Pull Request).
"""

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from backend.core import db
from backend.core.base import BaseEntity, SqlRepository, exclusive_on
from backend.core.config import get_settings
from backend.core.exceptions import StaleDataError

ROOT = Path(__file__).resolve().parents[2]
POSTGRES = os.environ.get("TEST_POSTGRES_URL", "")


class Process:
    def __init__(self, url: str) -> None:
        self.process = subprocess.Popen(
            [sys.executable, "-m", "tests.core.replica", url],
            cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
            env={**os.environ, "APP_ON_SERVER": "0" if url.startswith("sqlite") else "1"},
        )  # fmt: skip

    def send(self, *command: Any) -> None:
        assert self.process.stdin
        self.process.stdin.write(json.dumps(command) + "\n")
        self.process.stdin.flush()

    def answer(self) -> Any:
        assert self.process.stdout
        return json.loads(self.process.stdout.readline())

    def do(self, *command: Any) -> Any:
        self.send(*command)
        return self.answer()

    def stop(self) -> None:
        self.process.communicate(timeout=20)


@pytest.fixture(params=["sqlite", *(["postgresql"] if POSTGRES else [])])
def replicas(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[tuple[Process, Process]]:
    url = POSTGRES if request.param == "postgresql" else f"sqlite+aiosqlite:///{(tmp_path / 'shared.db').as_posix()}"
    if request.param == "postgresql":
        _empty_postgres(url)
    pair = Process(url), Process(url)
    assert [p.answer() for p in pair] == ["ready", "ready"]
    yield pair
    for process in pair:
        process.stop()


def _empty_postgres(url: str) -> None:
    import asyncio

    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    async def drop() -> None:
        engine = create_async_engine(url)
        async with engine.begin() as connection:
            await connection.execute(text("DROP TABLE IF EXISTS test__paper"))
        await engine.dispose()

    asyncio.run(drop())


def test_numbers_are_never_given_twice(replicas: tuple[Process, Process]) -> None:
    one, two = replicas
    assert (one.do("number"), one.do("read"), two.do("number"), one.do("number")) == (1, 1, 2, 3)
    for _ in range(10):  # both at the same moment
        one.send("number")
        two.send("number")
    answers = [process.answer() for process in (one, two) for _ in range(10)]
    assert sorted(answers) == list(range(4, 24))
    assert one.do("numbers") == list(range(1, 24))


def test_both_create_the_table_at_the_same_moment(replicas: tuple[Process, Process]) -> None:
    for process in replicas:
        process.send("read")
    assert [process.answer() for process in replicas] == [0, 0]


@pytest.mark.parametrize("write", ["change", "save_from_scratch"])
def test_the_second_writer_never_erases_the_first(replicas: tuple[Process, Process], write: str) -> None:
    one, two = replicas
    one.do("number")
    assert one.do("open") == two.do("open")
    assert one.do("change", "note", "one") == "saved"
    assert two.do(write, "color", "two") == "STALE_DATA"
    assert two.do("stored") == [["one", "", False]]
    two.do("open")  # the newest version: now it can be saved
    assert two.do("change", "color", "two") == "saved"
    assert one.do("stored") == [["one", "two", False]]


def test_a_deleted_row_stays_deleted(replicas: tuple[Process, Process]) -> None:
    one, two = replicas
    one.do("number")
    assert one.do("open") == two.do("open")
    assert one.do("delete") == "deleted"
    assert two.do("change", "note", "back again") == "STALE_DATA"
    assert two.do("stored") == [["", "", True]]


def test_an_exclusive_part_is_exclusive_over_the_replicas(replicas: tuple[Process, Process]) -> None:
    one, two = replicas
    one.do("number")
    assert one.do("hold", 1.5) == "holding"
    assert two.do("try_now") == "BUSY"
    assert two.do("number") == 2  # waits for its turn
    assert one.answer() == "released"
    assert two.do("try_now") == "free"


# ---- inside one process ----
class Memo(BaseEntity):
    text: str = ""


class MemoRepository(SqlRepository[Memo]):
    table_name = "test__memo"


def test_an_old_copy_is_refused_and_a_new_id_is_a_new_row() -> None:
    repo = MemoRepository()
    first = repo.add(Memo(text="a"))
    old = first.model_copy()
    repo.update(first.model_copy(update={"text": "b"}))
    with pytest.raises(StaleDataError):
        repo.update(old.model_copy(update={"text": "c"}))
    copy = repo.add(repo.get_or_raise(first.id).model_copy(update={"id": "copy"}))
    assert repo.update(copy.model_copy(update={"text": "d"})).text == "d"
    assert sorted(m.text for m in repo.list_all()) == ["b", "d"]


def test_the_stored_version_never_makes_two_entities_differ() -> None:
    memo = Memo(text="a")
    twin = Memo(**memo.model_dump())
    MemoRepository().add(memo)
    assert memo == twin and twin == memo and "stored_version" not in memo.model_dump_json()


def test_nested_exclusive_parts_do_not_wait_for_themselves(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "LOCK_WAIT_SECONDS", 1)
    with exclusive_on(MemoRepository), exclusive_on(MemoRepository, wait=0):
        MemoRepository().add(Memo(text="a"))
    with exclusive_on(MemoRepository, wait=0):  # free again
        assert MemoRepository().count() == 1
    assert get_settings().database_url.startswith("sqlite")
