"""UC-16: the numbers of the team for a period (BR-10, BR-20, BR-21, BR-37)."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.builders.overview_builders import OverviewResponseBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.overview_business import OverviewBusiness
from backend.features.so_tasks.dto.overview_dto import OverviewRequest, OverviewResponse
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class GetOverviewService(BaseService[OverviewRequest, OverviewResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: OverviewRequest) -> OverviewResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_reader(team_view=request.team_view)
        overview = OverviewBusiness(board).overview(
            request.date_from, request.date_to, request.member_id, request.category
        )
        self.logger.info("UC-16 %s .. %s: %s tasks", overview.date_from, overview.date_to, overview.team.total)
        return OverviewResponseBuilder(board.options(), overview).build()
