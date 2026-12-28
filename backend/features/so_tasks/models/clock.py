"""The clock time of a piece of work (BR-45): start + hours -> end, the lunch break left out; how durations and days
are chosen and typed (BR-50)."""

import datetime as dt
import re

from backend.core.base import BaseValueObject

DAY_BEGIN = 8 * 60  # working hours 8:00-17:00, minutes since midnight
DAY_END = 17 * 60
LUNCH_BEGIN = 12 * 60
LUNCH_END = 13 * 60
MIDNIGHT = 24 * 60

# BR-50 every 15 minutes up to 2 hours, then every 30 minutes up to 8 hours
DURATIONS = (*(n * 0.25 for n in range(1, 9)), *(n * 0.5 for n in range(5, 17)))
DAY_TEXT = re.compile(r"(\d{1,2})\s*[/.-]\s*(\d{1,2})(?:\s*[/.-]\s*(\d{4}|\d{2}))?")


class WorkSpan(BaseValueObject):
    """``hours`` None = only the start is known."""

    start: dt.time
    hours: float | None = None

    @property
    def begin(self) -> int:
        return self.start.hour * 60 + self.start.minute

    @property
    def end(self) -> int:
        """BR-45 one hour more when the work starts before 12:00 and goes on after it."""
        end = self.begin + round((self.hours or 0) * 60)
        return end + LUNCH_END - LUNCH_BEGIN if self.begin < LUNCH_BEGIN < end else end

    @property
    def fits_the_day(self) -> bool:
        return self.end <= MIDNIGHT

    @property
    def is_outside_hours(self) -> bool:
        return self.begin < DAY_BEGIN or self.end > DAY_END

    @property
    def text(self) -> str:
        """``"8:30-11:30"``, or ``"8:30"`` without hours."""
        return clock_text(self.begin) + (f"-{clock_text(self.end)}" if self.hours else "")

    def overlaps(self, other: "WorkSpan") -> bool:
        """BR-47: 9:00-10:00 and 10:00-11:00 do not; without hours only the start counts."""
        first, second = sorted((self, other), key=lambda span: (span.begin, -span.end))
        return first.begin == second.begin or second.begin < first.end


def clock_text(minutes: int) -> str:
    return f"{minutes // 60}:{minutes % 60:02d}"


def duration_text(hours: float) -> str:
    """BR-50: 0.5 -> "30 phút", 1.5 -> "1 giờ 30 phút"."""
    whole, minutes = divmod(round(hours * 60), 60)
    parts = [f"{whole} giờ" if whole else "", f"{minutes} phút" if minutes else ""]
    return " ".join(part for part in parts if part)


def parse_day(text: str, today: dt.date) -> dt.date:
    """BR-50 day/month/year as typed; without a year the one nearest to today. ``ValueError`` when it is no day."""
    found = DAY_TEXT.fullmatch(text.strip())
    if found is None:
        raise ValueError(text)
    day, month, year = int(found[1]), int(found[2]), found[3]
    if year:
        return dt.date(int(year) + (2000 if len(year) == 2 else 0), month, day)
    choices = []
    for near in (today.year - 1, today.year, today.year + 1):
        try:
            choices.append(dt.date(near, month, day))
        except ValueError:  # 29/2
            continue
    if not choices:
        raise ValueError(text)
    return min(choices, key=lambda choice: abs(choice - today))


def at_minute(minutes: int) -> dt.time:
    return dt.time(minutes // 60, minutes % 60)
