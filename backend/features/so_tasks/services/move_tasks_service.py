"""UC-05: move the ticked tasks and steps, all or none (BR-05, BR-08, BR-12 .. BR-15, BR-45 .. BR-48)."""

import datetime as dt
from uuid import uuid4

from backend.core.base import BaseService
from backend.core.exceptions import InvalidInputError
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.schedule_business import ScheduleBusiness
from backend.features.so_tasks.dto.task_dto import MoveTasksRequest, MoveTasksResponse
from backend.features.so_tasks.models.checks import PartMove
from backend.features.so_tasks.models.enums import MoveMode
from backend.features.so_tasks.repositories.task_repositories import (
    DateChangeRepository,
    TaskRepository,
    TaskStepRepository,
)
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, moment_on, vietnam_today


class MoveTasksService(BaseService[MoveTasksRequest, MoveTasksResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: MoveTasksRequest) -> MoveTasksResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        dates = {}
        for item in request.items if request.mode == MoveMode.EACH else ():
            if item.new_date is None:
                raise InvalidInputError("Hãy chọn ngày mới.")
            dates[item.task_id] = item.new_date
        business = ScheduleBusiness(board)
        each = request.mode == MoveMode.EACH
        parts = business.chosen(list(dates) if each else request.task_ids, () if each else request.step_ids)
        start = PartMove(part_id="", new_start=request.target_time) if request.change_time else None
        draft = business.moved(
            request.mode, parts, request.target_date, dates, request.reason, start=start, hours=request.target_hours
        )
        moves = [PartMove(**m.model_dump()) for m in request.adjustments]
        draft = business.settled(draft, moves, request.reason, allow_clash=request.allow_clash)
        history = business.draft_history(draft, reason=request.reason, at=moment_on(self.today), batch=uuid4().hex)
        if draft.steps:
            TaskStepRepository().save_many(draft.steps.values())
        if draft.tasks:
            TaskRepository().save_many(draft.tasks.values())
        if history:
            DateChangeRepository().save_many(history)
        after = board.after(draft)
        moved = [ScheduleBusiness(after).part_or_raise(c.step_id or c.task_id) for c in history]
        after_due = sum(p.is_open and p.date > p.task.due_date for p in moved)
        self.logger.info(
            "UC-05 %s: %s of %s parts moved, %s after due", request.mode.name, len(moved), len(parts), after_due
        )
        message = f"Đã dời {len(moved)} việc." + (f" Có {after_due} việc nằm sau deadline." if after_due else "")
        return MoveTasksResponse(
            message=message,
            moved=len(moved),
            after_due=after_due,
            first_new_date=min((p.date for p in moved), default=None),
        )
