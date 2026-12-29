"""UC-14: save a recurring declaration and create its tasks that are due to appear (BR-19). A member declares their own (BR-56).
With ``template``: save one prepared mail instead (BR-59)."""

import datetime as dt

from backend.core.base import BaseService, ensure_unchanged
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.email_business import EmailBusiness
from backend.features.so_tasks.business.recurring_business import RecurringBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.email_dto import EmailTemplateInputDTO
from backend.features.so_tasks.dto.recurring_dto import SaveRecurringRequest
from backend.features.so_tasks.exceptions import RecurringNotFoundError
from backend.features.so_tasks.models.checks import RecurringValues, TemplateValues
from backend.features.so_tasks.models.emails import MailPart
from backend.features.so_tasks.repositories.master_repositories import (
    EmailTemplateRepository,
    RecurringTaskRepository,
)
from backend.features.so_tasks.repositories.task_repositories import TaskRepository, TaskStepRepository
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, vietnam_today


class SaveRecurringService(BaseService[SaveRecurringRequest, MessageResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: SaveRecurringRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        if request.template is not None:
            return self._template(board, request.template)
        if not request.own:
            board.ensure_manager()
        repository, business = RecurringTaskRepository(), RecurringBusiness(board)
        stored = None
        if request.recurring_id:
            stored = repository.get(request.recurring_id)
            if stored is None:
                raise RecurringNotFoundError()
            ensure_unchanged(request.data_stamp, [stored])
        values = RecurringValues(**request.model_dump(exclude={"recurring_id", "own", "template", "data_stamp"}))
        if request.own:
            business.ensure_own(values, stored)
        business.ensure_values(values, stored)
        item = repository.save(business.to_entity(values, stored))
        tasks = business.all_missing([item])
        TaskStepRepository().save_many(business.steps_of([item], tasks))  # first: a task is never without its steps
        TaskRepository().save_many(tasks)
        self.logger.info("UC-14 declaration %s saved, %s tasks created", item.id, len(tasks))
        message = "Đã lưu việc định kỳ." + (f" Đã tạo {len(tasks)} việc." if tasks else "")
        return MessageResponse(message=message, count=len(tasks))

    def _template(self, board: BoardBusiness, typed: EmailTemplateInputDTO) -> MessageResponse:
        """BR-59."""
        if typed.id:
            ensure_unchanged(typed.data_stamp, [board.templates.get(typed.id)])
        parts = [MailPart(**p.model_dump(exclude_none=True)) for p in typed.parts]
        values = TemplateValues(**typed.model_dump(exclude={"parts", "data_stamp"}), parts=parts)
        template = EmailBusiness(board).template(values, RecurringTaskRepository().list_all())
        EmailTemplateRepository().save(template)
        self.logger.info("UC-14 mail template %s saved by %s", template.id, board.viewer.username)
        return MessageResponse(message="Đã lưu mẫu email.", count=1)
