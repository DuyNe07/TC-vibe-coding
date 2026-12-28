"""Tables of the members, projects, recurring declarations, holidays, overtime and prepared mails."""

from backend.core.base import SqlRepository
from backend.features.so_tasks.models.emails import EmailTemplate, PeriodEmail
from backend.features.so_tasks.models.entities import Holiday, Member, Overtime, Project, RecurringTask


class MemberRepository(SqlRepository[Member]):
    pass


class ProjectRepository(SqlRepository[Project]):
    pass


class RecurringTaskRepository(SqlRepository[RecurringTask]):
    pass


class HolidayRepository(SqlRepository[Holiday]):
    pass


class OvertimeRepository(SqlRepository[Overtime]):
    pass


class EmailTemplateRepository(SqlRepository[EmailTemplate]):
    pass


class PeriodEmailRepository(SqlRepository[PeriodEmail]):
    pass
