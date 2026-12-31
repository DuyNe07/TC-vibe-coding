"""BR-01: which pay period a day belongs to."""

from datetime import date, timedelta

from backend.core.base import BaseBusiness
from backend.features.attendance.constants import NEW_CYCLE_FROM, OLD_CYCLE_FIRST_DAY, OLD_CYCLE_LAST_MONTH
from backend.features.attendance.models.pay_period import PayPeriod


class PayPeriodBusiness(BaseBusiness[date]):
    """Until 15/12/2026 a period runs from the 16th to the 15th; from 01/01/2027 it is the calendar month. The days
    16/12 - 31/12/2026 belong to neither: they get a period of their own, so none is lost or paid twice."""

    def period_of(self, day: date) -> PayPeriod:
        if day >= NEW_CYCLE_FROM:
            first = day.replace(day=1)
            last = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            return self._period(f"{first:%Y-%m}", f"Tháng {first:%m/%Y}", first, last)
        if day > OLD_CYCLE_LAST_MONTH:
            first = OLD_CYCLE_LAST_MONTH + timedelta(days=1)
            last = NEW_CYCLE_FROM - timedelta(days=1)
            return self._period(f"{OLD_CYCLE_LAST_MONTH:%Y-%m}b", "Chuyển kỳ cuối 2026", first, last)
        month = day.replace(day=1)
        if day.day >= OLD_CYCLE_FIRST_DAY:
            month = (month + timedelta(days=32)).replace(day=1)
        first = (month - timedelta(days=1)).replace(day=OLD_CYCLE_FIRST_DAY)
        return self._period(f"{month:%Y-%m}", f"Tháng {month:%m/%Y}", first, month.replace(day=OLD_CYCLE_FIRST_DAY - 1))

    def period_by_key(self, key: str) -> PayPeriod:
        year, month = int(key[:4]), int(key[5:7])
        return self.period_of(date(year, month, 16 if key.endswith("b") else 1))

    @staticmethod
    def _period(key: str, name: str, first: date, last: date) -> PayPeriod:
        return PayPeriod(key=key, label=f"{name} ({first:%d/%m} – {last:%d/%m})", first=first, last=last)
