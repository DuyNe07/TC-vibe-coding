"""UC-04: new status for the ticked tasks, all or none (BR-08, BR-09, BR-42)."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.business.access_business import CancelTaskRule
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.step_business import StepBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.task_dto import ChangeStatusRequest
from backend.features.so_tasks.models.enums import TaskStatus
from backend.features.so_tasks.repositories.task_repositories import TaskRepository
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, vietnam_today


class ChangeStatusService(BaseService[ChangeStatusRequest, MessageResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: ChangeStatusRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        tasks = board.selected(request.task_ids)
        changed = []
        for task in tasks:
            board.ensure_editable(task, ["status", "waiting_for"])
            new = board.day.with_status(task, request.status, request.waiting_for)
            if new is not None:
                CancelTaskRule().check(board.status_change(task, request.status))
                changed.append(new)
        if request.status == TaskStatus.DONE and not request.leave_steps:
            StepBusiness(board).ensure_finished(tasks)
        if changed:
            TaskRepository().save_many(changed)
        self.logger.info("UC-04 %s of %s tasks -> %s", len(changed), len(tasks), request.status.name)
        return MessageResponse(message=f"Đã đổi trạng thái {len(changed)} việc.", count=len(changed))
