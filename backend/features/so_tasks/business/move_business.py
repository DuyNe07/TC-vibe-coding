"""Date history (BR-15) and undoing the last move (BR-16)."""

import datetime as dt
from collections import Counter
from collections.abc import Iterable, Mapping

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.so_tasks.models.checks import UndoCheck, Viewer
from backend.features.so_tasks.models.entities import DateChange, Task, TaskStep
from backend.features.so_tasks.models.enums import DateKind


class UndoRule(BaseBusinessRule[UndoCheck]):
    code = "BR-16"
    message = "Không có lần dời nào để hoàn tác, hoặc ngày của việc đã được đổi tiếp."

    def is_satisfied_by(self, target: UndoCheck) -> bool:
        return bool(target.changes) and all(
            change.task_id in target.tasks
            and target.latest.get(change.step_id or change.task_id) == change.id
            and self._is_untouched(change, target)
            for change in target.changes
        )

    @staticmethod
    def _is_untouched(change: DateChange, target: UndoCheck) -> bool:
        if change.step_id is None:
            if any(s.task_id == change.task_id and s.planned_date is not None for s in target.steps.values()):
                return False  # its dates come from the steps now (BR-46)
            moved: Task | TaskStep | None = target.tasks[change.task_id]
        else:
            moved = target.steps.get(change.step_id)
        return moved is not None and (moved.planned_date, moved.start_time) == (change.new_date, change.new_time)


class MoveBusiness(BaseBusiness[UndoCheck]):
    def rules(self) -> tuple[UndoRule]:
        return (UndoRule(),)

    def move_counts(self, changes: Iterable[DateChange]) -> dict[str, int]:
        """BR-15 moves per task: planned-date changes that were not undone; another hour of the same day is none."""
        counted = (c for c in changes if c.kind == DateKind.PLANNED and not c.is_undone and c.old_date != c.new_date)
        return dict(Counter(c.task_id for c in counted))

    def history(
        self, old: Task, new: Task, *, reason: str, viewer: Viewer, at: dt.datetime, batch: str
    ) -> list[DateChange]:
        """BR-15 one line for each of the two dates that changed."""
        pairs = (
            (DateKind.PLANNED, (old.planned_date, old.start_time), (new.planned_date, new.start_time)),
            (DateKind.DUE, (old.due_date, None), (new.due_date, None)),
        )
        return [
            DateChange(
                task_id=old.id, kind=kind, old_date=before[0], new_date=after[0], reason=reason.strip(),
                old_time=before[1], new_time=after[1],
                changed_by=viewer.username, changed_by_name=viewer.name, changed_at=at, batch=batch,
            )
            for kind, before, after in pairs
            if before != after
        ]  # fmt: skip

    def last_move(
        self,
        changes: Iterable[DateChange],
        tasks: Mapping[str, Task],
        username: str,
        today: dt.date,
        steps: Iterable[TaskStep] = (),
    ) -> UndoCheck:
        """BR-16 the latest move of this person made today and not undone yet (every task of that click)."""
        live = sorted(
            (c for c in changes if c.kind == DateKind.PLANNED and not c.is_undone),
            key=lambda c: (c.changed_at, c.created_at),
        )
        latest = {c.step_id or c.task_id: c.id for c in live}
        moved = [c for c in live if (c.old_date, c.old_time) != (c.new_date, c.new_time)]  # not a first day (BR-51)
        mine = [c for c in moved if c.changed_by == username and c.changed_at.date() == today]
        rows = [c for c in mine if c.batch == mine[-1].batch] if mine else []
        return UndoCheck(
            changes=rows,
            tasks={c.task_id: tasks[c.task_id] for c in rows if c.task_id in tasks},
            latest=latest,
            steps={s.id: s for s in steps if s.task_id in {c.task_id for c in rows}},
        )
