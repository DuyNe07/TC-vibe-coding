"""One task on a given day: late or not (BR-10), its group in "Việc của tôi" (BR-11), its next status (UC-04)."""

import datetime as dt
from collections.abc import Iterable

from backend.core.base import BaseBusiness
from backend.features.so_tasks.business.task_rules import ensure_length
from backend.features.so_tasks.constants import DONE_WINDOW_DAYS, WAITING_MAX
from backend.features.so_tasks.models.entities import Task
from backend.features.so_tasks.models.enums import Priority, TaskCategory, TaskGroup, TaskStatus
from backend.shared.utils import strip_accents

PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}


class TaskBusiness(BaseBusiness[Task]):
    def __init__(self, today: dt.date) -> None:
        self.today = today

    def is_late(self, task: Task) -> bool:
        """BR-10 open and its deadline has passed."""
        return task.is_open and task.due_date < self.today

    def days_late(self, task: Task) -> int:
        """BR-10 calendar days since the deadline (0 when not late)."""
        return (self.today - task.due_date).days if self.is_late(task) else 0

    def plan_after_due(self, task: Task) -> bool:
        return task.is_open and task.planned_date > task.due_date

    def group(self, task: Task) -> TaskGroup:
        """BR-11 exactly one group, first match wins."""
        if not task.is_open:
            return TaskGroup.DONE
        if self.is_late(task):
            return TaskGroup.LATE
        if task.planned_date <= self.today or task.due_date == self.today:
            return TaskGroup.TODAY
        sunday = self.today + dt.timedelta(days=6 - self.today.weekday())
        return TaskGroup.WEEK if task.planned_date <= sunday else TaskGroup.LATER

    def grouped(self, tasks: Iterable[Task]) -> dict[TaskGroup, list[Task]]:
        """BR-11 every group (empty ones too), sorted; finished tasks only while their deadline is recent."""
        oldest = self.today - dt.timedelta(days=DONE_WINDOW_DAYS)
        groups: dict[TaskGroup, list[Task]] = {code: [] for code in TaskGroup}
        for task in self.ordered(tasks):
            code = self.group(task)
            if code != TaskGroup.DONE or task.due_date >= oldest:
                groups[code].append(task)
        return groups

    def ordered(self, tasks: Iterable[Task]) -> list[Task]:
        """BR-11 by deadline, then priority (high first), then title."""
        return sorted(tasks, key=lambda t: (t.due_date, PRIORITY_ORDER[t.priority], t.title.casefold()))

    def matches(
        self, task: Task, category: TaskCategory | None = None, status: TaskStatus | None = None, keyword: str = ""
    ) -> bool:
        """Filters of the screens; the keyword ignores case and Vietnamese accents."""
        return (
            (category is None or task.category == category)
            and (status is None or task.status == status)
            and _plain(keyword) in _plain(task.title)
        )

    def with_status(self, task: Task, status: TaskStatus, waiting_for: str = "") -> Task | None:
        """The task in its new status, or None when nothing changes. The finish date is written when it becomes done
        and removed when it is reopened; "đang chờ" only lives while waiting."""
        waiting = waiting_for.strip() if status == TaskStatus.WAITING else ""
        ensure_length("Đang chờ ai, chờ gì", waiting, WAITING_MAX)
        if task.status == status and task.waiting_for == waiting:
            return None
        completed = (task.completed_date or self.today) if status == TaskStatus.DONE else None
        return task.model_copy(update={"status": status, "waiting_for": waiting, "completed_date": completed})


def _plain(text: str) -> str:
    return strip_accents(text.strip()).casefold()
