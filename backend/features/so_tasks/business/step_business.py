"""Steps of a task (BR-42) and the lines they write in its progress log (BR-43)."""

import datetime as dt
from collections.abc import Iterable

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.constants import STEP_TITLE_MAX, STEP_TITLE_MIN, STEPS_PER_TASK
from backend.features.so_tasks.exceptions import StepNotFoundError, StepsLeftError
from backend.features.so_tasks.models.checks import StepChanges, StepCheck, StepValues
from backend.features.so_tasks.models.entities import Task, TaskStep
from backend.features.so_tasks.models.enums import TaskStatus
from backend.features.so_tasks.models.views import StepSaving, StepView


class StepRule(BaseBusinessRule[StepCheck]):
    code = "BR-42"
    message = (
        "Mỗi bước phải có tên từ 2 đến 200 ký tự, người làm thuộc nhóm làm việc này; "
        f"mỗi việc tối đa {STEPS_PER_TASK} bước."
    )
    field = "steps"

    def is_satisfied_by(self, target: StepCheck) -> bool:
        return (
            STEP_TITLE_MIN <= len(target.title.strip()) <= STEP_TITLE_MAX
            and target.knows_assignee
            and target.total <= STEPS_PER_TASK
        )


class OpenForStepsRule(BaseBusinessRule[Task]):
    code = "BR-42"
    message = "Việc đã xong hoặc đã hủy. Hãy mở lại việc trước khi sửa các bước."
    field = "steps"

    def is_satisfied_by(self, target: Task) -> bool:
        return target.is_open


class StepsLeftRule(BaseBusinessRule[tuple[Task, int]]):
    code = "BR-42"
    message = "Việc còn bước chưa xong."
    field = "status"

    def is_satisfied_by(self, target: tuple[Task, int]) -> bool:
        return target[1] == 0

    def describe_violation(self, target: tuple[Task, int]) -> str:
        return f'Việc "{target[0].title}" còn {target[1]} bước chưa xong.'


class StepBusiness(BaseBusiness[StepCheck]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def rules(self) -> tuple[StepRule]:
        return (StepRule(),)

    def change(self, task: Task, changes: StepChanges, now: dt.datetime) -> StepSaving:
        """BR-42 what to store; only the steps named in ``changes`` are touched, so two people never undo each other."""
        OpenForStepsRule().check(task)
        before = {s.id: s for s in self.board.steps_of(task.id)}
        if set(changes.removed) - set(before):
            raise StepNotFoundError()
        kept = {i: s for i, s in before.items() if i not in changes.removed}
        added: list[TaskStep] = []
        last = max((s.position for s in kept.values()), default=0)
        total = len(kept) + sum(e.id is None for e in changes.edits)
        for values in changes.edits:
            old = self._step(kept, values.id) if values.id else None
            same_person = old is not None and values.assignee_id == old.assignee_id
            self.ensure_valid(
                StepCheck(
                    title=values.title,
                    knows_assignee=not values.assignee_id or same_person or values.assignee_id in task.people,
                    total=total if old is None else 1,
                )
            )
            if old is None:
                last += 1
                added.append(self._new(task, values, last))
            else:
                kept[old.id] = old.model_copy(update=self._fields(values, old.position))
        lines = []
        for step_id, done in changes.done.items():
            step = self._step(kept, step_id)
            if step.is_done == done:
                continue  # a colleague was faster
            name = self.board.viewer.name if done else ""
            kept[step_id] = step.model_copy(update={"done_at": now if done else None, "done_by": name})
            lines.append(f'{"Xong bước" if done else "Bỏ đánh dấu xong bước"} "{step.title}"')
        saved = [s for i, s in kept.items() if s != before[i]]
        return StepSaving(saved=[*saved, *added], removed=changes.removed, lines=lines)

    def started(self, task: Task, changes: StepChanges) -> Task | None:
        """BR-42 the first tick starts the task; None = its status stays."""
        if task.status == TaskStatus.TODO and any(changes.done.values()):
            return self.board.day.with_status(task, TaskStatus.DOING)
        return None

    def ensure_finished(self, tasks: Iterable[Task]) -> None:
        """BR-42 asked before a task with open steps becomes done."""
        rule = StepsLeftRule()
        found = [rule.evaluate((t, sum(not s.is_done for s in self.board.steps_of(t.id)))) for t in tasks if t.is_open]
        violations = [v for v in found if v is not None]
        if violations:
            raise StepsLeftError(violations)

    def views(self, task: Task) -> list[StepView]:
        names = {m: self.board.members[m].full_name for m in task.people if m in self.board.members}
        return [
            StepView(
                **step.model_dump(include={"id", "title", "due_date", "done_by", "done_at"}),
                is_done=step.is_done,
                assignee_id=step.assignee_id if step.assignee_id in names else None,
                assignee_name=names.get(step.assignee_id or "", ""),
                is_late=not step.is_done and step.due_date is not None and step.due_date < self.board.today,
            )
            for step in self.board.steps_of(task.id)
        ]

    @staticmethod
    def _step(steps: dict[str, TaskStep], step_id: str) -> TaskStep:
        if step_id not in steps:
            raise StepNotFoundError()
        return steps[step_id]

    def _new(self, task: Task, values: StepValues, position: int) -> TaskStep:
        return TaskStep(task_id=task.id, **self._fields(values.model_copy(update={"position": None}), position))

    @staticmethod
    def _fields(values: StepValues, position: int) -> dict[str, object]:
        return {
            "title": values.title.strip(),
            "assignee_id": values.assignee_id or None,
            "due_date": values.due_date,
            "position": position if values.position is None else values.position,
        }
