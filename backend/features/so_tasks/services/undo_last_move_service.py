"""UC-06: give the tasks of my last move of today their old planned date back (BR-16)."""

import datetime as dt

from backend.core.base import BaseService, EmptyRequest
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.move_business import MoveBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.repositories.task_repositories import DateChangeRepository, TaskRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class UndoLastMoveService(BaseService[EmptyRequest, MessageResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: EmptyRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        business = MoveBusiness()
        last = business.last_move(board.data.changes, board.tasks, board.viewer.username, self.today)
        business.ensure_valid(last)
        restored = []
        for change in last.changes:
            task = last.tasks[change.task_id]
            board.ensure_editable(task, ["planned_date"])
            restored.append(task.model_copy(update={"planned_date": change.old_date}))
        TaskRepository().save_many(restored)
        # no new history line: the undone ones are marked, so the number of moves goes back too (BR-15)
        DateChangeRepository().save_many([c.model_copy(update={"is_undone": True}) for c in last.changes])
        self.logger.info("UC-06 %s undid a move of %s tasks", board.viewer.username, len(restored))
        return MessageResponse(message=f"Đã trả lại ngày cũ cho {len(restored)} việc.", count=len(restored))
