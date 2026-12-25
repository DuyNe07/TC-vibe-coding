"""How values are shown: dates, hours, colours, member names, and user texts as plain text."""

import datetime as dt
import re
from collections import Counter
from collections.abc import Sequence

from backend.core.jobs.schedule import local_now
from backend.features.so_tasks.dto.common_dto import (
    MemberOptionDTO,
    Priority,
    ProjectStatus,
    TaskCategory,
    TaskRowDTO,
    TaskStatus,
)

DATE_FORMAT = "DD/MM/YYYY"
ALL = "Tất cả"
PLAN_AFTER_DUE = "Kế hoạch sau deadline"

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


def staff_only(members: Sequence[MemberOptionDTO], me: str | None) -> list[MemberOptionDTO]:
    """Whom a member may give a task to (BR-39): themselves and everybody who is no Trưởng phòng / Trưởng team."""
    return [m for m in members if m.id == me or not m.is_lead]


def member_labels(members: Sequence[MemberOptionDTO]) -> dict[str, str]:
    """Member id -> name; people with the same name also get their login name."""
    names = Counter(m.full_name for m in members)
    return {m.id: m.full_name if names[m.full_name] == 1 else f"{m.full_name} ({m.username})" for m in members}


def is_red(task: TaskRowDTO) -> bool:
    return task.is_late or task.plan_after_due


def warnings_of(task: TaskRowDTO) -> list[str]:
    late = [f"Trễ {task.days_late} ngày"] if task.is_late else []
    return [*late, *([PLAN_AFTER_DUE] if task.plan_after_due else [])]


def warning_text(task: TaskRowDTO) -> str:
    return "; ".join(warnings_of(task))
