"""Who gets which mail in the morning, and with which tasks (UC-18, BR-24)."""

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.models.entities import Member, Task
from backend.features.so_tasks.models.enums import TaskGroup
from backend.features.so_tasks.models.views import PersonDay, TaskView


class MailBusiness(BaseBusiness[Task]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board
        own: dict[str, list[Task]] = {m.id: [] for m in board.data.members}
        for task in board.data.tasks:
            for member_id in task.people:
                own.setdefault(member_id, []).append(task)
        self.groups = {member_id: board.day.grouped(tasks) for member_id, tasks in own.items()}

    def is_mail_day(self) -> bool:
        """UC-18 working days only (BR-05)."""
        return self.board.calendar.is_working_day(self.board.today)

    def reminder_receivers(self) -> list[Member]:
        """BR-24 active, with an address, reminders switched on."""
        return [m for m in self.board.team() if m.email and m.receives_reminder]

    def summary_receivers(self) -> list[Member]:
        """BR-24 active, with an address, team summary switched on."""
        return [m for m in self.board.team() if m.email and m.receives_summary]

    def tasks_of(self, member: Member, group: TaskGroup) -> list[TaskView]:
        return self.board.views(self.groups[member.id][group])

    def people(self) -> list[PersonDay]:
        """Every active member, also without tasks."""
        return [
            PersonDay(
                full_name=m.full_name,
                today_count=len(self.groups[m.id][TaskGroup.TODAY]),
                late_count=len(self.groups[m.id][TaskGroup.LATE]),
                today_hours=float(sum(t.estimated_hours or 0 for t in self.groups[m.id][TaskGroup.TODAY])),
            )
            for m in self.board.team()
        ]

    def late_tasks(self) -> list[TaskView]:
        return self.board.views(self.board.day.ordered(t for t in self.board.data.tasks if self.board.day.is_late(t)))
