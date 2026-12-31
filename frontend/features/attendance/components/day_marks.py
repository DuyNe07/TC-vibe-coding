"""DayDTO -> DayMark: which colour a status gets, on the calendar and in the charts."""

from collections.abc import Sequence
from datetime import datetime, timedelta

from backend.features.attendance.dto.common_dto import DayDTO, DayStatus
from frontend.core.components import TONE_COLORS, DayMark
from frontend.core.components.day_calendar import Tone
from frontend.core.formatting import format_datetime

TONES: dict[DayStatus, Tone] = {
    DayStatus.FULL: "good",
    DayStatus.EXTRA: "good",
    DayStatus.ADDED: "good",
    DayStatus.SLIGHT: "short",
    DayStatus.SHORT: "short",
    DayStatus.MISSING_PUNCH: "missing",
    DayStatus.ABSENT: "missing",
    DayStatus.LEAVE: "leave",
    DayStatus.HOLIDAY: "holiday",
    DayStatus.OFF: "off",
    DayStatus.INACTIVE: "empty",
    DayStatus.NO_DATA: "empty",
}
SILENT = frozenset({DayStatus.OFF, DayStatus.NO_DATA, DayStatus.INACTIVE})
GREEN, YELLOW, RED, BLUE = (TONE_COLORS[tone] for tone in ("good", "short", "missing", "leave"))


def to_marks(days: Sequence[DayDTO]) -> list[DayMark]:
    return [
        DayMark(
            day=d.day, tone=TONES[d.status], status="" if d.status in SILENT else d.label, start=d.time_in,
            end=d.time_out,
        )
        for d in days
    ]  # fmt: skip


def weeks_of(days: Sequence[DayDTO]) -> dict[str, list[DayDTO]]:
    """Calendar weeks (Monday first) of a period: label -> days."""
    weeks: dict[str, list[DayDTO]] = {}
    for day in days:
        monday = day.day - timedelta(days=day.day.weekday())
        weeks.setdefault(monday.isoformat(), []).append(day)
    return {f"{week[0].day:%d/%m} – {week[-1].day:%d/%m}": week for week in weeks.values()}


def updated_text(moment: datetime) -> str:
    return f"Dữ liệu cập nhật lần cuối: **{format_datetime(moment).split()[0]}**"
