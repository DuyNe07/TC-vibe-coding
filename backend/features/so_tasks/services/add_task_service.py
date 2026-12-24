"""UC-02: add a task (BR-01, BR-02, BR-03, BR-05, BR-06, BR-22)."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.builders.task_builders import TaskValuesBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.task_edit_business import TaskEditBusiness
from backend.features.so_tasks.constants import NOT_A_MEMBER
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.task_dto import AddTaskRequest
from backend.features.so_tasks.exceptions import NotAMemberError
from backend.features.so_tasks.repositories.task_repositories import TaskRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class AddTaskService(BaseService[AddTaskRequest, MessageResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: AddTaskRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        viewer = board.viewer
        if viewer.member_id is None and not viewer.is_manager:
            raise NotAMemberError(NOT_A_MEMBER)
        task = TaskEditBusiness(board).new_task(TaskValuesBuilder(request, viewer.member_id).build())
        TaskRepository().add(task)
        self.logger.info("UC-02 task %s added by %s for member %s", task.id, viewer.username, task.assignee_id)
        return MessageResponse(message="Đã thêm việc.", count=1)
