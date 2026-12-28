"""Steps of a task (BR-42) and the lines they write in its progress log (BR-43)."""

import datetime as dt
from collections.abc import Iterable
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.core.exceptions import BusinessRuleViolation, InvalidInputError
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.schedule_business import DayEndRule
from backend.features.so_tasks.business.task_rules import DurationRule, HoursRule, to_hours
from backend.features.so_tasks.constants import STEP_TITLE_MAX, STEP_TITLE_MIN, STEPS_PER_TASK
from backend.features.so_tasks.exceptions import StepNotFoundError, StepsLeftError
from backend.features.so_tasks.models.checks import StepChanges, StepCheck, StepValues
from backend.features.so_tasks.models.clock import WorkSpan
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


class EmailStepRule(BaseBusinessRule[tuple[TaskStep, bool]]):
    """(the step, the tick asked for)."""

    code = "BR-61"
    message = "Bước này xong khi email đã gửi. Hãy mở phần Email."
    field = "steps"

    def is_satisfied_by(self, target: tuple[TaskStep, bool]) -> bool:
        step, done = target
        return not step.email_id or step.is_done == done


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
            self._ensure_schedule(task, old, values)
            if old is None:
                last += 1
                added.append(self._new(task, values, last))
            else:
                kept[old.id] = old.model_copy(update=self._fields(values, old.position))
        lines = []
        for step_id, done in changes.done.items():
            step = self._step(kept, step_id)
            EmailStepRule().check((step, done))
            if step.is_done == done:
                continue  # a colleague was faster
            name = self.board.viewer.name if done else ""
            kept[step_id] = step.model_copy(update={"done_at": now if done else None, "done_by": name})
            lines.append(f'{"Xong bước" if done else "Bỏ đánh dấu xong bước"} "{step.title}"')
        saved = [s for i, s in kept.items() if s != before[i]]
        return StepSaving(saved=[*saved, *added], removed=changes.removed, lines=lines)

    def _ensure_schedule(self, task: Task, old: TaskStep | None, values: StepValues) -> None:
        """BR-05, BR-22, BR-45, BR-46, BR-50, BR-54 of the day, the start and the hours of one step."""
        HoursRule().check(to_hours(values.estimated_hours))
        if values.planned_date is None:
            if old is not None and old.email_id:
                raise InvalidInputError("Bước gửi email phải có ngày làm.")
            if values.start_time is not None:
                raise InvalidInputError("Hãy chọn ngày làm của bước trước khi chọn giờ bắt đầu.")
            return
        people = (values.assignee_id,) if values.assignee_id in task.people else task.people
        before = (old.planned_date, old.assignee_id) if old else None
        if before != (values.planned_date, values.assignee_id or None) and (
            refused := self.board.day_violation(people, values.planned_date)
        ):
            raise BusinessRuleViolation([refused])
        now = (values.planned_date, values.start_time, to_hours(values.estimated_hours))
        if old is None or now != (old.planned_date, old.start_time, old.estimated_hours):
            DurationRule().check((values.start_time, values.estimated_hours))
        if values.start_time is not None:
            DayEndRule().check(WorkSpan(start=values.start_time, hours=values.estimated_hours))

    def unplanned_hours(self, task: Task) -> float:
        """BR-46 hours of the steps left that have no day yet."""
        left = [s for s in self.board.steps_of(task.id) if not s.is_done and s.planned_date is None]
        return float(sum((s.estimated_hours for s in left if s.estimated_hours), Decimal(0)))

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
                **step.model_dump(
                    include={"id", "title", "due_date", "done_by", "done_at", "planned_date", "start_time"}
                ),
                estimated_hours=float(step.estimated_hours) if step.estimated_hours else None,
                time_text=_time_text(step),
                is_done=step.is_done,
                is_email=bool(step.email_id) and step.template_id in self.board.templates,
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
            "planned_date": values.planned_date,
            "start_time": values.start_time,
            "estimated_hours": to_hours(values.estimated_hours),
            "position": position if values.position is None else values.position,
        }


def _time_text(step: TaskStep) -> str:
    if step.start_time is None:
        return ""
    hours = float(step.estimated_hours) if step.estimated_hours else None
    return WorkSpan(start=step.start_time, hours=hours).text
