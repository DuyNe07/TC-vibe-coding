"""UC-06: give the tasks and steps of my last move of today their old day and start back (BR-16, BR-48)."""

import datetime as dt

from backend.core.base import BaseService, EmptyRequest
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.move_business import MoveBusiness
from backend.features.so_tasks.business.schedule_business import ScheduleBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.models.views import Draft
from backend.features.so_tasks.repositories.task_repositories import (
    DateChangeRepository,
    TaskRepository,
    TaskStepRepository,
)
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, vietnam_today


class UndoLastMoveService(BaseService[EmptyRequest, MessageResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: EmptyRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        business = MoveBusiness()
        last = business.last_move(board.data.changes, board.tasks, board.viewer.username, self.today, board.data.steps)
        business.ensure_valid(last)
        tasks, steps = {}, {}
        for change in last.changes:
            task = last.tasks[change.task_id]
            step = last.steps.get(change.step_id or "")  # BR-61 moved along with a task this person may plan
            mine = board.sibling_to_edit(task, step, "steps")
            board.ensure_editable(mine, ["steps"] if change.step_id else ["planned_date"])
            before = {"planned_date": change.old_date, "start_time": change.old_time}
            if change.step_id:
                steps[change.step_id] = last.steps[change.step_id].model_copy(update=before)
            else:
                tasks[task.id] = task.model_copy(update=before)
        draft = ScheduleBusiness(board).followed(Draft(tasks=tasks, steps=steps))
        if draft.steps:
            TaskStepRepository().save_many(draft.steps.values())
        if draft.tasks:
            TaskRepository().save_many(draft.tasks.values())
        # no new history line: the undone ones are marked, so the number of moves goes back too (BR-15)
        DateChangeRepository().save_many([c.model_copy(update={"is_undone": True}) for c in last.changes])
        self.logger.info("UC-06 %s undid a move of %s parts", board.viewer.username, len(last.changes))
        return MessageResponse(message=f"Đã trả lại ngày cũ cho {len(last.changes)} việc.", count=len(last.changes))
