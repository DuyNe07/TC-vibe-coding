"""One Wrapped per employee and year."""

from backend.core.base import SqlRepository
from backend.features.attendance.models.wrapped import Wrapped


class WrappedRepository(SqlRepository[Wrapped]):
    @staticmethod
    def id_of(year: int, employee_code: str) -> str:
        return f"{year}-{employee_code}"
