"""Days as coloured tiles: the colour is the state of the day, the two times are all the detail there is.

    month_days([DayMark(day=date(2026, 12, 1), tone="good", status="Đủ công", start="07:53", end="17:08")])
    week_days(days)      # Monday to Sunday side by side like a time card, with big times

A legend with the number of days per status stands above the tiles. In the month a day with both times shows no status
word (the colour and the legend say it); the word stays in the page for screen readers and as a tooltip. In a narrow
space (phone, small window) both views become a list of days. The CSS is in ``frontend/core/theme.py``; ``TONE_COLORS`` is the same scale for charts.
"""

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from html import escape
from typing import Literal

import streamlit as st

Tone = Literal["good", "short", "missing", "leave", "holiday", "off", "empty"]
TONE_COLORS: dict[Tone, str] = {
    "good": "#2F9E62", "short": "#EFB321", "missing": "#D64545", "leave": "#4DB8E8", "holiday": "#8A5CC2",
}  # fmt: skip
WEEKDAYS = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")
NO_TIME = "--:--"


@dataclass(frozen=True)
class DayMark:
    day: date
    tone: Tone = "empty"
    status: str = ""
    start: str = ""  # "07:53"; "--:--" when it is missing, "" when there is nothing to say
    end: str = ""


def month_days(days: Sequence[DayMark]) -> None:
    """A calendar sheet, Monday first."""
    _calendar(days, "month", _tile)


def week_days(days: Sequence[DayMark]) -> None:
    """One week (or a part of it), each day under its weekday."""
    _calendar(days, "week", _card)


def _calendar(days: Sequence[DayMark], view: str, draw: Callable[[DayMark, bool], str]) -> None:
    if not days:
        return
    blank = "<li class='tc-day tc-day-blank' aria-hidden='true'></li>"
    cells = "".join(draw(day, day is days[0]) for day in days)
    head = "".join(f"<span>{name}</span>" for name in WEEKDAYS) if view == "month" else ""
    st.html(
        f"<div class='tc-days'>{_legend(days)}"
        + (f"<div class='tc-days-head' aria-hidden='true'>{head}</div>" if head else "")
        + f"<ol class='tc-days-{view}'>{blank * days[0].day.weekday()}{cells}{blank * (6 - days[-1].day.weekday())}</ol></div>"
    )


def _legend(days: Sequence[DayMark]) -> str:
    counts = Counter((d.tone, d.status) for d in days if d.tone in TONE_COLORS)
    order = list(TONE_COLORS)
    items = "".join(
        f"<li class='tc-day-{tone}'>{escape(status)} <b>{count}</b></li>"
        for (tone, status), count in sorted(counts.items(), key=lambda item: (order.index(item[0][0]), -item[1]))
    )
    return f"<ul class='tc-days-legend' aria-label='Số ngày theo trạng thái'>{items}</ul>" if items else ""


def _tile(day: DayMark, first: bool) -> str:
    known = [t for t in (day.start, day.end) if t not in ("", NO_TIME)]
    quiet = " class='tc-day-quiet'" if len(known) == 2 and day.tone in ("good", "short") else ""
    month = " class='tc-day-month'" if first or day.day.day == 1 else ""
    times = f"<span>{escape(day.start)} – {escape(day.end)}</span>" if known else ""
    return (
        f"<li class='tc-day tc-day-{day.tone}' title='{escape(day.status, quote=True)}'>"
        f"<time datetime='{day.day.isoformat()}'><em>{WEEKDAYS[day.day.weekday()]} </em>{day.day.day}"
        f"<small{month}>/{day.day.month}</small></time><b{quiet}>{escape(day.status)}</b>{times}</li>"
    )


def _card(day: DayMark, first: bool) -> str:
    times = f"<dl><dt>Vào</dt><dd>{escape(day.start)}</dd><dt>Ra</dt><dd>{escape(day.end)}</dd></dl>"
    times = times if day.start or day.end else ""
    return (
        f"<li class='tc-day tc-day-{day.tone}'><time datetime='{day.day.isoformat()}'>"
        f"<em>{WEEKDAYS[day.day.weekday()]} </em>{day.day:%d/%m}</time>{times}<b>{escape(day.status)}</b></li>"
    )
