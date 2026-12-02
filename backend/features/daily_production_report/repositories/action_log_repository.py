"""Action log (table <developer>__daily_production_report__action_log)."""

from datetime import date

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.action_log import ActionLog


class ActionLogRepository(SqlRepository[ActionLog]):
    def by_date(self, report_date: date) -> list[ActionLog]:
        """Newest first (UC-24)."""
        return sorted(self.find_by(report_date=report_date), key=lambda row: row.at, reverse=True)
