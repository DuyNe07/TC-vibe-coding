"""UC-11: add or change a project (BR-04, BR-18)."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.project_business import ProjectBusiness
from backend.features.so_tasks.dto.project_dto import SaveProjectRequest, SaveProjectResponse
from backend.features.so_tasks.exceptions import ProjectNotFoundError
from backend.features.so_tasks.models.checks import ProjectChange
from backend.features.so_tasks.repositories.master_repositories import ProjectRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class SaveProjectService(BaseService[SaveProjectRequest, SaveProjectResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: SaveProjectRequest) -> SaveProjectResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        stored = None
        if request.project_id:
            stored = board.projects.get(request.project_id)
            if stored is None:
                raise ProjectNotFoundError()
        values = ProjectChange(**request.model_dump(exclude={"project_id"}))
        project = ProjectRepository().save(ProjectBusiness(board).changed(values, stored))
        self.logger.info("UC-11 project %s saved (%s)", project.id, project.status.name)
        return SaveProjectResponse(message="Đã lưu dự án.", project_id=project.id)
