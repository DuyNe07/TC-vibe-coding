"""Numbers of the overview and of its Excel file (BR-20, BR-21)."""

import calendar
import datetime as dt
from collections import Counter
from collections.abc import Collection
from decimal import ROUND_HALF_UP, Decimal

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.board_business import BoardBusiness, sort_members
from backend.features.so_tasks.constants import TEAM_LABEL
from backend.features.so_tasks.exceptions import DateRangeError
from backend.features.so_tasks.models.entities import Member, Task
from backend.features.so_tasks.models.enums import TaskCategory, TaskStatus
from backend.features.so_tasks.models.views import Overview, StatusCount, Summary

COUNTED_STATUSES = tuple(s for s in TaskStatus if s != TaskStatus.CANCELLED)


class OverviewBusiness(BaseBusiness[Task]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def period(self, date_from: dt.date | None, date_to: dt.date | None) -> tuple[dt.date, dt.date]:
        """UC-16 the chosen dates; an empty one = first / last day of this month."""
        today = self.board.today
        start = date_from or today.replace(day=1)
        end = date_to or today.replace(day=calendar.monthrange(today.year, today.month)[1])
        if start > end:
            raise DateRangeError()
        return start, end

    def counted(self, start: dt.date, end: dt.date, member_id: str | None, category: TaskCategory | None) -> list[Task]:
        """BR-20 tasks that are not cancelled, with a deadline in the period."""
        return [
            t
            for t in self.board.day.ordered(self.board.data.tasks)
            if not t.is_cancelled
            and start <= t.due_date <= end
            and (member_id is None or member_id in t.people)
            and (category is None or t.category == category)
        ]

    def on_time_percent(self, tasks: Collection[Task]) -> float | None:
        """BR-21 finished in time / (finished + late), 1 decimal; None when there is nothing to divide by."""
        done = [t for t in tasks if t.status == TaskStatus.DONE]
        base = len(done) + sum(self.board.day.is_late(t) for t in tasks)
        if not base:
            return None
        in_time = sum(t.completed_date is not None and t.completed_date <= t.due_date for t in done)
        return float((Decimal(in_time * 100) / base).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

    def summary(self, name: str, tasks: Collection[Task]) -> Summary:
        """BR-20 one line of the summary table."""
        by_category = {c: sum(t.category == c for t in tasks) for c in TaskCategory}
        return Summary(
            full_name=name,
            total=len(tasks),
            done=sum(t.status == TaskStatus.DONE for t in tasks),
            open=sum(t.is_open for t in tasks),
            late=sum(self.board.day.is_late(t) for t in tasks),
            on_time_percent=self.on_time_percent(tasks),
            ad_hoc=by_category[TaskCategory.AD_HOC],
            recurring=by_category[TaskCategory.RECURRING],
            project=by_category[TaskCategory.PROJECT],
            hours=float(sum((self.board.hours_of(t) or Decimal(0) for t in tasks), Decimal(0))),
        )

    def overview(
        self,
        date_from: dt.date | None,
        date_to: dt.date | None,
        member_id: str | None,
        category: TaskCategory | None,
    ) -> Overview:
        start, end = self.period(date_from, date_to)
        tasks = self.counted(start, end, member_id, category)
        own: dict[str, list[Task]] = {}
        for task in tasks:
            for person in task.people:  # BR-41 one task of each of them, one task of the team
                own.setdefault(person, []).append(task)
        people = self._people(member_id, own)
        names = self._labels()
        return Overview(
            date_from=start,
            date_to=end,
            team=self._with_overtime(self.summary(TEAM_LABEL, tasks), {m.id for m in people}, start, end),
            members=[
                self._with_overtime(self.summary(names[m.id], own.get(m.id, [])), {m.id}, start, end) for m in people
            ],
            by_member_status=[
                StatusCount(full_name=names[m.id], status=s, count=sum(t.status == s for t in own.get(m.id, [])))
                for m in people
                for s in COUNTED_STATUSES
            ],
            tasks=self.board.views(tasks),
            late_tasks=self.board.views(t for t in tasks if self.board.day.is_late(t)),
        )

    def _with_overtime(self, summary: Summary, people: set[str], start: dt.date, end: dt.date) -> Summary:
        """BR-53 the hours declared for the days of the period."""
        days = self.board.overtime.items()
        hours = sum((o.hours for (person, day), o in days if person in people and start <= day <= end), Decimal(0))
        return summary.model_copy(update={"overtime_hours": float(hours)})

    def _labels(self) -> dict[str, str]:
        """Name of each member; "Tên (username)" when several share it, so their rows and bars never merge."""
        members = self.board.data.members
        used = Counter(m.full_name.casefold() for m in members)
        return {
            m.id: f"{m.full_name} ({m.username})" if used[m.full_name.casefold()] > 1 else m.full_name for m in members
        }

    def _people(self, member_id: str | None, own: dict[str, list[Task]]) -> list[Member]:
        """The active team (or the chosen person), plus people who left but still have tasks in the period."""
        return sort_members(
            m
            for m in self.board.data.members
            if (member_id is None or m.id == member_id) and (m.is_active or m.id in own)
        )
