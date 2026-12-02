"""What the current user may do in the app (manifest roles, BR-62)."""

from backend.core.base import BaseValueObject
from backend.features.daily_production_report.models.enums import UnitCode


class UserAccess(BaseValueObject):
    username: str = ""
    is_approver: bool = False
    units: tuple[UnitCode, ...] = ()
