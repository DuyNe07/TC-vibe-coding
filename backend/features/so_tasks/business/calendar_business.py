"""Working days (BR-05), moving a planned date (BR-12) and the deadline of a recurring task (BR-19)."""

import calendar
import datetime as dt
from collections.abc import Iterable

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.task_rules import WorkingDayRule
from backend.features.so_tasks.models.enums import MoveMode

ONE_DAY = dt.timedelta(days=1)


class CalendarBusiness(BaseBusiness[dt.date]):
    def __init__(self, holidays: Iterable[dt.date] = ()) -> None:
        self.working_day = WorkingDayRule(holidays)

    def rules(self) -> tuple[WorkingDayRule]:
        return (self.working_day,)

    def is_working_day(self, day: dt.date) -> bool:
        return self.working_day.is_satisfied_by(day)

    def on_or_after(self, day: dt.date) -> dt.date:
        while not self.is_working_day(day):
            day += ONE_DAY
        return day

    def on_or_before(self, day: dt.date) -> dt.date:
        while not self.is_working_day(day):
            day -= ONE_DAY
        return day

    def step(self, mode: MoveMode, planned: dt.date) -> dt.date:
        """BR-12 the new planned date of the three quick buttons."""
        if mode == MoveMode.NEXT_DAY:
            return self.on_or_after(planned + ONE_DAY)
        if mode == MoveMode.PREVIOUS_DAY:
            return self.on_or_before(planned - ONE_DAY)
        if mode == MoveMode.NEXT_WEEK:
            return self.on_or_after(planned + dt.timedelta(days=7))
        raise ValueError(f"{mode} has no step: the new date is typed")

    def monthly_deadline(self, year: int, month: int, due_day: int) -> dt.date:
        """BR-19 day ``due_day`` of the month (its last day when shorter), else the working day before it."""
        last = calendar.monthrange(year, month)[1]
        return self.on_or_before(dt.date(year, month, min(due_day, last)))
