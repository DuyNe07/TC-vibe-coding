"""Action log line (4.10)."""

from datetime import date, datetime

from pydantic import Field

from backend.core.base import BaseEntity
from backend.features.daily_production_report.models.enums import ActionType, UnitCode


class ActionLog(BaseEntity):
    at: datetime
    username: str = ""
    action: ActionType
    report_date: date
    unit_code: UnitCode | None = None
    detail: str = Field(default="", max_length=500)
