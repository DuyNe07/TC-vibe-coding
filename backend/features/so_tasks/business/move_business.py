"""Date history (BR-15) and undoing the last move (BR-16)."""

import datetime as dt
from collections import Counter
from collections.abc import Iterable, Mapping

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.so_tasks.models.checks import UndoCheck, Viewer
from backend.features.so_tasks.models.entities import DateChange, Task
from backend.features.so_tasks.models.enums import DateKind


class UndoRule(BaseBusinessRule[UndoCheck]):
    code = "BR-16"
    message = "Không có lần dời nào để hoàn tác, hoặc ngày của việc đã được đổi tiếp."

    def is_satisfied_by(self, target: UndoCheck) -> bool:
        return bool(target.changes) and all(
            change.task_id in target.tasks
            and target.latest.get(change.task_id) == change.id
            and target.tasks[change.task_id].planned_date == change.new_date
            for change in target.changes
        )


class MoveBusiness(BaseBusiness[UndoCheck]):
    def rules(self) -> tuple[UndoRule]:
        return (UndoRule(),)

    def move_counts(self, changes: Iterable[DateChange]) -> dict[str, int]:
        """BR-15 moves per task: planned-date changes that were not undone."""
        return dict(Counter(c.task_id for c in changes if c.kind == DateKind.PLANNED and not c.is_undone))

    def history(
        self, old: Task, new: Task, *, reason: str, viewer: Viewer, at: dt.datetime, batch: str
    ) -> list[DateChange]:
        """BR-15 one line for each of the two dates that changed."""
        pairs = (
            (DateKind.PLANNED, old.planned_date, new.planned_date),
            (DateKind.DUE, old.due_date, new.due_date),
        )
        return [
            DateChange(
                task_id=old.id, kind=kind, old_date=before, new_date=after, reason=reason.strip(),
                changed_by=viewer.username, changed_by_name=viewer.name, changed_at=at, batch=batch,
            )
            for kind, before, after in pairs
            if before != after
        ]  # fmt: skip

    def last_move(
        self, changes: Iterable[DateChange], tasks: Mapping[str, Task], username: str, today: dt.date
    ) -> UndoCheck:
        """BR-16 the latest move of this person made today and not undone yet (every task of that click)."""
        live = sorted(
            (c for c in changes if c.kind == DateKind.PLANNED and not c.is_undone),
            key=lambda c: (c.changed_at, c.created_at),
        )
        latest = {c.task_id: c.id for c in live}
        mine = [c for c in live if c.changed_by == username and c.changed_at.date() == today]
        rows = [c for c in mine if c.batch == mine[-1].batch] if mine else []
        return UndoCheck(
            changes=rows, tasks={c.task_id: tasks[c.task_id] for c in rows if c.task_id in tasks}, latest=latest
        )
