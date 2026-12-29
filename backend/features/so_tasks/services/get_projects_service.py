"""UC-10: the projects one may see and the tasks of the selected one (BR-07, BR-10, BR-17, BR-39)."""

import datetime as dt

from backend.core.base import BaseService, stamp_of
from backend.features.so_tasks.builders.list_builders import ProjectsResponseBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.project_business import ProjectBusiness
from backend.features.so_tasks.dto.project_dto import GetProjectsRequest, ProjectsResponse
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class GetProjectsService(BaseService[GetProjectsRequest, ProjectsResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: GetProjectsRequest) -> ProjectsResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        business = ProjectBusiness(board)
        visible = business.visible(team_view=request.team_view)
        listed = [p for p in visible if request.status is None or p.status == request.status]
        selected = next((p for p in visible if p.id == request.project_id), None)
        self.logger.info("UC-10 %s of %s visible projects", len(listed), len(visible))
        return ProjectsResponseBuilder(
            board.options(),
            [business.view(p) for p in listed],
            business.view(selected) if selected else None,
            board.views(business.tasks_of(selected)) if selected else [],
            business.timeline(selected, request.first_week) if selected else None,
            board.risks(business.tasks_of(selected)) if selected else [],
            stamp_of(business.tasks_of(selected)) if selected else "",
        ).build()
