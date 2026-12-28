"""Tasks -> contents of the morning mails (UC-18)."""

import datetime as dt
from collections.abc import Sequence
from typing import Any

from backend.core.base import BaseBuilder
from backend.core.mail import MailContent
from backend.features.so_tasks.models.views import GivenView, PersonDay, PushedView, TaskView, UnsentView, WeeklyView


def _hours(value: float | None) -> str:
    return "" if value is None else f"{value:g}"


class ReminderMailBuilder(BaseBuilder[MailContent]):
    def __init__(
        self,
        name: str,
        today: dt.date,
        late: list[TaskView],
        due_today: list[TaskView],
        given: Sequence[GivenView] = (),
        clashes: Sequence[TaskView] = (),
        pushed: Sequence[PushedView] = (),
        unsent: Sequence[UnsentView] = (),
    ) -> None:
        self.name = name
        self.today = today
        self.late = late
        self.due_today = due_today
        self.given = given
        self.clashes = clashes
        self.pushed = pushed
        self.unsent = unsent

    @property
    def subject(self) -> str:
        return f"[Công việc SO] Việc hôm nay {self.today:%d/%m/%Y}"

    def build(self) -> MailContent:
        content = MailContent().add_paragraph(f"Chào {self.name},")
        content.add_heading(f"Trễ hạn ({len(self.late)})")
        _table(content, [self._late_row(v) for v in self.late], "Không có việc trễ hạn.")
        content.add_heading(f"Hôm nay ({len(self.due_today)})")
        _table(content, [self._today_row(v) for v in self.due_today], "Không có việc hôm nay.")
        for title, rows in (  # BR-52, BR-55, BR-62: only when there is something to say
            ("Email chưa gửi", [self._unsent_row(v) for v in self.unsent]),
            ("Việc mới được giao", [self._given_row(v) for v in self.given]),
            ("Việc đang trùng giờ", [self._clash_row(v) for v in self.clashes]),
            ("Việc bị dời quá hạn", [self._pushed_row(v) for v in self.pushed]),
        ):
            if rows:
                content.add_heading(f"{title} ({len(rows)})").add_table(rows)
        return content

    @staticmethod
    def _unsent_row(view: UnsentView) -> dict[str, Any]:
        return {"Email": view.name, "Ngày gửi": f"{view.date:%d/%m/%Y}", "Số việc đang chờ": view.task_count}

    @staticmethod
    def _given_row(view: GivenView) -> dict[str, Any]:
        return {
            "Tên việc": view.title,
            "Người giao": view.by_name,
            "Ngày làm": f"{view.planned_date:%d/%m/%Y}",
            "Deadline": f"{view.due_date:%d/%m/%Y}",
        }

    @staticmethod
    def _clash_row(view: TaskView) -> dict[str, Any]:
        return {"Ngày": f"{view.part_date:%d/%m/%Y}", "Giờ": view.time_text, "Tên việc": view.part_title}

    @staticmethod
    def _pushed_row(view: PushedView) -> dict[str, Any]:
        return {
            "Tên việc": view.title,
            "Dự án": view.project_name,
            "Người làm": view.people_names,
            "Deadline": f"{view.due_date:%d/%m/%Y}",
            "Ngày mới": f"{view.new_date:%d/%m/%Y}",
            "Người dời": view.moved_by,
            "Lý do": view.reason,
        }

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
            "Giờ": view.time_text,
            "Tên việc": view.part_title,
            "Phân loại": view.category.value,
            "Deadline": f"{view.due_date:%d/%m/%Y}",
            "Ưu tiên": view.priority.value,
            "Số giờ dự kiến": _hours(view.part_hours),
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
                "Người làm": v.people_names,
                "Tên việc": v.title,
                "Deadline": f"{v.due_date:%d/%m/%Y}",
                "Số ngày trễ": v.days_late,
                "Trạng thái": v.status.value,
                "Đang chờ": v.waiting_for,
            }
            for v in self.late
        ]
        return _table(content, late, "Không có việc trễ hạn.")


class WeeklyMailBuilder(BaseBuilder[MailContent]):
    """BR-57."""

    def __init__(self, view: WeeklyView) -> None:
        self.view = view

    @property
    def subject(self) -> str:
        return f"[Công việc SO] Tổng kết tuần {self._last_week}"

    @property
    def _last_week(self) -> str:
        monday = self.view.monday
        return f"{monday - dt.timedelta(days=7):%d/%m} - {monday - dt.timedelta(days=1):%d/%m/%Y}"

    def build(self) -> MailContent:
        view, empty = self.view, "Không có việc nào."
        content = MailContent().add_heading(f"Đã xong tuần trước, {self._last_week} ({len(view.finished)})")
        counts = [
            {"Người làm": p.full_name, "Số việc xong": p.tasks_done, "Số bước xong": p.steps_done} for p in view.people
        ]
        _table(content, counts, "Chưa có thành viên nào.")
        finished = [
            {"Tên việc": v.title, "Người làm": v.people_names, "Ngày xong": f"{v.completed_date:%d/%m/%Y}"}
            for v in view.finished
        ]
        _table(content, finished, empty)
        content.add_heading(f"Đang trễ ({len(view.late)})")
        late = [
            {
                "Tên việc": v.title,
                "Người làm": v.people_names,
                "Deadline": f"{v.due_date:%d/%m/%Y}",
                "Số ngày trễ": v.days_late,
                "Đang chờ": v.waiting_for,
            }
            for v in view.late
        ]
        _table(content, late, empty)
        sunday = view.monday + dt.timedelta(days=6)
        content.add_heading(f"Công việc dự kiến tuần này, {view.monday:%d/%m} - {sunday:%d/%m/%Y}")
        if not view.planned:
            return content.add_paragraph(empty)
        content.add_table(
            [{"Người làm": p.full_name, "Tổng giờ dự kiến": _hours(p.planned_hours)} for p in view.people]
        )
        return content.add_table(
            [
                {
                    "Ngày": f"{v.part_date:%d/%m/%Y}",
                    "Giờ": v.time_text,
                    "Người làm": v.people_names,
                    "Tên việc": v.part_title,
                    "Deadline": f"{v.due_date:%d/%m/%Y}",
                }
                for v in view.planned
            ]
        )


def _table(content: MailContent, rows: list[dict[str, Any]], empty: str) -> MailContent:
    """At most 200 rows are written; the mail then says how many are left (MailContent)."""
    return content.add_table(rows) if rows else content.add_paragraph(empty)
