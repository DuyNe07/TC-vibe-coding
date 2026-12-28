"""Tables of the tasks and of what hangs on a task (steps, notes, date history, links)."""

from backend.core.base import SqlRepository
from backend.features.so_tasks.models.entities import DateChange, Task, TaskLink, TaskNote, TaskStep


class TaskRepository(SqlRepository[Task]):
    pass


class TaskStepRepository(SqlRepository[TaskStep]):
    pass


class TaskNoteRepository(SqlRepository[TaskNote]):
    def of_task(self, task_id: str) -> list[TaskNote]:
        """Newest first."""
        return sorted(self.find_by(task_id=task_id), key=lambda n: (n.written_at, n.created_at), reverse=True)


class DateChangeRepository(SqlRepository[DateChange]):
    def of_task(self, task_id: str) -> list[DateChange]:
        """Newest first."""
        return sorted(self.find_by(task_id=task_id), key=lambda c: (c.changed_at, c.created_at), reverse=True)


class TaskLinkRepository(SqlRepository[TaskLink]):
    def of_task(self, task_id: str) -> list[TaskLink]:
        """In the order they were added."""
        return sorted(self.find_by(task_id=task_id), key=lambda x: (x.added_at, x.created_at))
