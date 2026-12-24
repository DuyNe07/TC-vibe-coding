"""UC-17: the overview as an Excel file, same filters and same numbers as the screen."""

import datetime as dt

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.so_tasks.builders.overview_builders import OverviewFileBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.overview_business import OverviewBusiness
from backend.features.so_tasks.dto.overview_dto import OverviewRequest
from backend.features.so_tasks.exceptions import NothingToExportError
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class ExportOverviewService(BaseService[OverviewRequest, FileDownloadDTO]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: OverviewRequest) -> FileDownloadDTO:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        overview = OverviewBusiness(board).overview(
            request.date_from, request.date_to, request.member_id, request.category
        )
        if not overview.tasks:
            raise NothingToExportError()
        self.logger.info("UC-17 exporting %s tasks", len(overview.tasks))
        return OverviewFileBuilder(overview).build()
