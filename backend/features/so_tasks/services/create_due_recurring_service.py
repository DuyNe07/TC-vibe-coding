"""UC-15: create the recurring tasks whose time has come (daily at 06:00, or a manager by hand; BR-19)."""

import datetime as dt

from backend.core.base import BaseService, EmptyRequest
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.recurring_business import RecurringBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.repositories.master_repositories import RecurringTaskRepository
from backend.features.so_tasks.repositories.task_repositories import TaskRepository, TaskStepRepository
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, vietnam_today


class CreateDueRecurringService(BaseService[EmptyRequest, MessageResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: EmptyRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        items = [r for r in RecurringTaskRepository().list_all() if r.is_active]
        business = RecurringBusiness(board)
        tasks = business.all_missing(items)
        TaskStepRepository().save_many(business.steps_of(items, tasks))  # first: a task is never without its steps
        TaskRepository().save_many(tasks)
        self.logger.info("UC-15 %s active declarations, %s tasks created", len(items), len(tasks))
        message = f"Đã tạo {len(tasks)} việc định kỳ." if tasks else "Chưa có việc định kỳ nào đến lúc tạo."
        return MessageResponse(message=message, count=len(tasks))
