"""Declaring when a use case runs by itself: ``@scheduled`` on a controller method (pure, no I/O).

    @scheduled(at="17:30")                                  # every day
    @scheduled(at="07:00", weekday="mon")                   # every week (several days: weekday=("mon", "thu"))
    @scheduled(at="08:00", day=1)                           # every month (day=31: the last day of the month)
    @scheduled(at="17:30", per_user=True)                   # once for EACH user who switched it on, as that user
    @scheduled(at="07:00", weekday="mon", per_user=True, role="OWNER")   # ...only holders of that app role
    def send_report(self, request: EmptyRequest) -> SendReportResponse:
        return SendReportService().handle(request)

Times are wall-clock times of ``APP_JOBS_UTC_OFFSET_HOURS`` (default 7: Việt Nam).
"""

import calendar
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, TypeVar

from backend.core.config import get_settings
from backend.core.exceptions import ConfigurationError

TMethod = TypeVar("TMethod", bound=Callable[..., Any])

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_WEEKDAY_NAMES = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")
LAST_DAY = 31


@dataclass(frozen=True)
class Schedule:
    at: time
    weekdays: tuple[int, ...] = ()  # weekly: 0 = Monday ... 6 = Sunday
    day: int = 0  # monthly: 1..31 (a month with fewer days runs on its last day)
    per_user: bool = False  # run once for each user who switched it on, as that user
    role: str = ""  # per_user only: the app role (manifest) a user needs to switch it on
    title: str = ""

    def runs_on(self, day: date) -> bool:
        if self.weekdays:
            return day.weekday() in self.weekdays
        if self.day:
            return day.day == min(self.day, calendar.monthrange(day.year, day.month)[1])
        return True

    def due_slot(self, now: datetime) -> datetime | None:
        """Today's run time when today is a scheduled day and that time has come; a missed day is never caught up."""
        slot = datetime.combine(now.date(), self.at, tzinfo=now.tzinfo)
        return slot if self.runs_on(now.date()) and now >= slot else None

    def describe(self) -> str:
        """The schedule in words for the screens, e.g. "Thứ Hai hằng tuần lúc 07:00"."""
        clock = f"lúc {self.at:%H:%M}"
        if self.weekdays:
            return f"{', '.join(_WEEKDAY_NAMES[d] for d in self.weekdays)} hằng tuần {clock}"
        if self.day:
            return f"{'Ngày cuối tháng' if self.day >= LAST_DAY else f'Ngày {self.day} hằng tháng'} {clock}"
        return f"Hằng ngày {clock}"


def scheduled(
    *,
    at: str,
    weekday: str | Sequence[str] | None = None,
    day: int | None = None,
    per_user: bool = False,
    role: str = "",
    title: str = "",
) -> Callable[[TMethod], TMethod]:
    """Mark a controller use case (taking ``EmptyRequest``) to run by itself on the server. It stays OFF until
    someone switches it on: an administrator of the app, or - ``per_user=True`` - each user for themselves."""
    try:
        clock = datetime.strptime(at, "%H:%M").time()
    except (TypeError, ValueError) as exc:
        raise ConfigurationError(f'@scheduled(at={at!r}): the time must be "HH:MM", e.g. "07:30"') from exc
    names = [weekday] if isinstance(weekday, str) else list(weekday or ())
    unknown = [name for name in names if name not in WEEKDAYS]
    if unknown:
        raise ConfigurationError(f"@scheduled(weekday={unknown}): use {', '.join(WEEKDAYS)}")
    if day is not None and not 1 <= day <= LAST_DAY:
        raise ConfigurationError(f"@scheduled(day={day}): use 1..31 (31 = the last day of the month)")
    if names and day is not None:
        raise ConfigurationError("@scheduled: give weekday (weekly) or day (monthly), not both")
    if role and not per_user:
        raise ConfigurationError("@scheduled(role=...) needs per_user=True: a role limits who switches it on")
    schedule = Schedule(clock, tuple(sorted({WEEKDAYS.index(n) for n in names})), day or 0, per_user, role, title)

    def mark(method: TMethod) -> TMethod:
        method.schedule = schedule  # type: ignore[attr-defined]
        return method

    return mark


def local_now() -> datetime:
    """Now on the clock the schedules are written in (``APP_JOBS_UTC_OFFSET_HOURS``)."""
    return datetime.now(timezone(timedelta(hours=get_settings().jobs_utc_offset_hours)))
