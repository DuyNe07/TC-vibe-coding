"""One replica of the server for ``test_several_replicas.py``: a process of its own (own RAM) on a shared database.

Started with the database url; reads one JSON command per line, answers with one JSON line."""

import json
import sys
import time
from typing import Any

from backend.core import db
from backend.core.base import BaseEntity, SqlRepository, exclusive_on
from backend.core.config import get_settings
from backend.core.exceptions import AppError


class Paper(BaseEntity):
    number: int = 0
    note: str = ""
    color: str = ""


class PaperRepository(SqlRepository[Paper]):
    table_name = "test__paper"


class Replica:
    def __init__(self) -> None:
        self.papers = PaperRepository()
        self.opened: Paper | None = None

    def read(self) -> int:
        return self.papers.count()

    def number(self) -> int:
        """Next number = highest + 1, as the features do it."""
        with exclusive_on(PaperRepository):
            top = max((p.number for p in self.papers.list_all()), default=0)
            return self.papers.add(Paper(number=top + 1)).number

    def open(self) -> str:
        self.opened = self.papers.list_all()[0]
        return self.opened.id

    def change(self, field: str, value: str) -> str:
        assert self.opened
        self.papers.update(self.opened.model_copy(update={field: value}))
        return "saved"

    def save_from_scratch(self, field: str, value: str) -> str:
        """An entity that was not read, with the id of a stored row (services that build rows from a form or a file)."""
        assert self.opened
        self.papers.save_many([Paper.model_validate({"id": self.opened.id, field: value})])
        return "saved"

    def delete(self) -> str:
        assert self.opened
        self.papers.delete(self.opened.id)
        return "deleted"

    def stored(self) -> list[Any]:
        db.table_changed(self.papers.table.name)  # from the database, not from RAM
        return [[p.note, p.color, p.is_deleted] for p in [*self.papers.list_all(), *self.papers.list_deleted()]]

    def numbers(self) -> list[int]:
        db.table_changed(self.papers.table.name)
        return sorted(p.number for p in self.papers.list_all())

    def hold(self, seconds: float) -> str:
        with exclusive_on(PaperRepository):
            print(json.dumps("holding"), flush=True)
            time.sleep(seconds)
        return "released"

    def try_now(self) -> str:
        with exclusive_on(PaperRepository, wait=0):
            return "free"


def main() -> None:
    get_settings().database_url = sys.argv[1]
    replica = Replica()
    print(json.dumps("ready"), flush=True)
    for line in sys.stdin:
        action, *arguments = json.loads(line)
        try:
            answer = getattr(replica, action)(*arguments)
        except AppError as exc:
            answer = exc.code
        print(json.dumps(answer), flush=True)


if __name__ == "__main__":
    main()
