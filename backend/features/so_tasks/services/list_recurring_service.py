"""UC-13: the recurring declarations and their next deadline (BR-19, BR-37, BR-38, BR-44)."""

import datetime as dt

from backend.core.base import BaseService, EmptyRequest
from backend.features.so_tasks.builders.list_builders import RecurringListBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.recurring_business import RecurringBusiness
from backend.features.so_tasks.dto.recurring_dto import ListRecurringRequest, RecurringListResponse
from backend.features.so_tasks.models.entities import RecurringTask
from backend.features.so_tasks.models.enums import RepeatKind, Weekday
from backend.features.so_tasks.models.views import RecurringView
from backend.features.so_tasks.repositories.master_repositories import RecurringTaskRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class ListRecurringService(BaseService[EmptyRequest, RecurringListResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: EmptyRequest) -> RecurringListResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_reader(team_view=isinstance(request, ListRecurringRequest) and request.team_view)
        business = RecurringBusiness(board)
        items = sorted(RecurringTaskRepository().list_all(), key=_order)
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


def _order(item: RecurringTask) -> tuple[int, int, str]:
    """Monthly ones by day, then by working day of the month, then weekly ones by weekday."""
    due = {
        RepeatKind.MONTHLY: item.due_day,
        RepeatKind.WORKING_DAY: item.due_working_day,
        RepeatKind.WEEKLY: list(Weekday).index(item.due_weekday) if item.due_weekday else 0,
    }
    return list(due).index(item.kind), due[item.kind], item.title.casefold()
