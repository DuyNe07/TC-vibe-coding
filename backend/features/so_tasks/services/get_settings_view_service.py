"""UC-19: members and holidays (BR-04)."""

import datetime as dt

from backend.core.base import BaseService, EmptyRequest
from backend.features.so_tasks.builders.list_builders import SettingsResponseBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness, sort_members
from backend.features.so_tasks.dto.settings_dto import SettingsResponse
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class GetSettingsViewService(BaseService[EmptyRequest, SettingsResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: EmptyRequest) -> SettingsResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        members = sort_members(board.data.members)
        holidays = sorted(board.data.holidays, key=lambda h: h.date)
        self.logger.info("UC-19 %s members, %s holidays", len(members), len(holidays))
        return SettingsResponseBuilder(members, holidays).build()
