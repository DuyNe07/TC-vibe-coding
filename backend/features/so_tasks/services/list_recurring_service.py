"""UC-13: the recurring declarations and their next deadline (BR-04, BR-19)."""

import datetime as dt

from backend.core.base import BaseService, EmptyRequest
from backend.features.so_tasks.builders.list_builders import RecurringListBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.recurring_business import RecurringBusiness
from backend.features.so_tasks.dto.recurring_dto import RecurringListResponse
from backend.features.so_tasks.models.views import RecurringView
from backend.features.so_tasks.repositories.master_repositories import RecurringTaskRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class ListRecurringService(BaseService[EmptyRequest, RecurringListResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: EmptyRequest) -> RecurringListResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        business = RecurringBusiness(board)
        items = sorted(RecurringTaskRepository().list_all(), key=lambda r: (r.due_day, r.title.casefold()))
        names = {m.id: m.full_name for m in board.data.members}
        self.logger.info("UC-13 %s recurring declarations", len(items))
        return RecurringListBuilder(
            board.options(),
            [
                RecurringView(
                    item=item,
                    assignee_name=names.get(item.assignee_id, ""),
                    next_due_date=business.next_due_date(item),
                )
                for item in items
            ],
        ).build()
