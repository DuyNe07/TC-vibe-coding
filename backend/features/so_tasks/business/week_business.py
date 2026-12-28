"""The calendar (UC-09): the week, one row per person with the workload of BR-23, and the month of BR-33."""

import datetime as dt
from collections.abc import Iterable
from decimal import Decimal

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.constants import OVERLOAD_HOURS
from backend.features.so_tasks.models.entities import Member, Task
from backend.features.so_tasks.models.enums import TaskCategory
from backend.features.so_tasks.models.views import MonthDay, MonthView, WeekCell, WeekDay, WeekRow, WeekView, WorkPart

WORKING_DAYS = 5


class WeekBusiness(BaseBusiness[Task]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def planned_hours(self, parts: Iterable[WorkPart]) -> Decimal:
        """BR-23 hours of the parts that are not done (one without hours counts 0)."""
        return sum((p.hours for p in parts if p.is_open and p.hours), Decimal(0))

    def hours_on(self, person_id: str, day: dt.date) -> Decimal:
        return self.planned_hours(p for p in self.board.parts if p.date == day and person_id in p.people)

    def is_overloaded(self, hours: Decimal, limit: Decimal = OVERLOAD_HOURS) -> bool:
        """BR-23 more than the hours of that day (exactly as many is fine), see BR-54."""
        return hours > limit

    def _weekend(self, people: set[str], days: Iterable[dt.date]) -> int:
        """BR-54 how many days after Friday are shown: only when somebody plans overtime or has work then."""
        wanted = set(days)
        used = {day.weekday() for person, day in self.board.overtime if person in people and day in wanted}
        used |= {p.date.weekday() for p in self.board.parts if p.date in wanted and people & set(p.people)}
        return max((day - WORKING_DAYS + 1 for day in used if day >= WORKING_DAYS), default=0)

    def people(self, member_id: str | None) -> list[Member]:
        """BR-07 a manager sees the active team (or the chosen person), a member only their own row."""
        viewer = self.board.viewer
        wanted = member_id if viewer.is_manager else viewer.member_id
        if not viewer.is_manager and wanted is None:
            return []
        return [m for m in self.board.team() if wanted is None or m.id == wanted]

    def week(self, any_day: dt.date, category: TaskCategory | None, member_id: str | None) -> WeekView:
        monday = any_day - dt.timedelta(days=any_day.weekday())
        people = self.people(member_id)
        whole = [monday + dt.timedelta(days=i) for i in range(7)]
        dates = whole[: WORKING_DAYS + self._weekend({m.id for m in people}, whole)]
        cells: dict[tuple[str, dt.date], list[WorkPart]] = {}
        for part in self.board.parts:
            for person_id in part.people:
                cells.setdefault((person_id, part.date), []).append(part)
        today = self.board.today
        names = {h.date: h.name for h in self.board.data.holidays}
        return WeekView(
            monday=monday,
            friday=dates[WORKING_DAYS - 1],
            is_this_week=monday == today - dt.timedelta(days=today.weekday()),
            days=[
                WeekDay(date=day, label=_label(day), holiday_name=names.get(day, ""), is_today=day == today)
                for day in dates
            ],
            rows=[
                WeekRow(
                    member_id=person.id,
                    full_name=person.full_name,
                    cells=[self._cell(person, day, cells.get((person.id, day), []), category) for day in dates],
                )
                for person in people
            ],
        )

    def month(self, any_day: dt.date, category: TaskCategory | None, member_id: str | None) -> MonthView:
        """BR-33 Monday to Friday of every week that has a working day (Mon-Fri) of the month."""
        first = any_day.replace(day=1)
        people = {m.id for m in self.people(member_id)}
        by_day: dict[dt.date, list[WorkPart]] = {}
        for part in self.board.parts:
            if people & set(part.people) and category in (None, part.task.category):
                by_day.setdefault(part.date, []).append(part)
        names = {h.date: h.name for h in self.board.data.holidays}
        monday = first - dt.timedelta(days=first.weekday())
        weeks = []
        every = [monday + dt.timedelta(days=i) for i in range(42)]  # a month touches at most 6 weeks
        width = WORKING_DAYS + self._weekend(people, (d for d in every if d.month == first.month))
        for number in range(6):
            days = every[7 * number : 7 * number + width]
            if any((day.year, day.month) == (first.year, first.month) for day in days):
                weeks.append(
                    [
                        MonthDay(
                            date=day,
                            in_month=day.month == first.month,
                            holiday_name=names.get(day, ""),
                            is_today=day == self.board.today,
                            tasks=self.board.part_views(by_day.get(day, [])),
                        )
                        for day in days
                    ]
                )
        return MonthView(first=first, is_this_month=first == self.board.today.replace(day=1), weeks=weeks)

    def _cell(self, person: Member, day: dt.date, parts: list[WorkPart], category: TaskCategory | None) -> WeekCell:
        """The workload is the person's whole day: the category filter hides tasks, never the overload."""
        hours, limit = self.planned_hours(parts), self.board.limit_on(person.id, day)
        extra = self.board.overtime.get((person.id, day))
        shown = [p for p in parts if category is None or p.task.category == category]
        return WeekCell(
            date=day,
            hours=float(hours),
            limit_hours=float(limit),
            overtime_hours=float(extra.hours) if extra else 0,
            overloaded=self.is_overloaded(hours, limit),
            tasks=self.board.part_views(shown),
        )


def _label(day: dt.date) -> str:
    return "Chủ nhật" if day.weekday() == 6 else f"Thứ {day.weekday() + 2}"
