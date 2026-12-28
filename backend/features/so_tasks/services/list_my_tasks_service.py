"""UC-01: my tasks, or the team's (BR-30), in the five groups of BR-11 with the numbers of BR-32 and BR-34."""

import datetime as dt

from backend.core.base import BaseService
from backend.features.so_tasks.builders.task_builders import MyTasksResponseBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.team_business import TeamBusiness
from backend.features.so_tasks.constants import GROUP_LABELS, NOT_A_MEMBER
from backend.features.so_tasks.dto.task_dto import ListMyTasksRequest, MyTasksResponse
from backend.features.so_tasks.models.views import GroupView
from backend.features.so_tasks.repositories.workspace_data import load_workspace, vietnam_today


class ListMyTasksService(BaseService[ListMyTasksRequest, MyTasksResponse]):
    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: ListMyTasksRequest) -> MyTasksResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        team = TeamBusiness(board)
        whole_team = request.whole_team and board.viewer.is_manager
        scope = team.scope(whole_team=whole_team, member_id=request.member_id)
        found = [t for t in scope if board.day.matches(t, request.category, request.status, request.keyword)]
        groups = board.day.grouped(found)
        if request.team_view:
            board.ensure_reader(team_view=True)
        self.logger.info("UC-01 %s tasks for member %s, team=%s", len(found), board.viewer.member_id, whole_team)
        return MyTasksResponseBuilder(
            board.options(),
            "" if whole_team or board.viewer.member_id else NOT_A_MEMBER,
            [GroupView(code=c, label=GROUP_LABELS[c], tasks=board.views(tasks)) for c, tasks in groups.items()],
            [t.id for t in board.day.ordered(t for tasks in groups.values() for t in tasks)],
            team.summary(scope),
            team.people_today(request.member_id) if whole_team or request.team_view else [],
            board.risks(board.data.tasks) if whole_team or request.team_view else [],
        ).build()
