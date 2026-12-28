"""Tab "Các bước" of the window "Chi tiết việc" (BR-42)."""

from collections.abc import Callable
from typing import Any

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import TaskRowDTO
from backend.features.so_tasks.dto.task_dto import StepDTO, StepInputDTO, TaskDetailResponse, UpdateTaskRequest
from frontend.features.so_tasks.components.dialog_state import Window
from frontend.features.so_tasks.components.display import (
    DATE_FORMAT,
    datetime_text,
    day_month,
    md_escape,
    member_labels,
)
from frontend.features.so_tasks.components.feedback import guarded
from frontend.features.so_tasks.components.task_fields import TaskFields

STEP_MAX = 200
WIDTHS = [5, 3, 1]

Save = Callable[..., None]  # keeps the window open and shows the message in it


def steps_tab(
    window: Window, feature: SoTasksController, detail: TaskDetailResponse, done: Callable[[str], None]
) -> None:
    """``done(message)`` = reload the window with this message."""

    def save(message: str, **changes: Any) -> None:
        request = UpdateTaskRequest(task_id=detail.task.id, **_as_stored(detail.task), **changes)
        if guarded(lambda: feature.update_task(request)) is not None:
            done(message)

    people = _people(detail)
    if detail.steps:
        finished = sum(s.is_done for s in detail.steps)
        st.progress(finished / len(detail.steps), text=f"{finished}/{len(detail.steps)} bước xong")
    else:
        st.caption("Chưa có bước nào." + (" Chia nhỏ việc để biết đang làm tới đâu." if detail.can_edit_steps else ""))
    for number, step in enumerate(detail.steps):
        _step(window, detail, number, step, people, save)
    if detail.can_edit_steps:
        _new_steps(window, people, save)
    elif detail.steps and detail.task.can_edit_plan:
        st.caption("Việc đã xong hoặc đã hủy. Mở lại việc để sửa các bước.")


def _as_stored(task: TaskRowDTO) -> dict[str, Any]:
    """Nothing but the steps changes."""
    return {name: getattr(task, name) for name in TaskFields.__dataclass_fields__}


def _people(detail: TaskDetailResponse) -> dict[str, str]:
    """BR-42 only who does the task."""
    task, names = detail.task, member_labels(detail.options.members)
    names.setdefault(task.assignee_id, task.assignee_name)
    return {person: names[person] for person in (task.assignee_id, *task.co_worker_ids) if person in names}


def _step(
    window: Window, detail: TaskDetailResponse, number: int, step: StepDTO, people: dict[str, str], save: Save
) -> None:
    title, info, more = st.columns(WIDTHS, gap="small", vertical_alignment="center")
    name = md_escape(step.title)
    # the state is part of the key: a tick refused or changed by a colleague shows what is stored
    ticked = title.checkbox(
        f"~~{name}~~" if step.is_done else name,
        step.is_done,
        disabled=not detail.can_edit_steps,
        key=window.key(f"step.{step.id}.{int(step.is_done)}"),
    )
    info.markdown(f":small[{_info(step)}]")
    if detail.can_edit_steps:
        with more.popover("Sửa", type="tertiary", key=window.key(f"step_more.{step.id}")):
            _edit(window, detail.steps, number, people, save)
    if ticked != step.is_done:
        save("Đã đánh dấu xong bước." if ticked else "Đã bỏ đánh dấu xong bước.", steps_done={step.id: ticked})


def _info(step: StepDTO) -> str:
    if step.is_done:
        return f":green[{md_escape(step.done_by)} xong {datetime_text(step.done_at)}]"
    due = f"hạn {day_month(step.due_date)}" if step.due_date else ""
    parts = [md_escape(step.assignee_name), f":red[{due}]" if step.is_late else due]
    return " · ".join(part for part in parts if part) or ":gray[Chưa có người và hạn]"


def _edit(window: Window, steps: list[StepDTO], number: int, people: dict[str, str], save: Save) -> None:
    step = steps[number]
    count = window.note("steps.count", 0)  # typed values start afresh after every saved change

    def key(name: str) -> str:
        return window.key(f"step_{name}.{step.id}.{count}")

    title = st.text_input("Tên bước", step.title, max_chars=STEP_MAX, key=key("title"))
    person = _person(people, step.assignee_id, key=key("person"))
    due = st.date_input("Hạn", step.due_date, format=DATE_FORMAT, key=key("due"))
    with st.container(horizontal=True, gap="small"):
        if st.button("Lưu", type="primary", key=key("save")):
            edit = StepInputDTO(id=step.id, title=title, assignee_id=person, due_date=due)
            save("Đã lưu bước.", steps=[edit])
        if st.button("Lên", icon=":material/arrow_upward:", disabled=number == 0, key=key("up")):
            save("Đã đổi thứ tự.", steps=_swapped(steps, number, number - 1))
        if st.button("Xuống", icon=":material/arrow_downward:", disabled=number == len(steps) - 1, key=key("down")):
            save("Đã đổi thứ tự.", steps=_swapped(steps, number, number + 1))
        if st.button("Xóa", icon=":material/delete:", key=key("remove")):
            save("Đã xóa bước.", removed_steps=[step.id])


def _swapped(steps: list[StepDTO], first: int, second: int) -> list[StepInputDTO]:
    """Every step gets its new number, so that equal or missing numbers never matter."""
    order = list(steps)
    order[first], order[second] = order[second], order[first]
    return [
        StepInputDTO(id=s.id, title=s.title, assignee_id=s.assignee_id, due_date=s.due_date, position=i)
        for i, s in enumerate(order, start=1)
    ]


def _person(people: dict[str, str], value: str | None, *, key: str) -> str | None:
    ids = list(people)
    return st.selectbox(
        "Người làm",
        ids,
        index=ids.index(value) if value in people else None,
        format_func=lambda member_id: people.get(member_id, ""),
        placeholder="Có thể để trống",
        key=key,
    )


def _new_steps(window: Window, people: dict[str, str], save: Save) -> None:
    count = window.note("steps.count", 0)
    with st.container(border=True, gap="small"):
        text = st.text_area(
            "Thêm bước",
            placeholder="Mỗi dòng là một bước, ví dụ:\nTính toán ở Excel\nCheck lại với ngành",
            height=110,
            key=window.key(f"new_steps.{count}"),
        )
        left, right = st.columns(2)
        with left:
            person = _person(people, None, key=window.key(f"new_steps_person.{count}"))
        due = right.date_input("Hạn", None, format=DATE_FORMAT, key=window.key(f"new_steps_due.{count}"))
        if st.button("Thêm bước", icon=":material/add:", key=window.key("add_steps")):
            titles = [line.strip() for line in text.splitlines() if line.strip()]
            if not titles:
                st.warning("Hãy nhập tên bước, mỗi dòng một bước.")
                return
            new = [StepInputDTO(title=title, assignee_id=person, due_date=due) for title in titles]
            save(f"Đã thêm {len(new)} bước.", steps=new)
