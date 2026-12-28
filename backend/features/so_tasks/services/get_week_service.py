"""UC-09: the week table, one row per person, and the month when asked (BR-07, BR-10, BR-23, BR-33, BR-53)."""

import calendar
import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.builders.task_builders import WeekResponseBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.week_business import WeekBusiness
from backend.features.so_tasks.constants import NOT_A_MEMBER
from backend.features.so_tasks.dto.week_dto import GetWeekRequest, WeekResponse
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class GetWeekService(BaseService[GetWeekRequest, WeekResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: GetWeekRequest) -> WeekResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        business = WeekBusiness(board)
        week = business.week(request.any_day or self.today, request.category, request.member_id)
        month = business.month(request.month, request.category, request.member_id) if request.month else None
        notice = "" if board.viewer.is_manager or board.viewer.member_id else NOT_A_MEMBER
        self.logger.info("UC-09 week of %s: %s rows", week.monday, len(week.rows))
        overtime = []
        if request.overtime_month:
            board.ensure_reader(team_view=True)
            first = request.overtime_month.replace(day=1)
            last = first.replace(day=calendar.monthrange(first.year, first.month)[1])
            overtime = board.overtime_views(first, last)
        return WeekResponseBuilder(board.options(), week, notice, month, overtime).build()
