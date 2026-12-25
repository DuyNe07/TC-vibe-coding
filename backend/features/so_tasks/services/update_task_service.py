"""UC-03: change a task and its steps; only what changes needs the right to edit (BR-08, BR-42, BR-43)."""

import datetime as dt
from uuid import uuid4

from backend.core.base import BaseService
from backend.features.so_tasks.builders.task_builders import TaskValuesBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.move_business import MoveBusiness
from backend.features.so_tasks.business.step_business import StepBusiness
from backend.features.so_tasks.business.task_edit_business import TaskEditBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.task_dto import UpdateTaskRequest
from backend.features.so_tasks.models.checks import StepChanges, StepValues
from backend.features.so_tasks.models.entities import Task, TaskNote
from backend.features.so_tasks.models.views import StepSaving
from backend.features.so_tasks.repositories.task_repositories import (
    DateChangeRepository,
    TaskNoteRepository,
    TaskRepository,
    TaskStepRepository,
)
from backend.features.so_tasks.repositories.workspace_data import load_workspace, moment_on, vietnam_today


class UpdateTaskService(BaseService[UpdateTaskRequest, MessageResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: UpdateTaskRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        business = TaskEditBusiness(board)
        task = board.task_or_raise(request.task_id)
        values = TaskValuesBuilder(request).build()
        changed = business.changed(task, values)
        steps = StepChanges(
            edits=[StepValues(**s.model_dump()) for s in request.steps],
            removed=request.removed_steps,
            done=request.steps_done,
        )
        has_steps = steps != StepChanges()
        board.ensure_editable(task, changed | {"steps"} if has_steps else changed)
        business.raise_if_any(business.violations(values, changed, task))
        new = business.edited(task, values) if changed else task
        if changed:
            business.ensure_reason(new, changed, request.reason)
        saving = StepBusiness(board).change(new, steps, moment_on(self.today)) if has_steps else None
        if changed:
            history = MoveBusiness().history(
                task, new, reason=request.reason, viewer=board.viewer, at=moment_on(self.today), batch=uuid4().hex
            )
            TaskRepository().save(new)
            if history:
                DateChangeRepository().save_many(history)
        if saving is not None:
            self._save_steps(board, new, steps, saving)
        self.logger.info("UC-03 task %s by %s: changed %s", task.id, board.viewer.username, sorted(changed))
        return MessageResponse(message="Đã lưu thay đổi.", count=1 if changed or has_steps else 0)

    def _save_steps(self, board: BoardBusiness, task: Task, changes: StepChanges, saving: StepSaving) -> None:
        repository = TaskStepRepository()
        if saving.saved:
            repository.save_many(saving.saved)
        for step_id in saving.removed:
            repository.delete(step_id)
        started = StepBusiness(board).started(task, changes)
        if started is not None:
            TaskRepository().save(started)
        if saving.lines:
            TaskNoteRepository().save_many(
                TaskNote(
                    task_id=task.id,
                    author=board.viewer.name,
                    author_username=board.viewer.username,
                    written_at=moment_on(self.today),
                    content=line,
                    is_auto=True,
                )
                for line in saving.lines
            )
        self.logger.info("UC-03 task %s: %s steps saved, %s removed", task.id, len(saving.saved), len(saving.removed))
