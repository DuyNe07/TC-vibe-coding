"""UC-20: save the member table, every row or none (BR-04, BR-25, BR-26, BR-40)."""

import datetime as dt
from collections import Counter

from backend.core.base import BaseService, ensure_unchanged
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.settings_business import MemberBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.settings_dto import SaveMembersRequest
from backend.features.so_tasks.models.checks import MemberRow
from backend.features.so_tasks.models.enums import ProjectStatus
from backend.features.so_tasks.repositories.master_repositories import MemberRepository, RecurringTaskRepository
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, vietnam_today


class SaveMembersService(BaseService[SaveMembersRequest, MessageResponse]):
    exclusive = BOARD_TABLES

    def __init__(self, today: dt.date | None = None) -> None:
        self.today = today or vietnam_today()

    def execute(self, request: SaveMembersRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        ensure_unchanged(request.data_stamp, board.data.members)
        open_items = Counter(person for t in board.data.tasks if t.is_open for person in t.people)
        open_items.update(r.assignee_id for r in RecurringTaskRepository().list_all() if r.is_active)
        owned = Counter(p.owner_id for p in board.data.projects if p.owner_id and p.status == ProjectStatus.ACTIVE)
        rows = [
            MemberRow(
                username=row.username or "",
                full_name=row.full_name or "",
                email=row.email or "",
                **row.model_dump(exclude={"username", "full_name", "email"}),
            )
            for row in request.rows
        ]
        members = MemberBusiness(board.data.members, open_items, owned).changed(rows)
        MemberRepository().save_many(members)
        self.logger.info("UC-20 %s members saved", len(members))
        return MessageResponse(message="Đã lưu danh sách thành viên.", count=len(members))
