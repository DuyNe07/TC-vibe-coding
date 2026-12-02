"""Numbers of one unit for one report date (4.2)."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity
from backend.features.daily_production_report.models.enums import EntrySource, EntryStatus, UnitCode


class UnitDailyEntry(BaseEntity):
    report_date: date
    unit_code: UnitCode
    status: EntryStatus = EntryStatus.NOT_SUBMITTED
    values: dict[str, Decimal | None] = Field(default_factory=dict)
    note: str = Field(default="", max_length=1000)
    no_production_reason: str = Field(default="", max_length=500)
    return_reason: str = Field(default="", max_length=500)
    first_submitted_at: datetime | None = None
    last_edited_at: datetime | None = None
    last_edited_by: str = ""
    is_late: bool = False
    source: EntrySource = EntrySource.SCREEN
    is_rest_day: bool = False

    @property
    def has_numbers(self) -> bool:
        """True when the unit sent numbers (submitted, or returned with its numbers kept)."""
        return self.status in (EntryStatus.SUBMITTED, EntryStatus.RETURNED) and bool(self.values)
