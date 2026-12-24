"""UC-07: write a note on a task one may see (BR-07). Notes are never changed or removed."""

import datetime as dt

from backend.core.base import BaseService
from backend.core.exceptions import InvalidInputError
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.task_rules import ensure_length
from backend.features.so_tasks.constants import NOTE_MAX
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.task_dto import AddNoteRequest
from backend.features.so_tasks.models.entities import TaskNote
from backend.features.so_tasks.repositories.task_repositories import TaskNoteRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, moment_on, vietnam_today


class AddNoteService(BaseService[AddNoteRequest, MessageResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: AddNoteRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        task = board.visible_task(request.task_id)
        if not request.content:
            raise InvalidInputError("Hãy nhập nội dung ghi chú.")
        ensure_length("Ghi chú", request.content, NOTE_MAX)
        TaskNoteRepository().add(
            TaskNote(
                task_id=task.id,
                author=board.viewer.name,
                author_username=board.viewer.username,
                written_at=moment_on(self.today),
                content=request.content,
            )
        )
        self.logger.info("UC-07 note on task %s by %s", task.id, board.viewer.username)
        return MessageResponse(message="Đã gửi ghi chú.", count=1)
