"""The task board: whose tasks it shows (BR-30), its numbers (BR-32) and every person's day (BR-34)."""

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.week_business import WeekBusiness
from backend.features.so_tasks.models.entities import Member, Task
from backend.features.so_tasks.models.enums import TaskGroup, TaskStatus
from backend.features.so_tasks.models.views import BoardSummary, PersonToday


class TeamBusiness(BaseBusiness[Task]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board
        self.week = WeekBusiness(board)

    def scope(self, *, whole_team: bool, member_id: str | None) -> list[Task]:
        """BR-30 a member always gets their own tasks; a manager everybody's, or one person's, when asked."""
        if not (whole_team and self.board.viewer.is_manager):
            return self.board.my_tasks()
        return [t for t in self.board.data.tasks if member_id is None or member_id in t.people]

    def summary(self, tasks: list[Task]) -> BoardSummary:
        """BR-32 on the tasks of the scope, before the category and keyword filters."""
        done = self.board.day.grouped(tasks)[TaskGroup.DONE]
        return BoardSummary(
            late=sum(self.board.day.is_late(t) for t in tasks),
            due_today=sum(t.is_open and t.due_date == self.board.today for t in tasks),
            waiting=sum(t.status == TaskStatus.WAITING for t in tasks),
            done=sum(t.status == TaskStatus.DONE for t in done),
        )

    def people_today(self, member_id: str | None) -> list[PersonToday]:
        """BR-34 the active team (or the chosen person) in the order of the settings screen."""
        return [self._today(m) for m in self.board.team() if member_id in (None, m.id)]

    def _today(self, person: Member) -> PersonToday:
        tasks = [t for t in self.board.data.tasks if person.id in t.people]
        groups = self.board.day.grouped(tasks)
        hours, limit = self.week.hours_on(person.id, self.board.today), self.board.limit_on(person.id, self.board.today)
        return PersonToday(
            member_id=person.id,
            full_name=person.full_name,
            hours=float(hours),
            limit_hours=float(limit),
            overloaded=self.week.is_overloaded(hours, limit),
            late_count=len(groups[TaskGroup.LATE]),
            open_count=sum(t.is_open for t in tasks),
            tasks=[
                *self.board.views(groups[TaskGroup.LATE]),
                *self.board.day_views(person.id, groups[TaskGroup.TODAY]),
            ],
        )
