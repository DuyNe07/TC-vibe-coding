"""UC-22: add a link to a task (BR-07, BR-28, BR-29)."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.business.access_business import LinkAccessRule
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.link_business import LinkBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.task_dto import AddLinkRequest
from backend.features.so_tasks.models.checks import LinkAccess, LinkCheck
from backend.features.so_tasks.models.entities import TaskLink
from backend.features.so_tasks.repositories.task_repositories import TaskLinkRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, moment_on, vietnam_today


class AddLinkService(BaseService[AddLinkRequest, MessageResponse]):
    exclusive = (TaskLinkRepository,)

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: AddLinkRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        task = board.visible_task(request.task_id)
        LinkAccessRule().check(LinkAccess(viewer=board.viewer, task=task))
        repository = TaskLinkRepository()
        LinkBusiness().ensure_valid(
            LinkCheck(name=request.name, address=request.address, existing=len(repository.of_task(task.id)))
        )
        repository.add(
            TaskLink(
                task_id=task.id,
                name=request.name,
                address=request.address,
                added_by=board.viewer.username,
                added_by_name=board.viewer.name,
                added_at=moment_on(self.today),
            )
        )
        self.logger.info("UC-22 link added to task %s by %s", task.id, board.viewer.username)
        return MessageResponse(message="Đã thêm đường dẫn.", count=1)
