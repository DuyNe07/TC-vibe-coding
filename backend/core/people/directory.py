"""Employee directory (``core__employee``): code, name and unit of everybody in the HR files.

The app that loads an HR file publishes the people in it (``EmployeeDirectory().publish(...)``); login accounts are
compared with the directory whenever they are read (``backend.core.profile``), so a new file identifies the accounts
that were waiting for it at once. A list, not a proof: it says who exists, never who is sitting at the screen.
"""

import re
import unicodedata
from collections.abc import Iterable
from datetime import date

from pydantic import Field

from backend.core.base import BaseEntity, SqlRepository, exclusive_on
from backend.core.logger import get_logger

SHORT_NAME = 2
_REMARK = re.compile(r"\(| - ")  # "Nguyễn Văn An (IT)": what follows the name is a remark


class Employee(BaseEntity):
    employee_code: str = Field(min_length=1, max_length=20)  # written like ``clean_employee_code`` ("01456")
    name: str = ""
    team: list[str] = Field(default_factory=list)  # from the bigger unit to the smaller one
    seen_on: date  # last day the files say something about this person

    @property
    def unit(self) -> str:
        return " › ".join(self.team)


class EmployeeRepository(SqlRepository[Employee]):
    table_name = "core__employee"


def _words(name: str) -> list[str]:
    plain = unicodedata.normalize("NFD", name.lower().replace("đ", "d"))
    return re.findall(r"[a-z0-9]+", "".join(c for c in plain if unicodedata.category(c) != "Mn"))


def same_person(account_name: str, employee_name: str) -> bool:
    """The same words, in any order (accents ignored). No others: people type the name themselves at sign-up, and a name
    made of many common words would fit half the company. An account written in two words ("Nguyễn An") needs the family
    and the given name."""
    account, employee = (_words(_REMARK.split(name)[0]) for name in (account_name, employee_name))
    if not employee:
        return False
    wanted = employee if len(account) > SHORT_NAME else [employee[0], employee[-1]]
    return sorted(account) == sorted(wanted)


class EmployeeDirectory:
    def __init__(self, employees: EmployeeRepository | None = None) -> None:
        self.employees = employees or EmployeeRepository()

    def get(self, employee_code: str) -> Employee | None:
        found = self.employees.find_by(employee_code=employee_code)
        return found[0] if found else None

    def list_all(self) -> list[Employee]:
        return sorted(self.employees.list_all(), key=lambda e: e.employee_code)

    def publish(self, employees: Iterable[Employee]) -> int:
        """Add or update people; an older file never replaces what a newer one said. Returns how many changed."""
        with exclusive_on(EmployeeRepository):
            stored = {e.employee_code: e for e in self.employees.list_all()}
            changed = {}
            for new in employees:
                old = stored.get(new.employee_code)
                if old is None:
                    changed[new.employee_code] = new
                elif new.seen_on >= old.seen_on:
                    values = {"name": new.name or old.name, "team": new.team or old.team, "seen_on": new.seen_on}
                    if any(getattr(old, field) != value for field, value in values.items()):
                        changed[new.employee_code] = old.model_copy(update=values)
            self.employees.save_many(changed.values())
        get_logger(__name__).info("Employee directory: %s people added or changed", len(changed))
        return len(changed)
