"""A pay period: the days one salary is calculated on."""

from datetime import date, timedelta

from backend.core.base import BaseValueObject


class PayPeriod(BaseValueObject):
    key: str  # "2026-12", "2026-12b" (the days between the old and the new cycle), "2027-01": sorts by time
    label: str
    first: date
    last: date

    @property
    def days(self) -> list[date]:
        return [self.first + timedelta(days=n) for n in range((self.last - self.first).days + 1)]
