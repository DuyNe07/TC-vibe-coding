"""How values are shown: dates, hours, colours, member names, and user texts as plain text."""

import datetime as dt
import re
from collections import Counter
from collections.abc import Sequence

from backend.core.jobs.schedule import local_now
from backend.features.so_tasks.dto.common_dto import (
    DURATIONS,
    MemberOptionDTO,
    Priority,
    ProjectStatus,
    TaskCategory,
    TaskRowDTO,
    TaskStatus,
    duration_text,
)

DATE_FORMAT = "DD/MM/YYYY"
ALL = "Tất cả"
PLAN_AFTER_DUE = "Kế hoạch sau deadline"
CLASH = "Trùng giờ"  # BR-47

CATEGORY_COLORS = {
    TaskCategory.AD_HOC: "orange",
    TaskCategory.RECURRING: "blue",
    TaskCategory.PROJECT: "violet",
}
STATUS_COLORS = {
    TaskStatus.TODO: "gray",
    TaskStatus.DOING: "blue",
    TaskStatus.WAITING: "orange",
    TaskStatus.DONE: "green",
    TaskStatus.CANCELLED: "gray",
}
PRIORITY_COLORS = {Priority.HIGH: "red", Priority.MEDIUM: "gray", Priority.LOW: "gray"}
PROJECT_STATUS_COLORS = {
    ProjectStatus.ACTIVE: "blue",
    ProjectStatus.DONE: "green",
    ProjectStatus.CANCELLED: "gray",
}

_MARKDOWN = re.compile(r"([\\`*_{}\[\]()#+\-.!|~><$:&=^])")


def today_vn() -> dt.date:
    """Today on the Việt Nam clock, never the zone of the server."""
    return local_now().date()


def date_text(day: dt.date | None) -> str:
    return f"{day:%d/%m/%Y}" if day else "-"


def day_month(day: dt.date) -> str:
    return f"{day:%d/%m}"


def datetime_text(moment: dt.datetime) -> str:
    local = moment.astimezone(local_now().tzinfo) if moment.tzinfo else moment
    return f"{local:%d/%m/%Y %H:%M}"


# Starts chosen in the cell of a table; an empty cell would be shown as "None"
EMPTY = "Để trống"
CLOCK_CHOICES = [EMPTY, *(f"{minutes // 60:02d}:{minutes % 60:02d}" for minutes in range(6 * 60, 22 * 60, 15))]


def clock_cell(moment: dt.time | None, empty: str = "") -> str:
    return f"{moment:%H:%M}" if moment else empty


def cell_clock(text: str | None) -> dt.time | None:
    return dt.time.fromisoformat(text) if text and text != EMPTY else None


def duration_choices(stored: Sequence[float | None] = ()) -> list[str]:
    """BR-50, with the stored durations that are no usual choice."""
    values = sorted({*DURATIONS, *(h for h in stored if h)})
    return [EMPTY, *dict.fromkeys(duration_text(h) for h in values)]


def hours_cell(hours: float | None) -> str:
    return duration_text(hours) if hours else EMPTY


def cell_hours(text: str | None, stored: float | None = None) -> float | None:
    """The hours of a chosen duration; ``stored`` keeps its exact value."""
    if not text or text == EMPTY:
        return None
    if stored and duration_text(stored) == text:
        return stored
    return next((h for h in DURATIONS if duration_text(h) == text), stored)


def weekday_text(day: dt.date) -> str:
    return "Chủ nhật" if day.weekday() == 6 else f"Thứ {day.weekday() + 2}"


def hours_text(hours: float | None) -> str:
    """``2.5`` -> ``"2,5"``, ``9.0`` -> ``"9"``, None -> ``""``."""
    if hours is None:
        return ""
    return f"{hours:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def percent_text(percent: float | None) -> str:
    return "-" if percent is None else f"{percent:.1f}%".replace(".", ",")


def md_escape(text: str) -> str:
    """A text typed by a user, shown exactly as typed wherever Streamlit reads Markdown (one line)."""
    return _MARKDOWN.sub(r"\\\1", " ".join(text.split()))


def md_text(text: str) -> str:
    """The same for a text of several lines: blanks and line breaks stay."""
    escaped = _MARKDOWN.sub(r"\\\1", text).replace("  ", "\u00a0\u00a0")
    return escaped.replace("\n", "  \n")


def staff_only(members: Sequence[MemberOptionDTO], me: str | None) -> list[MemberOptionDTO]:
    """Whom a member may give a task to (BR-39): themselves and everybody who is no Trưởng phòng / Trưởng team."""
    return [m for m in members if m.id == me or not m.is_lead]


def member_labels(members: Sequence[MemberOptionDTO]) -> dict[str, str]:
    """Member id -> name; people with the same name also get their login name."""
    names = Counter(m.full_name for m in members)
    return {m.id: m.full_name if names[m.full_name] == 1 else f"{m.full_name} ({m.username})" for m in members}


def part_copy(task: TaskRowDTO) -> str:
    """Part of the widget keys where a task may be shown once per step (BR-46)."""
    return f".{task.step_id}" if task.step_id else ""


def is_red(task: TaskRowDTO) -> bool:
    return task.is_late or task.plan_after_due


def warnings_of(task: TaskRowDTO) -> list[str]:
    late = [f"Trễ {task.days_late} ngày"] if task.is_late else []
    return [*late, *([PLAN_AFTER_DUE] if task.plan_after_due else [])]


def warning_text(task: TaskRowDTO) -> str:
    return "; ".join(warnings_of(task))
