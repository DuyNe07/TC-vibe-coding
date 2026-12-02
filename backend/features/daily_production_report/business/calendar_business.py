"""Working days, rest days, deadlines and default dates (BR-01, BR-02, BR-03, BR-05)."""

from collections.abc import Collection
from datetime import date, datetime, time, timedelta

from backend.core.base import BaseBusiness
from backend.features.daily_production_report.constants import DEADLINE_HOUR, VN_TZ

SUNDAY = 6


def vietnam_now() -> datetime:
    """Current time in Vietnam (the app clock; services accept another clock in tests)."""
    return datetime.now(VN_TZ)


class CalendarBusiness(BaseBusiness[date]):
    def __init__(self, holidays: Collection[date] = ()) -> None:
        self.holidays = frozenset(holidays)

    def is_working_day(self, day: date) -> bool:
        """BR-01: not a Sunday and not a (non-deleted) holiday."""
        return day.weekday() != SUNDAY and day not in self.holidays

    def is_rest_day(self, day: date) -> bool:
        """BR-02: Sunday or holiday; numbers are stored but there is no report."""
        return not self.is_working_day(day)

    def next_working_day(self, day: date) -> date:
        candidate = day + timedelta(days=1)
        while not self.is_working_day(candidate):
            candidate += timedelta(days=1)
        return candidate

    def deadline(self, day: date) -> datetime | None:
        """BR-03: 10:00 of the first working day after the report date (None on a rest day)."""
        if self.is_rest_day(day):
            return None
        return datetime.combine(self.next_working_day(day), time(DEADLINE_HOUR), tzinfo=VN_TZ)

    def is_late(self, day: date, first_submitted_at: datetime) -> bool:
        """BR-03: late when the first sending is after the deadline; never late on a rest day."""
        deadline = self.deadline(day)
        return deadline is not None and first_submitted_at > deadline

    def default_date(self, today: date) -> date:
        """BR-05: the latest working day before today."""
        candidate = today - timedelta(days=1)
        while not self.is_working_day(candidate):
            candidate -= timedelta(days=1)
        return candidate
