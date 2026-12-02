"""Holidays (table <developer>__daily_production_report__holiday)."""

from datetime import date

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.holiday import Holiday


class HolidayRepository(SqlRepository[Holiday]):
    def dates(self) -> frozenset[date]:
        return frozenset(holiday.holiday_date for holiday in self.list_all())
