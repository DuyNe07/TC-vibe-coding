"""Tables of the members, projects, recurring declarations and holidays."""

from backend.core.base import SqlRepository
from backend.features.so_tasks.models.entities import Holiday, Member, Project, RecurringTask


class MemberRepository(SqlRepository[Member]):
    pass


class ProjectRepository(SqlRepository[Project]):
    pass


class RecurringTaskRepository(SqlRepository[RecurringTask]):
    pass


class HolidayRepository(SqlRepository[Holiday]):
    pass
