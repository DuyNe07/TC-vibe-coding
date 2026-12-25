"""Moving dates (UC-05) and saving the plan table of a project (UC-12): all rows or none."""

import datetime as dt
from collections.abc import Mapping

from backend.core.base import BaseBusiness, RuleViolation
from backend.core.exceptions import InvalidInputError
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.row_errors import RowErrorBusiness
from backend.features.so_tasks.business.task_edit_business import TaskEditBusiness
from backend.features.so_tasks.business.task_rules import MovableRule, ReasonRule
from backend.features.so_tasks.exceptions import ReasonRequiredError
from backend.features.so_tasks.models.checks import PlanRow
from backend.features.so_tasks.models.entities import Task
from backend.features.so_tasks.models.enums import MoveMode


class PlanBusiness(BaseBusiness[Task]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board
        self.edit = TaskEditBusiness(board)

    # ---- UC-05 ----
    def moved(
        self, mode: MoveMode, tasks: list[Task], target: dt.date | None, dates: Mapping[str, dt.date], reason: str
    ) -> list[Task]:
        """The tasks with their new planned date (only those whose date really changes)."""
        result = []
        for task in tasks:
            new_date = dates[task.id] if mode == MoveMode.EACH else self._new_date(mode, task, target)
            if mode == MoveMode.EACH and new_date == task.planned_date:
                continue  # a row of the table nobody touched
            self.board.ensure_editable(task, ["planned_date"])
            MovableRule().check(task)
            if new_date != task.planned_date:
                self.board.calendar.ensure_valid(new_date)
                result.append(task.model_copy(update={"planned_date": new_date}))
        for task in result:  # last: everything else is right, only the reason may be missing
            ReasonRule().check(self.edit.span(task, reason))
        return result

    def _new_date(self, mode: MoveMode, task: Task, target: dt.date | None) -> dt.date:
        """BR-12."""
        if mode != MoveMode.PICK_DATE:
            return self.board.calendar.step(mode, task.planned_date)
        if target is None:
            raise InvalidInputError("Hãy chọn ngày mới.")
        return target

    # ---- UC-12 ----
    def plan(self, project_id: str, rows: list[PlanRow], reason: str) -> tuple[list[Task], list[tuple[Task, Task]]]:
        """New tasks and (old, new) pairs of the changed ones; raises ``RowErrors`` or ``ReasonRequiredError``."""
        errors, need_reason = RowErrorBusiness(), RowErrorBusiness()
        added: list[Task] = []
        edited: list[tuple[Task, Task]] = []
        seen: set[str] = set()
        for number, row in enumerate(rows, start=1):
            if row.task_id is None:
                if row.is_blank:
                    continue
                violations = self.edit.violations(row.values, frozenset(type(row.values).model_fields))
                errors.add(number, violations)
                if not violations:
                    added.append(self.edit.build(row.values))
                continue
            task = self.board.tasks.get(row.task_id)
            if task is None or task.project_id != project_id or task.id in seen:
                errors.add(number, [RuleViolation(rule_code="INPUT", message="Không tìm thấy việc này trong dự án.")])
                continue
            seen.add(task.id)
            if not task.is_open:
                continue  # finished and cancelled tasks stay as they are
            values = row.values.model_copy(update={"description": task.description})
            changed = self.edit.changed(task, values)
            violations = self.edit.violations(values, changed, task)
            if changed and (refused := self.board.edit_violation(task, changed)):
                violations.append(refused)  # BR-39 the row of a Trưởng phòng / Trưởng team
            errors.add(number, violations)
            if violations or not changed:
                continue
            new = self.edit.edited(task, values)
            edited.append((task, new))
            if "planned_date" in changed:
                missing = ReasonRule().evaluate(self.edit.span(new, reason))
                need_reason.add(number, [missing] if missing else [])
        errors.raise_if_any()
        need_reason.raise_if_any(ReasonRequiredError)
        return added, edited
