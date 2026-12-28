"""The weekly mail (BR-57): what was finished last week, what is late, what is planned this week."""

import datetime as dt
from collections import Counter
from decimal import Decimal

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.board_business import BoardBusiness, part_order
from backend.features.so_tasks.models.entities import Member, Task
from backend.features.so_tasks.models.enums import TaskStatus
from backend.features.so_tasks.models.views import WeeklyPerson, WeeklyView

WEEK = dt.timedelta(days=7)


class WeeklyBusiness(BaseBusiness[Task]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board
        self.monday = board.today - dt.timedelta(days=board.today.weekday())

    def is_mail_day(self) -> bool:
        """The first working day of the week."""
        return self.board.calendar.on_or_after(self.monday) == self.board.today

    def receivers(self) -> list[Member]:
        return [m for m in self.board.team() if m.email and m.receives_weekly]

    def view(self, since: dt.datetime, until: dt.datetime) -> WeeklyView:
        """``since`` .. ``until`` = last week, Monday 0:00 to this Monday 0:00 (for the ticks of the steps)."""
        board = self.board
        finished = [
            t
            for t in board.day.ordered(board.data.tasks)
            if t.status == TaskStatus.DONE
            and t.completed_date is not None
            and self.monday - WEEK <= t.completed_date < self.monday
        ]
        steps = [
            (board.tasks[s.task_id], s)
            for s in board.data.steps
            if s.done_at is not None and since <= s.done_at < until and s.task_id in board.tasks
        ]
        tasks_done = Counter(person for t in finished for person in t.people)
        steps_done = Counter(person for t, s in steps if not t.is_cancelled for person in board.people_of(t, s))
        sunday = self.monday + WEEK
        planned = sorted((p for p in board.parts if p.is_open and self.monday <= p.date < sunday), key=part_order)
        hours: Counter[str] = Counter()
        for part in planned:
            for person in part.people:
                hours[person] += part.hours or Decimal(0)
        late = board.day.ordered(t for t in board.data.tasks if board.day.is_late(t))
        return WeeklyView(
            monday=self.monday,
            people=[
                WeeklyPerson(
                    full_name=m.full_name,
                    tasks_done=tasks_done[m.id],
                    steps_done=steps_done[m.id],
                    planned_hours=float(hours[m.id]),
                )
                for m in board.team()
            ],
            finished=board.views(finished),
            late=board.views(late),
            planned=[board.view(p.task, p) for p in planned],
        )
