"""Fields of one task: the same block in "Thêm việc" and in "Chi tiết việc"."""

import datetime as dt
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, replace

import streamlit as st

from backend.features.so_tasks.dto.common_dto import (
    DURATIONS,
    FormOptionsDTO,
    Priority,
    TaskCategory,
    WorkSpan,
    duration_text,
)
from frontend.features.so_tasks.components.display import DATE_FORMAT, member_labels, staff_only

TITLE_MAX = 200
DESCRIPTION_MAX = 2000
OTHER = "Khác"


@dataclass(frozen=True)
class TaskFields:
    title: str = ""
    category: TaskCategory = TaskCategory.AD_HOC
    project_id: str | None = None
    assignee_id: str | None = None
    co_worker_ids: Sequence[str] = ()
    planned_date: dt.date | None = None
    start_time: dt.time | None = None
    due_date: dt.date | None = None
    priority: Priority = Priority.MEDIUM
    estimated_hours: float | None = None
    description: str = ""


EVERY_FIELD = frozenset(TaskFields.__dataclass_fields__)


def duration_input(
    value: float | None, *, key: str, disabled: bool = False, placeholder: str = "Có thể để trống"
) -> float | None:
    """BR-50 a usual duration, or "Khác" with the hours typed; a stored one that is no usual choice is shown too."""
    choices = [None, *sorted({*DURATIONS, *([value] if value else [])}), OTHER]
    chosen = st.selectbox(
        "Thời lượng",
        choices,
        index=choices.index(value) if value else 0,
        format_func=lambda h: placeholder if h is None else h if h == OTHER else duration_text(h),
        disabled=disabled,
        key=key,
    )
    if chosen != OTHER:
        return chosen
    return st.number_input(
        "Số giờ", value=None, min_value=0.0, max_value=200.0, step=0.5, placeholder="Ví dụ 12", key=f"{key}_other"
    )


def start_input(
    value: dt.time | None,
    *,
    key: str,
    disabled: bool = False,
    label: str = "Giờ bắt đầu",
    hidden_label: bool = False,
) -> dt.time | None:
    """BR-45, may stay empty."""
    return st.time_input(
        label,
        value,
        step=dt.timedelta(minutes=15),
        disabled=disabled,
        label_visibility="collapsed" if hidden_label else "visible",
        key=key,
    )


def span_caption(start: dt.time | None, hours: float | None, *, declared: bool = False) -> None:
    """What the start and the duration mean on the clock, before anything is saved. ``declared`` = inside overtime."""
    if start is None:
        return
    if not hours:
        st.caption("Có giờ bắt đầu thì hãy chọn thời lượng.")
        return
    span = WorkSpan(start=start, hours=hours)
    if span.fits_the_day:
        first, last = span.text.split("-")
        st.caption(
            f"Làm từ {first} đến {last}."
            + (" Ngoài giờ làm việc 8:00-17:00." if span.is_outside_hours and not declared else "")
        )


def in_overtime(
    options: FormOptionsDTO, people: Collection[str], day: dt.date | None, start: dt.time | None, hours: float | None
) -> bool:
    """BR-54 everybody declared overtime around this time."""
    if start is None or not hours:
        return False
    span = WorkSpan(start=start, hours=hours)
    declared = {o.member_id: WorkSpan(start=o.start_time, hours=o.hours) for o in options.overtime if o.date == day}
    return bool(people) and all(
        p in declared and declared[p].begin <= span.begin and span.end <= declared[p].end for p in people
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
    left, right = st.columns(2)
    with left:
        # another key when it is locked: a person picked for a project is not kept outside it
        person_key = key("assignee" if choosing else "assignee_locked")
        name = "Người làm chính" if category == TaskCategory.PROJECT else "Người làm"
        assignee_id = person_input(people, start.assignee_id, disabled=not choosing, key=person_key, label=name)
    due_date = right.date_input(
        "Deadline", start.due_date, format=DATE_FORMAT, disabled=off("due_date"), key=key("due")
    )
    co_workers: list[str] = []
    if category == TaskCategory.PROJECT and (choosing or start.co_worker_ids):
        co_workers = _co_workers(options, people, start, key=key, disabled=not choosing)
    left, middle, right = st.columns(3)
    planned_date = left.date_input(
        "Ngày kế hoạch", start.planned_date, format=DATE_FORMAT, disabled=off("planned_date"), key=key("planned")
    )
    with middle:
        start_time = start_input(start.start_time, disabled=off("start_time"), key=key("start"))
    with right:
        hours = duration_input(start.estimated_hours, disabled=off("estimated_hours"), key=key("hours"))
    team = [person for person in (assignee_id, *co_workers) if person]
    span_caption(start_time, hours, declared=in_overtime(options, team, planned_date, start_time, hours))
    priority = priority_input(start.priority, disabled=off("priority"), key=key("priority"))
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
        start_time=start_time,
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
