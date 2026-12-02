"""Numbers of the units (table <developer>__daily_production_report__unit_daily_entry)."""

from datetime import date

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.enums import UnitCode
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry


class UnitDailyEntryRepository(SqlRepository[UnitDailyEntry]):
    def by_date(self, report_date: date) -> dict[UnitCode, UnitDailyEntry]:
        return {entry.unit_code: entry for entry in self.find_by(report_date=report_date)}

    def get_entry(self, report_date: date, unit_code: UnitCode) -> UnitDailyEntry | None:
        """BR-10: at most one record per (date, unit)."""
        found = self.find_by(report_date=report_date, unit_code=unit_code)
        return found[0] if found else None

    def by_key(self) -> dict[tuple[date, UnitCode], UnitDailyEntry]:
        return {(entry.report_date, entry.unit_code): entry for entry in self.list_all()}
