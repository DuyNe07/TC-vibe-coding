"""UC-14: save a recurring declaration and create its tasks that are due to appear (BR-19)."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.recurring_business import RecurringBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.recurring_dto import SaveRecurringRequest
from backend.features.so_tasks.exceptions import RecurringNotFoundError
from backend.features.so_tasks.models.checks import RecurringValues
from backend.features.so_tasks.repositories.master_repositories import RecurringTaskRepository
from backend.features.so_tasks.repositories.task_repositories import TaskRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class SaveRecurringService(BaseService[SaveRecurringRequest, MessageResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: SaveRecurringRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        repository, business = RecurringTaskRepository(), RecurringBusiness(board)
        stored = None
        if request.recurring_id:
            stored = repository.get(request.recurring_id)
            if stored is None:
                raise RecurringNotFoundError()
        values = RecurringValues(**request.model_dump(exclude={"recurring_id"}))
        business.ensure_values(values, stored)
        item = repository.save(business.to_entity(values, stored))
        tasks = business.all_missing([item])
        TaskRepository().save_many(tasks)
        self.logger.info("UC-14 declaration %s saved, %s tasks created", item.id, len(tasks))
        message = "Đã lưu việc định kỳ." + (f" Đã tạo {len(tasks)} việc." if tasks else "")
        return MessageResponse(message=message, count=len(tasks))
