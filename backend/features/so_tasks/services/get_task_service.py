"""UC-08: one task with its steps, progress log, date history and links (BR-07, BR-37, BR-42, BR-43, BR-61)."""

import datetime as dt

from backend.core.base import BaseService, stamp_of
from backend.features.so_tasks.builders.task_builders import TaskDetailBuilder
from backend.features.so_tasks.business.access_business import LinkAccessRule
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.email_business import EmailBusiness
from backend.features.so_tasks.business.link_business import LinkBusiness
from backend.features.so_tasks.business.step_business import StepBusiness
from backend.features.so_tasks.dto.task_dto import GetTaskRequest, TaskDetailResponse
from backend.features.so_tasks.models.checks import LinkAccess
from backend.features.so_tasks.repositories.task_repositories import (
    DateChangeRepository,
    TaskLinkRepository,
    TaskNoteRepository,
)
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class GetTaskService(BaseService[GetTaskRequest, TaskDetailResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: GetTaskRequest) -> TaskDetailResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        read = board.readable_task if request.team_view else board.visible_task
        task = read(request.task_id)
        links = TaskLinkRepository().of_task(task.id)
        rule, web = LinkAccessRule(), LinkBusiness()
        self.logger.info("UC-08 task %s opened by %s", task.id, board.viewer.username)
        return TaskDetailBuilder(
            board.options(),
            board.view(task),
            TaskNoteRepository().of_task(task.id),
            DateChangeRepository().of_task(task.id),
            links,
            can_add_link=rule.is_satisfied_by(LinkAccess(viewer=board.viewer, task=task)),
            can_add_note=board.may_write_note(task),
            can_edit_steps=task.is_open and board.may_edit(task, "steps"),
            steps=StepBusiness(board).views(task),
            unplanned_hours=StepBusiness(board).unplanned_hours(task),
            removable={x.id for x in links if rule.is_satisfied_by(LinkAccess(viewer=board.viewer, link=x))},
            web={x.id for x in links if web.is_web(x.address)},
            email=EmailBusiness(board).view(task),
            steps_stamp=stamp_of(board.steps_of(task.id)),
        ).build()
