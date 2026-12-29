"""UC-23: take a link off a task (BR-29); the file it points to is not touched."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.business.access_business import LinkAccessRule
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.task_dto import RemoveLinkRequest
from backend.features.so_tasks.exceptions import LinkNotFoundError
from backend.features.so_tasks.models.checks import LinkAccess
from backend.features.so_tasks.repositories.task_repositories import TaskLinkRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class RemoveLinkService(BaseService[RemoveLinkRequest, MessageResponse]):
    exclusive = (TaskLinkRepository,)

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: RemoveLinkRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        repository = TaskLinkRepository()
        link = repository.get(request.link_id)
        if link is None:
            raise LinkNotFoundError()
        LinkAccessRule().check(LinkAccess(viewer=board.viewer, link=link))
        repository.delete(link.id)
        self.logger.info("UC-23 link %s removed by %s", link.id, board.viewer.username)
        return MessageResponse(message="Đã gỡ đường dẫn.", count=1)
