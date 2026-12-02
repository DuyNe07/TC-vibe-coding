"""Daily report of one working day (4.3)."""

from datetime import date, datetime

from pydantic import Field

from backend.core.base import BaseEntity
from backend.features.daily_production_report.models.enums import ReportStatus


class DailyReport(BaseEntity):
    report_date: date
    status: ReportStatus = ReportStatus.RECEIVING
    section_notes: dict[str, str] = Field(default_factory=dict)  # "1".."6" -> note edited by the approver
    approved_by: str = ""
    approved_at: datetime | None = None
    reopen_reason: str = Field(default="", max_length=500)
    reopened_by: str = ""
    reopened_at: datetime | None = None
