"""Shared data of the tests: a team of five, today = Thursday 24/12/2026 (section 9)."""

import datetime as dt
from typing import Any

from backend.core.current_user import CurrentUser, role_permission, set_current_user
from backend.features.so_tasks.dto.task_dto import AddTaskRequest, MoveTasksRequest, MoveTasksResponse
from backend.features.so_tasks.models.entities import DateChange, Holiday, Member, Project, Task
from backend.features.so_tasks.models.enums import MoveMode, TaskCategory
from backend.features.so_tasks.repositories.master_repositories import (
    HolidayRepository,
    MemberRepository,
    ProjectRepository,
)
from backend.features.so_tasks.repositories.task_repositories import DateChangeRepository, TaskRepository
from backend.features.so_tasks.services.move_tasks_service import MoveTasksService

APP = "so_tasks"
TODAY = dt.date(2026, 12, 24)
PEOPLE = ("sep", "lead", "an", "binh", "chi")


def d(day: int, month: int = 12, year: int | None = None) -> dt.date:
    """December 2026 by default; January .. June are in 2027."""
    return dt.date(year or (2026 if month > 6 else 2027), month, day)


def user(name: str) -> CurrentUser:
    keys = {APP}
    if name in ("sep", "lead"):
        keys.add(role_permission(APP, "QUAN_LY"))
    # written differently from the member table on purpose: the match ignores case and spaces
    return CurrentUser(f" {name.upper()}", full_name=f"Tài khoản {name}", permissions=frozenset(keys))


def login(name: str | None) -> None:
    set_current_user(user(name) if name else None)


def start() -> None:
    """Every test starts with the team stored and nobody logged in."""
    login(None)
    MemberRepository().save_many(
        Member(id=name, username=name, full_name=f"Người {name}", email=f"{name}@congty.vn", sort_order=i)
        for i, name in enumerate(PEOPLE, start=1)
    )


def task(title: str = "Việc thử", assignee: str = "an", by: str = "lead", **fields: Any) -> Task:
    """Stored directly. ``by`` = who created it: "lead" -> việc được giao, the assignee -> việc tự thêm."""
    values = {"category": TaskCategory.AD_HOC, "planned_date": TODAY, "due_date": d(31), **fields}
    return TaskRepository().add(Task(title=title, assignee_id=assignee, created_by=by, created_by_name=by, **values))


def project(name: str = "Dự án X", **fields: Any) -> Project:
    """Its id is its name."""
    values = {"start_date": d(1), "end_date": d(31), **fields}
    return ProjectRepository().add(Project(id=name, name=name, **values))


def holiday(day: dt.date, name: str = "Nghỉ") -> Holiday:
    return HolidayRepository().add(Holiday(date=day, name=name))


def stored(item: Task) -> Task:
    return TaskRepository().get_or_raise(item.id)


def history(item: Task) -> list[DateChange]:
    return DateChangeRepository().of_task(item.id)


def add_request(**fields: Any) -> AddTaskRequest:
    values = {"title": "Việc mới", "category": TaskCategory.AD_HOC, "planned_date": TODAY, "due_date": d(31)}
    return AddTaskRequest(**{**values, **fields})


def move(mode: MoveMode, *tasks: Task, today: dt.date = TODAY, **fields: Any) -> MoveTasksResponse:
    return MoveTasksService(today).handle(MoveTasksRequest(mode=mode, task_ids=[t.id for t in tasks], **fields))
