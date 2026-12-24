"""UC-21: save the complete holiday list (BR-04, BR-27). Dates of existing tasks stay as they are."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.settings_business import HolidayBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.settings_dto import SaveHolidaysRequest
from backend.features.so_tasks.models.checks import HolidayRow
from backend.features.so_tasks.repositories.master_repositories import HolidayRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class SaveHolidaysService(BaseService[SaveHolidaysRequest, MessageResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: SaveHolidaysRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        rows = [HolidayRow(id=row.id, day=row.date, name=row.name or "") for row in request.rows]
        saved, removed = HolidayBusiness().changed(rows, board.data.holidays)
        repository = HolidayRepository()
        for holiday_id in removed:
            repository.delete(holiday_id)
        repository.save_many(saved)
        self.logger.info("UC-21 %s holidays saved, %s removed", len(saved), len(removed))
        return MessageResponse(message="Đã lưu ngày nghỉ.", count=len(saved) + len(removed))
