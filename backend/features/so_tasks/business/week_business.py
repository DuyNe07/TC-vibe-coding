"""The calendar (UC-09): the week, one row per person with the workload of BR-23, and the month of BR-33."""

import datetime as dt
from collections.abc import Iterable
from decimal import Decimal

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.constants import OVERLOAD_HOURS
from backend.features.so_tasks.models.entities import Member, Task
from backend.features.so_tasks.models.enums import TaskCategory
from backend.features.so_tasks.models.views import MonthDay, MonthView, WeekCell, WeekDay, WeekRow, WeekView

WORKING_DAYS = 5


class WeekBusiness(BaseBusiness[Task]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def planned_hours(self, tasks: Iterable[Task]) -> Decimal:
        """BR-23 estimated hours of the open tasks (a task without hours counts 0)."""
        return sum((t.estimated_hours for t in tasks if t.is_open and t.estimated_hours), Decimal(0))

    def is_overloaded(self, hours: Decimal) -> bool:
        """BR-23 more than 8 hours in one day (exactly 8 is fine)."""
        return hours > OVERLOAD_HOURS

    def people(self, member_id: str | None) -> list[Member]:
        """BR-07 a manager sees the active team (or the chosen person), a member only their own row."""
        viewer = self.board.viewer
        wanted = member_id if viewer.is_manager else viewer.member_id
        if not viewer.is_manager and wanted is None:
            return []
        return [m for m in self.board.team() if wanted is None or m.id == wanted]

    def week(self, any_day: dt.date, category: TaskCategory | None, member_id: str | None) -> WeekView:
        monday = any_day - dt.timedelta(days=any_day.weekday())
        dates = [monday + dt.timedelta(days=i) for i in range(WORKING_DAYS)]
        people = self.people(member_id)
        cells: dict[tuple[str, dt.date], list[Task]] = {}
        for task in self.board.day.ordered(self.board.data.tasks):
            if not task.is_cancelled:
                for person_id in task.people:
                    cells.setdefault((person_id, task.planned_date), []).append(task)
        today = self.board.today
        names = {h.date: h.name for h in self.board.data.holidays}
        return WeekView(
            monday=monday,
            friday=dates[-1],
            is_this_week=monday == today - dt.timedelta(days=today.weekday()),
            days=[
                WeekDay(date=day, label=f"Thứ {i}", holiday_name=names.get(day, ""), is_today=day == today)
                for i, day in enumerate(dates, start=2)
            ],
            rows=[
                WeekRow(
                    member_id=person.id,
                    full_name=person.full_name,
                    cells=[self._cell(day, cells.get((person.id, day), []), category) for day in dates],
                )
                for person in people
            ],
        )

    def month(self, any_day: dt.date, category: TaskCategory | None, member_id: str | None) -> MonthView:
        """BR-33 Monday to Friday of every week that has a working day (Mon-Fri) of the month."""
        first = any_day.replace(day=1)
        people = {m.id for m in self.people(member_id)}
        by_day: dict[dt.date, list[Task]] = {}
        for task in self.board.day.ordered(self.board.data.tasks):
            if people & set(task.people) and not task.is_cancelled and category in (None, task.category):
                by_day.setdefault(task.planned_date, []).append(task)
        names = {h.date: h.name for h in self.board.data.holidays}
        monday = first - dt.timedelta(days=first.weekday())
        weeks = []
        for number in range(6):  # a month touches at most 6 weeks
            days = [monday + dt.timedelta(days=7 * number + i) for i in range(WORKING_DAYS)]
            if any((day.year, day.month) == (first.year, first.month) for day in days):
                weeks.append(
                    [
                        MonthDay(
                            date=day,
                            in_month=day.month == first.month,
                            holiday_name=names.get(day, ""),
                            is_today=day == self.board.today,
                            tasks=self.board.views(by_day.get(day, [])),
                        )
                        for day in days
                    ]
                )
        return MonthView(first=first, is_this_month=first == self.board.today.replace(day=1), weeks=weeks)

    def _cell(self, day: dt.date, tasks: list[Task], category: TaskCategory | None) -> WeekCell:
        """The workload is the person's whole day: the category filter hides tasks, never the overload."""
        hours = self.planned_hours(tasks)
        shown = [t for t in tasks if category is None or t.category == category]
        return WeekCell(
            date=day, hours=float(hours), overloaded=self.is_overloaded(hours), tasks=self.board.views(shown)
        )
