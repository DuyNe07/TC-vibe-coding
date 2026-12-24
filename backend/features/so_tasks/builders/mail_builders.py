"""Tasks -> contents of the morning mails (UC-18)."""

import datetime as dt
from typing import Any

from backend.core.base import BaseBuilder
from backend.core.mail import MailContent
from backend.features.so_tasks.models.views import PersonDay, TaskView


def _hours(value: float | None) -> str:
    return "" if value is None else f"{value:g}"


class ReminderMailBuilder(BaseBuilder[MailContent]):
    def __init__(self, name: str, today: dt.date, late: list[TaskView], due_today: list[TaskView]) -> None:
        self.name = name
        self.today = today
        self.late = late
        self.due_today = due_today

    @property
    def subject(self) -> str:
        return f"[Công việc SO] Việc hôm nay {self.today:%d/%m/%Y}"

    def build(self) -> MailContent:
        content = MailContent().add_paragraph(f"Chào {self.name},")
        content.add_heading(f"Trễ hạn ({len(self.late)})")
        _table(content, [self._late_row(v) for v in self.late], "Không có việc trễ hạn.")
        content.add_heading(f"Hôm nay ({len(self.due_today)})")
        return _table(content, [self._today_row(v) for v in self.due_today], "Không có việc hôm nay.")

    @staticmethod
    def _late_row(view: TaskView) -> dict[str, Any]:
        return {
            "Tên việc": view.title,
            "Deadline": f"{view.due_date:%d/%m/%Y}",
            "Số ngày trễ": view.days_late,
            "Trạng thái": view.status.value,
        }

    @staticmethod
    def _today_row(view: TaskView) -> dict[str, Any]:
        return {
            "Tên việc": view.title,
            "Phân loại": view.category.value,
            "Deadline": f"{view.due_date:%d/%m/%Y}",
            "Ưu tiên": view.priority.value,
            "Số giờ dự kiến": _hours(view.estimated_hours),
        }


class SummaryMailBuilder(BaseBuilder[MailContent]):
    def __init__(self, today: dt.date, people: list[PersonDay], late: list[TaskView]) -> None:
        self.today = today
        self.people = people
        self.late = late

    @property
    def subject(self) -> str:
        return f"[Công việc SO] Tổng hợp team {self.today:%d/%m/%Y}"

    def build(self) -> MailContent:
        content = MailContent().add_heading("Từng người")
        rows = [
            {
                "Người làm": p.full_name,
                "Số việc hôm nay": p.today_count,
                "Số việc trễ hạn": p.late_count,
                "Tổng giờ dự kiến hôm nay": _hours(p.today_hours),
            }
            for p in self.people
        ]
        _table(content, rows, "Chưa có thành viên nào.")
        content.add_heading(f"Việc trễ hạn ({len(self.late)})")
        late = [
            {
                "Người làm": v.assignee_name,
                "Tên việc": v.title,
                "Deadline": f"{v.due_date:%d/%m/%Y}",
                "Số ngày trễ": v.days_late,
                "Trạng thái": v.status.value,
                "Đang chờ": v.waiting_for,
            }
            for v in self.late
        ]
        return _table(content, late, "Không có việc trễ hạn.")


def _table(content: MailContent, rows: list[dict[str, Any]], empty: str) -> MailContent:
    """At most 200 rows are written; the mail then says how many are left (MailContent)."""
    return content.add_table(rows) if rows else content.add_paragraph(empty)
