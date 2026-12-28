"""UC-13: the recurring declarations and their next deadline (BR-19, BR-37, BR-38, BR-44, BR-56), and the prepared mails (BR-59)."""

import datetime as dt

from backend.core.base import BaseService, EmptyRequest
from backend.features.so_tasks.builders.list_builders import RecurringListBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.email_business import EmailBusiness
from backend.features.so_tasks.business.recurring_business import RecurringBusiness
from backend.features.so_tasks.dto.recurring_dto import ListRecurringRequest, RecurringListResponse
from backend.features.so_tasks.models.entities import RecurringTask
from backend.features.so_tasks.models.enums import RepeatKind, Weekday
from backend.features.so_tasks.models.views import RecurringView, TemplateView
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
                    access=business.access(item),
                    self_made=business.is_self_made(item),
                )
                for item in items
            ],
            self._templates(board, items),
        ).build()

    def _templates(self, board: BoardBusiness, items: list[RecurringTask]) -> list[TemplateView]:
        business, recurring = EmailBusiness(board), RecurringBusiness(board)
        views = []
        for template in sorted(board.data.templates, key=lambda t: (not t.is_active, t.name.casefold())):
            day = recurring.next_mail_day(items, template.id) or board.calendar.on_or_after(self.today)
            used = [i for i in items if i.is_active and any(s.template_id == template.id for s in i.steps)]
            views.append(
                TemplateView(
                    template=template,
                    can_edit=business.may_edit(template),
                    used_by=len(used),
                    preview_day=day,
                    preview=business.filled(template, None, day),
                )
            )
        return views


def _order(item: RecurringTask) -> tuple[int, int, str]:
    """Monthly ones by day, then by working day of the month, then weekly ones by weekday."""
    due = {
        RepeatKind.MONTHLY: item.due_day,
        RepeatKind.WORKING_DAY: item.due_working_day,
        RepeatKind.WEEKLY: list(Weekday).index(item.due_weekday) if item.due_weekday else 0,
    }
    return list(due).index(item.kind), due[item.kind], item.title.casefold()
