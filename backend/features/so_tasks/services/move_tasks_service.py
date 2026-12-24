"""UC-05: move the planned date of the ticked tasks, all or none (BR-05, BR-08, BR-12 .. BR-15)."""

import datetime as dt
from uuid import uuid4

from backend.core.base import BaseService
from backend.core.exceptions import InvalidInputError
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.move_business import MoveBusiness
from backend.features.so_tasks.business.plan_business import PlanBusiness
from backend.features.so_tasks.dto.task_dto import MoveTasksRequest, MoveTasksResponse
from backend.features.so_tasks.models.enums import MoveMode
from backend.features.so_tasks.repositories.task_repositories import DateChangeRepository, TaskRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace, moment_on, vietnam_today


class MoveTasksService(BaseService[MoveTasksRequest, MoveTasksResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: MoveTasksRequest) -> MoveTasksResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        dates = {}
        for item in request.items if request.mode == MoveMode.EACH else ():
            if item.new_date is None:
                raise InvalidInputError("Hãy chọn ngày mới.")
            dates[item.task_id] = item.new_date
        tasks = board.selected(dates if request.mode == MoveMode.EACH else request.task_ids)
        moved = PlanBusiness(board).moved(request.mode, tasks, request.target_date, dates, request.reason)
        batch, now = uuid4().hex, moment_on(self.today)
        history = [
            change
            for new in moved
            for change in MoveBusiness().history(
                board.tasks[new.id], new, reason=request.reason, viewer=board.viewer, at=now, batch=batch
            )
        ]
        if moved:
            TaskRepository().save_many(moved)
            DateChangeRepository().save_many(history)
        after_due = sum(board.day.plan_after_due(t) for t in moved)
        self.logger.info(
            "UC-05 %s: %s of %s tasks moved, %s after due", request.mode.name, len(moved), len(tasks), after_due
        )
        message = f"Đã dời {len(moved)} việc." + (f" Có {after_due} việc nằm sau deadline." if after_due else "")
        return MoveTasksResponse(
            message=message,
            moved=len(moved),
            after_due=after_due,
            first_new_date=min((t.planned_date for t in moved), default=None),
        )
