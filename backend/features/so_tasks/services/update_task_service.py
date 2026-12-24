"""UC-03: change a task; only the changed fields need the right to edit (BR-08)."""

import datetime as dt
from uuid import uuid4

from backend.core.base import BaseService
from backend.features.so_tasks.builders.task_builders import TaskValuesBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.move_business import MoveBusiness
from backend.features.so_tasks.business.task_edit_business import TaskEditBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.task_dto import UpdateTaskRequest
from backend.features.so_tasks.repositories.task_repositories import DateChangeRepository, TaskRepository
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
        board.ensure_editable(task, changed)
        business.raise_if_any(business.violations(values, changed, task))
        if changed:
            new = business.edited(task, values)
            business.ensure_reason(new, changed, request.reason)
            history = MoveBusiness().history(
                task, new, reason=request.reason, viewer=board.viewer, at=moment_on(self.today), batch=uuid4().hex
            )
            TaskRepository().save(new)
            if history:
                DateChangeRepository().save_many(history)
        self.logger.info("UC-03 task %s by %s: changed %s", task.id, board.viewer.username, sorted(changed))
        return MessageResponse(message="Đã lưu thay đổi.", count=1 if changed else 0)
