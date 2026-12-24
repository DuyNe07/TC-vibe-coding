"""Who may see and change what: BR-04, BR-07, BR-08, BR-09, BR-29, BR-37."""

from collections.abc import Iterable

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.core.current_user import CurrentUser
from backend.features.so_tasks.constants import APP_AUTHOR, FEATURE_KEY, NOT_A_MEMBER
from backend.features.so_tasks.models.checks import LinkAccess, StatusChange, TaskAccess, Viewer
from backend.features.so_tasks.models.entities import Member, Task
from backend.features.so_tasks.models.enums import RoleCode, TaskCategory, TaskStatus

# What a member may change on a task somebody else gave them (BR-08)
PLAN_FIELDS = frozenset({"planned_date", "status", "waiting_for"})


def self_added(viewer: Viewer, task: Task) -> bool:
    """ "Việc tự thêm": made by its own assignee. A recurring task never is, whoever declared it."""
    return (
        viewer.member_id is not None
        and task.assignee_id == viewer.member_id
        and task.category != TaskCategory.RECURRING
        and task.created_by != ""
        and task.created_by == viewer.username
    )


class ManagerRule(BaseBusinessRule[Viewer]):
    code = "BR-04"
    message = "Chỉ sếp hoặc trưởng team được làm việc này."

    def is_satisfied_by(self, target: Viewer) -> bool:
        return target.is_manager


class ViewTaskRule(BaseBusinessRule[TaskAccess]):
    code = "BR-07"
    message = "Bạn không có quyền xem việc này."

    def is_satisfied_by(self, target: TaskAccess) -> bool:
        viewer, task = target.viewer, target.task
        if viewer.is_manager:
            return True
        if viewer.member_id is None:
            return False
        return task.assignee_id == viewer.member_id or task.project_id in target.joined_projects


class TeamViewRule(BaseBusinessRule[Viewer]):
    """Looking at the whole team is for every member; changing anything stays with BR-04 and BR-08."""

    code = "BR-37"
    message = NOT_A_MEMBER

    def is_satisfied_by(self, target: Viewer) -> bool:
        return target.is_manager or target.member_id is not None


class EditTaskRule(BaseBusinessRule[TaskAccess]):
    code = "BR-08"
    message = "Bạn không được sửa thông tin này. Hãy nhờ sếp hoặc trưởng team."

    def is_satisfied_by(self, target: TaskAccess) -> bool:
        viewer, task = target.viewer, target.task
        if viewer.is_manager:
            return True
        if viewer.member_id is None or task.assignee_id != viewer.member_id:
            return False
        if self_added(viewer, task):
            return "assignee_id" not in target.fields
        return target.fields <= PLAN_FIELDS


class CancelTaskRule(BaseBusinessRule[StatusChange]):
    code = "BR-09"
    message = "Việc được giao chỉ sếp hoặc trưởng team được hủy hoặc mở lại sau khi hủy."

    def is_satisfied_by(self, target: StatusChange) -> bool:
        if TaskStatus.CANCELLED not in (target.status, target.task.status):
            return True
        return target.viewer.is_manager or self_added(target.viewer, target.task)


class LinkAccessRule(BaseBusinessRule[LinkAccess]):
    code = "BR-29"
    message = "Bạn không được thêm hoặc gỡ đường dẫn này."

    def is_satisfied_by(self, target: LinkAccess) -> bool:
        viewer = target.viewer
        if viewer.is_manager:
            return True
        if viewer.member_id is None:
            return False
        if target.link is not None:
            return target.link.added_by == viewer.username
        task = target.task
        return task is not None and (task.assignee_id == viewer.member_id or task.created_by == viewer.username)


class AccessBusiness(BaseBusiness[Viewer]):
    def rules(self) -> tuple[ManagerRule]:
        return (ManagerRule(),)

    def viewer(self, user: CurrentUser | None, members: Iterable[Member]) -> Viewer:
        """BR-04 the account seen by the rules. No user = system code (scheduled runs, tests); a person who left the
        team (not active) counts as "not in the member list"."""
        if user is None:
            return Viewer(name=APP_AUTHOR, is_manager=True)
        username = user.username.strip().casefold()
        me = next((m for m in members if m.is_active and m.login == username), None)
        return Viewer(
            username=username,
            name=me.full_name if me else user.display_name,
            is_manager=user.is_admin or user.is_master or RoleCode.QUAN_LY.value in user.roles_in(FEATURE_KEY),
            member_id=me.id if me else None,
        )

    def joined_projects(self, viewer: Viewer, tasks: Iterable[Task]) -> frozenset[str]:
        """BR-07 projects where the person has at least one task that is not cancelled."""
        if viewer.member_id is None:
            return frozenset()
        return frozenset(
            t.project_id for t in tasks if t.project_id and t.assignee_id == viewer.member_id and not t.is_cancelled
        )
