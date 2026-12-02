"""Daily reports (table <developer>__daily_production_report__daily_report)."""

from datetime import date

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.daily_report import DailyReport


class DailyReportRepository(SqlRepository[DailyReport]):
    def by_date(self, report_date: date) -> DailyReport | None:
        found = self.find_by(report_date=report_date)
        return found[0] if found else None

    def by_day(self) -> dict[date, DailyReport]:
        return {report.report_date: report for report in self.list_all()}
