"""Words shown to people: hours, times, what a later file changed."""

from backend.core.base import BaseBuilder
from backend.features.attendance.constants import ENTRY_CODES
from backend.features.attendance.models.day_result import CodeEntry
from backend.features.attendance.models.enums import EntryKind, FileKind
from backend.features.attendance.models.timesheet import DayChange

KEPT_NOTE = "Giữ bản mới hơn"  # an older file was loaded late: the day did not change
AWAY = (EntryKind.LEAVE, EntryKind.INSURANCE, EntryKind.UNPAID, EntryKind.OTHER)


def clock(minutes: int | None) -> str:
    return "--:--" if minutes is None else f"{minutes // 60 % 24:02d}:{minutes % 60:02d}"


def duration(minutes: int) -> str:
    """95 -> "1 giờ 35 phút"."""
    hours, rest = divmod(minutes, 60)
    return " ".join(p for p in (f"{hours} giờ" if hours else "", f"{rest} phút" if rest or not hours else "") if p)


def number(value: float) -> str:
    """7.5 -> "7,5", 8.0 -> "8"."""
    return f"{value:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def entries_text(entries: list[CodeEntry]) -> str:
    """Same labels are added up: 4 h X + 4 h X -> "Đi làm 8 giờ"."""
    hours: dict[str, float] = {}
    for entry in entries:
        hours[entry.label] = hours.get(entry.label, 0) + entry.hours
    return ", ".join(f"{label} {duration(round(value * 60))}" for label, value in hours.items())


def data_day(version: str) -> str:
    """Version key -> "15/12"."""
    year_month_day = version.split("|")[0].split("-")
    return "/".join(reversed(year_month_day[1:]))


class ChangeNoteBuilder(BaseBuilder[str]):
    """What a later file did to a day, in a few words: "Bù phép". What it said before and after stands beside it."""

    def __init__(self, change: DayChange, before: list[CodeEntry], after: list[CodeEntry]) -> None:
        self.change, self.before, self.after = change, before, after

    def build(self) -> str:
        if self._moment(self.change.after_at) < self._moment(self.change.before_at):
            return KEPT_NOTE
        if self.change.source is FileKind.PUNCHES:
            return "Cập nhật vân tay"
        before, after = self._leave(self.before), self._leave(self.after)
        return "Bù phép" if after > before else "Rút phép" if after < before else "Điều chỉnh"

    @staticmethod
    def _moment(version: str) -> str:
        return version.partition("|")[2]

    @staticmethod
    def _leave(entries: list[CodeEntry]) -> float:
        """Leave that covers the employee: unpaid or unexcused days are no "bù phép"."""
        return sum(e.hours for e in entries if e.kind in (EntryKind.LEAVE, EntryKind.INSURANCE))


def leave_label(entries: list[CodeEntry]) -> str:
    """Name of the main kind of leave of a day ("Thai sản")."""
    away = [e for e in entries if e.kind in AWAY]
    return max(away, key=lambda e: e.hours).label if away else ENTRY_CODES["F"][1]
