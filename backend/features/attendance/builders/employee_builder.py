"""Timesheets of one employee -> their entry in the shared employee directory."""

from collections.abc import Iterable
from datetime import date

from backend.core.base import BaseBuilder
from backend.core.exceptions import InvalidInputError
from backend.core.people import Employee
from backend.core.profile import clean_employee_code
from backend.features.attendance.models.timesheet import Timesheet


class EmployeeBuilder(BaseBuilder[Employee | None]):
    def __init__(self, sheets: list[Timesheet]) -> None:
        self.sheets = sheets  # of one employee, oldest period first

    def build(self) -> Employee | None:
        days = [day for sheet in self.sheets for day in sheet.days]
        try:
            code = clean_employee_code(self.sheets[-1].employee_code if days else "")
        except InvalidInputError:
            return None  # nothing known, or a cell that is no code: nobody can sign up with it
        # the punch file only knows a short code of the machine: it counts while no summary file named the unit
        teams = [s for s in reversed(self.sheets) if s.team]
        team = next((s.team for s in teams if s.team_at), teams[0].team if teams else [])
        return Employee(
            employee_code=code,
            name=next((s.name for s in reversed(self.sheets) if s.name), ""),
            team=team[1:] or team,  # the biggest unit is the same for everybody in a file
            seen_on=date.fromisoformat(max(days)),
        )


def employees_of(people: Iterable[list[Timesheet]]) -> list[Employee]:
    """One entry per employee; ``people``: the timesheets of each, oldest period first."""
    return [e for sheets in people if (e := EmployeeBuilder(sheets).build()) is not None]
