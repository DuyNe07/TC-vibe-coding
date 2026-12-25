"""Fields of one task: the same block in "Thêm việc" and in "Chi tiết việc"."""

import datetime as dt
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, replace

import streamlit as st

from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, Priority, TaskCategory
from frontend.features.so_tasks.components.display import DATE_FORMAT, member_labels, staff_only

TITLE_MAX = 200
DESCRIPTION_MAX = 2000


@dataclass(frozen=True)
class TaskFields:
    title: str = ""
    category: TaskCategory = TaskCategory.AD_HOC
    project_id: str | None = None
    assignee_id: str | None = None
    co_worker_ids: Sequence[str] = ()
    planned_date: dt.date | None = None
    due_date: dt.date | None = None
    priority: Priority = Priority.MEDIUM
    estimated_hours: float | None = None
    description: str = ""


EVERY_FIELD = frozenset(TaskFields.__dataclass_fields__)


def hours_input(value: float | None, *, key: str, disabled: bool = False) -> float | None:
    return st.number_input(
        "Số giờ dự kiến",
        value=value,
        min_value=0.0,
        step=0.5,
        format="%.2f",
        placeholder="Có thể để trống",
        disabled=disabled,
        key=key,
    )


def priority_input(value: Priority, *, key: str, disabled: bool = False) -> Priority:
    return st.segmented_control(
        "Ưu tiên",
        list(Priority),
        default=value,
        required=True,
        format_func=lambda p: p.value,
        disabled=disabled,
        key=key,
    )


def person_input(
    labels: dict[str, str], value: str | None, *, key: str, disabled: bool = False, label: str = "Người làm"
) -> str | None:
    ids = list(labels)
    return st.selectbox(
        label,
        ids,
        index=ids.index(value) if value in labels else None,
        format_func=lambda member_id: labels.get(member_id, ""),
        placeholder="Chọn người làm",
        disabled=disabled,
        key=key,
    )


def task_fields(
    options: FormOptionsDTO,
    start: TaskFields,
    *,
    key: Callable[[str], str],
    categories: Sequence[TaskCategory] = (TaskCategory.AD_HOC, TaskCategory.PROJECT),
    editable: Collection[str] = EVERY_FIELD,
    names: tuple[str, str] = ("", ""),
    assign: bool = False,
) -> TaskFields:
    """``names`` = (person, project) of ``start``, shown even when they can no longer be chosen.

    ``assign``: the person may also be chosen inside a project whose tasks one may give to others (BR-39)."""
    person, project = names
    everybody = options.members if options.is_manager else staff_only(options.members, options.my_member_id)
    people = member_labels(everybody)
    if start.assignee_id:
        people.setdefault(start.assignee_id, person)
    projects = {p.id: p.name for p in options.projects}
    if start.project_id:
        projects.setdefault(start.project_id, project)

    def off(field: str) -> bool:
        return field not in editable

    title = st.text_input("Tên việc", start.title, max_chars=TITLE_MAX, disabled=off("title"), key=key("title"))
    left, right = st.columns(2)
    with left:
        category = st.segmented_control(
            "Phân loại",
            list(categories),
            default=start.category,
            required=True,
            format_func=lambda c: c.value,
            disabled=off("category"),
            key=key("category"),
        )
    project_id = None
    if category == TaskCategory.PROJECT:
        ids = list(projects)
        project_id = right.selectbox(
            "Dự án",
            ids,
            index=ids.index(start.project_id) if start.project_id in projects else None,
            format_func=lambda i: projects.get(i, ""),
            placeholder="Chọn dự án",
            disabled=off("project_id"),
            key=key("project"),
        )
    choosing = not off("assignee_id") or (assign and any(p.id == project_id and p.can_assign for p in options.projects))
    columns = st.columns(3)
    with columns[0]:
        # another key when it is locked: a person picked for a project is not kept outside it
        person_key = key("assignee" if choosing else "assignee_locked")
        name = "Người làm chính" if category == TaskCategory.PROJECT else "Người làm"
        assignee_id = person_input(people, start.assignee_id, disabled=not choosing, key=person_key, label=name)
    planned_date = columns[1].date_input(
        "Ngày kế hoạch", start.planned_date, format=DATE_FORMAT, disabled=off("planned_date"), key=key("planned")
    )
    due_date = columns[2].date_input(
        "Deadline", start.due_date, format=DATE_FORMAT, disabled=off("due_date"), key=key("due")
    )
    co_workers: list[str] = []
    if category == TaskCategory.PROJECT and (choosing or start.co_worker_ids):
        co_workers = _co_workers(options, people, start, key=key, disabled=not choosing)
    left, right = st.columns(2)
    with left:
        priority = priority_input(start.priority, disabled=off("priority"), key=key("priority"))
    with right:
        hours = hours_input(start.estimated_hours, disabled=off("estimated_hours"), key=key("hours"))
    description = st.text_area(
        "Mô tả", start.description, max_chars=DESCRIPTION_MAX, disabled=off("description"), key=key("description")
    )
    typed = TaskFields(
        title=title,
        category=category,
        project_id=project_id,
        assignee_id=assignee_id,
        co_worker_ids=[person for person in co_workers if person != assignee_id],
        planned_date=planned_date,
        due_date=due_date,
        priority=priority,
        estimated_hours=hours,
        description=description,
    )
    # a field the user may not change is sent as it is stored now, never as it was when the window opened
    locked = {field for field in EVERY_FIELD if off(field)} - ({"assignee_id"} if choosing else set())
    locked.discard("co_worker_ids")  # drawn and locked by its own list
    return replace(typed, **{field: getattr(start, field) for field in locked})


def _co_workers(
    options: FormOptionsDTO, people: dict[str, str], start: TaskFields, *, key: Callable[[str], str], disabled: bool
) -> list[str]:
    """BR-41. Somebody already in the task stays in the list, also when one could not choose them oneself."""
    names = member_labels(options.members)
    labels = {**people, **{person: names.get(person, "Người đã nghỉ") for person in start.co_worker_ids}}
    return st.multiselect(
        "Người cùng làm",
        list(labels),
        default=list(start.co_worker_ids),
        format_func=lambda member_id: labels.get(member_id, ""),
        placeholder="Có thể chọn nhiều người",
        help="Vẫn là một việc chung: ai bấm Xong thì việc xong cho cả nhóm",
        disabled=disabled,
        key=key("co_workers" if not disabled else "co_workers_locked"),
    )
