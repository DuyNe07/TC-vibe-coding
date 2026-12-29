"""UC-02: add a task (BR-01, BR-02, BR-03, BR-05, BR-06, BR-22, BR-42, BR-45 .. BR-47, BR-50, BR-54, BR-55)."""

import datetime as dt
from uuid import uuid4

from backend.core.base import BaseService
from backend.features.so_tasks.builders.task_builders import TaskValuesBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.schedule_business import ScheduleBusiness
from backend.features.so_tasks.business.step_business import StepBusiness
from backend.features.so_tasks.business.task_edit_business import TaskEditBusiness
from backend.features.so_tasks.constants import NOT_A_MEMBER
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.task_dto import AddTaskRequest
from backend.features.so_tasks.exceptions import NotAMemberError
from backend.features.so_tasks.models.checks import PartMove, StepChanges, StepValues
from backend.features.so_tasks.models.views import Draft
from backend.features.so_tasks.repositories.task_repositories import (
    DateChangeRepository,
    TaskRepository,
    TaskStepRepository,
)
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, moment_on, vietnam_today


class AddTaskService(BaseService[AddTaskRequest, MessageResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: AddTaskRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        viewer = board.viewer
        if viewer.member_id is None and not viewer.is_manager:
            raise NotAMemberError(NOT_A_MEMBER)
        now, editing = moment_on(self.today), TaskEditBusiness(board)
        task = editing.given(editing.new_task(TaskValuesBuilder(request, viewer.member_id).build()), None, now)
        start = Draft(tasks={task.id: task})
        if request.steps:
            changes = StepChanges(edits=[StepValues(**s.model_dump(exclude={"id"})) for s in request.steps])
            added = StepBusiness(board.after(start)).change(task, changes, now).saved
            start = Draft(tasks={task.id: task}, steps={s.id: s for s in added})
            ScheduleBusiness(board).ensure_reasons(start, request.reason)
        moves = [PartMove(**m.model_dump()) for m in request.adjustments]
        draft = ScheduleBusiness(board).settled(start, moves, request.reason, allow_clash=request.allow_clash)
        if draft.steps:  # first: a task is never without its steps
            TaskStepRepository().save_many(draft.steps.values())
        TaskRepository().add(draft.tasks[task.id])
        others = [t for t in draft.tasks.values() if t.id != task.id]
        if others or draft.steps:  # the tasks in the way, moved in the same click (BR-47)
            TaskRepository().save_many(others)
            batch = uuid4().hex
            history = ScheduleBusiness(board).draft_history(draft, reason=request.reason, at=now, batch=batch)
            DateChangeRepository().save_many(history)
        self.logger.info("UC-02 task %s added by %s for member %s", task.id, viewer.username, task.assignee_id)
        return MessageResponse(message="Đã thêm việc.", count=1)
