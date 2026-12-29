"""UC-12: save the plan table of a project, every row or none (BR-01, BR-03, BR-05, BR-13, BR-15, BR-22, BR-39)."""

import datetime as dt
from uuid import uuid4

from backend.core.base import BaseService, ensure_unchanged
from backend.features.so_tasks.builders.task_builders import PlanRowBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.move_business import MoveBusiness
from backend.features.so_tasks.business.plan_business import PlanBusiness
from backend.features.so_tasks.business.project_business import ProjectBusiness
from backend.features.so_tasks.business.task_edit_business import TaskEditBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.project_dto import SaveProjectPlanRequest
from backend.features.so_tasks.exceptions import ProjectNotFoundError
from backend.features.so_tasks.repositories.task_repositories import DateChangeRepository, TaskRepository
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, moment_on, vietnam_today


class SaveProjectPlanService(BaseService[SaveProjectPlanRequest, MessageResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: SaveProjectPlanRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        project = board.projects.get(request.project_id)
        if project is None:
            board.ensure_manager()
            raise ProjectNotFoundError()
        ProjectBusiness(board).ensure_planner(project)
        ensure_unchanged(request.data_stamp, ProjectBusiness(board).tasks_of(project))
        rows = [
            PlanRowBuilder(row, request.project_id, board.tasks.get(row.task_id or "")).build() for row in request.rows
        ]
        added, edited = PlanBusiness(board).plan(request.project_id, rows, request.reason)
        batch, now = uuid4().hex, moment_on(self.today)
        history = [
            change
            for old, new in edited
            for change in MoveBusiness().history(
                old, new, reason=request.reason, viewer=board.viewer, at=now, batch=batch
            )
        ]
        editing = TaskEditBusiness(board)
        given = [editing.given(new, old, now) for old, new in [*((None, t) for t in added), *edited]]  # BR-55
        TaskRepository().save_many(given)
        if history:
            DateChangeRepository().save_many(history)
        self.logger.info("UC-12 project %s: %s added, %s changed", request.project_id, len(added), len(edited))
        return MessageResponse(
            message=f"Đã lưu kế hoạch: thêm {len(added)} việc, sửa {len(edited)} việc.", count=len(added) + len(edited)
        )
