"""UC-21: save the complete holiday list (BR-04, BR-27), or one day of overtime (BR-53). Tasks stay as they are."""

import datetime as dt

from backend.core.base import BaseService, ensure_unchanged
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.overtime_business import OvertimeBusiness
from backend.features.so_tasks.business.settings_business import HolidayBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.settings_dto import SaveHolidaysRequest
from backend.features.so_tasks.models.checks import HolidayRow, OvertimeValues
from backend.features.so_tasks.repositories.master_repositories import HolidayRepository, OvertimeRepository
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, vietnam_today


class SaveHolidaysService(BaseService[SaveHolidaysRequest, MessageResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: SaveHolidaysRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        if request.overtime is not None or request.removed_overtime:
            return self._overtime(board, request)
        board.ensure_manager()
        ensure_unchanged(request.data_stamp, board.data.holidays)
        rows = [HolidayRow(id=row.id, day=row.date, name=row.name or "") for row in request.rows]
        saved, removed = HolidayBusiness().changed(rows, board.data.holidays)
        repository = HolidayRepository()
        for holiday_id in removed:
            repository.delete(holiday_id)
        repository.save_many(saved)
        self.logger.info("UC-21 %s holidays saved, %s removed", len(saved), len(removed))
        return MessageResponse(message="Đã lưu ngày nghỉ.", count=len(saved) + len(removed))

    def _overtime(self, board: BoardBusiness, request: SaveHolidaysRequest) -> MessageResponse:
        """BR-53 the holidays are not touched."""
        business, repository = OvertimeBusiness(board), OvertimeRepository()
        if request.removed_overtime:
            item = business.removable(request.removed_overtime)
            repository.delete(item.id)
            self.logger.info("UC-21 overtime %s removed by %s", item.id, board.viewer.username)
            return MessageResponse(message=f"Đã bỏ tăng ca ngày {item.date:%d/%m/%Y}.", count=1)
        typed = request.overtime
        if typed.id:
            ensure_unchanged(typed.data_stamp, [o for o in board.data.overtime if o.id == typed.id])
        values = OvertimeValues(**typed.model_dump(exclude={"date", "data_stamp"}), day=typed.date)
        item = repository.save(business.changed(values))
        self.logger.info("UC-21 overtime %s of member %s saved by %s", item.id, item.member_id, board.viewer.username)
        return MessageResponse(message=f"Đã lưu tăng ca ngày {item.date:%d/%m/%Y}.", count=1)
