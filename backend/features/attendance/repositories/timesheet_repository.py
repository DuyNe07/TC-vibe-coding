"""Timesheets: one row per employee and pay period."""

from collections.abc import Iterable

from backend.core.base import SqlRepository
from backend.features.attendance.models.timesheet import Timesheet


class TimesheetRepository(SqlRepository[Timesheet]):
    def of_periods(self, period_keys: Iterable[str]) -> dict[tuple[str, str], Timesheet]:
        return {(s.employee_code, s.period_key): s for key in period_keys for s in self.find_by(period_key=key)}

    def of_employee(self, employee_code: str) -> list[Timesheet]:
        return sorted(self.find_by(employee_code=employee_code), key=lambda s: s.period_key)

    def by_employee(self) -> dict[str, list[Timesheet]]:
        found: dict[str, list[Timesheet]] = {}
        for sheet in self.list_all():
            found.setdefault(sheet.employee_code, []).append(sheet)
        return found
