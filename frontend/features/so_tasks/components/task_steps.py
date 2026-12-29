"""Tab "Các bước" of the window "Chi tiết việc" (BR-42), with the day, start and hours of each step (BR-46)."""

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
    hours_text,
    md_escape,
    member_labels,
)
from frontend.features.so_tasks.components.step_table import step_input, step_table, typed_steps
from frontend.features.so_tasks.components.submit import submit
from frontend.features.so_tasks.components.task_fields import TaskFields, duration_input, start_input

STEP_MAX = 200
WIDTHS = [4.2, 2.3, 2.6, 1]
Save = Callable[..., None]  # keeps the window open and shows the message in it


def steps_tab(
    window: Window, feature: SoTasksController, detail: TaskDetailResponse, done: Callable[[str], None]
) -> None:
    """``done(message)`` = reload the window with this message."""

    opened = window.page.state.opened_with(window.key("save_table"), detail.steps_stamp)

    def save(message: str, **changes: Any) -> None:
        ticks_only = set(changes) == {"steps_done"}  # a tick changes nothing a colleague typed
        request = UpdateTaskRequest(
            task_id=detail.task.id,
            data_stamp=detail.task.data_stamp,
            steps_stamp="" if ticks_only else opened,
            **_as_stored(detail.task),
            **changes,
        )
        submit(window.page, feature, request, in_window=True, done=lambda _: done(message))

    people = _people(detail)
    if detail.steps:
        finished = sum(s.is_done for s in detail.steps)
        st.progress(finished / len(detail.steps), text=f"{finished}/{len(detail.steps)} bước xong")
    else:
        st.caption("Chưa có bước nào." + (" Chia nhỏ việc để biết đang làm tới đâu." if detail.can_edit_steps else ""))
    for number, step in enumerate(detail.steps):
        _step(window, detail, number, step, people, save)
    _totals(detail)
    if detail.can_edit_steps:
        _table(window, detail.steps, save)
        _quick_steps(window, people, save)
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
    title, when, info, more = st.columns(WIDTHS, gap="small", vertical_alignment="center")
    name = md_escape(step.title)
    # the state is part of the key: a tick refused or changed by a colleague shows what is stored
    ticked = title.checkbox(
        f"~~{name}~~" if step.is_done else name,
        step.is_done,
        disabled=not detail.can_edit_steps or step.is_email,
        help="Bước này xong khi email đã gửi, ở phần Email" if step.is_email else None,
        key=window.key(f"step.{step.id}.{int(step.is_done)}"),
    )
    when.markdown(f":small[{_when(step)}]")
    info.markdown(f":small[{_info(step)}]")
    if detail.can_edit_steps:
        with more.popover("Sửa", type="tertiary", key=window.key(f"step_more.{step.id}")):
            _edit(window, detail.steps, number, people, save)
    if ticked != step.is_done:
        save("Đã đánh dấu xong bước." if ticked else "Đã bỏ đánh dấu xong bước.", steps_done={step.id: ticked})


def _when(step: StepDTO) -> str:
    """BR-46: "05/01, 8:00-14:00 · 5 giờ"."""
    day = day_month(step.planned_date) if step.planned_date else ""
    parts = [f"{day}, {step.time_text}" if day and step.time_text else day]
    parts.append(f"{hours_text(step.estimated_hours)} giờ" if step.estimated_hours else "")
    return " · ".join(part for part in parts if part) or ":gray[Chưa xếp ngày]"


def _totals(detail: TaskDetailResponse) -> None:
    hours = sum(s.estimated_hours or 0 for s in detail.steps)
    parts = [f"Tổng {hours_text(hours)} giờ"] if hours else []
    if detail.unplanned_hours:
        parts.append(f"Còn {hours_text(detail.unplanned_hours)} giờ chưa xếp ngày")
    if any(s.planned_date and not s.estimated_hours and not s.is_done for s in detail.steps):
        parts.append("Bước chưa ghi số giờ thì chưa tính vào tải của ngày")
    if parts:
        st.caption(" · ".join(parts))


def _table(window: Window, steps: list[StepDTO], save: Save) -> None:
    """Every step that is left and new ones, typed like in Excel; a row taken out of the table removes the step."""
    left = [s for s in steps if not s.is_done]
    count = window.note("steps.count", 0)
    st.markdown("**Nhập các bước** :small[:gray[(gõ thêm dòng ở cuối bảng)]]")
    rows = step_table(left, key=window.key(f"step_table.{count}"))
    if st.button("Lưu bảng", type="primary", key=window.key("save_table")):
        changed, wrong = typed_steps(rows, left)
        kept = {row.get("id") for row in rows}
        removed = [s.id for s in left if s.id not in kept]
        if wrong:
            st.warning(md_escape(wrong))
        elif changed or removed:
            save("Đã lưu các bước.", steps=changed, removed_steps=removed)
        else:
            st.info("Chưa đổi gì trong bảng.")


def _info(step: StepDTO) -> str:
    if step.is_done:
        return f":green[{md_escape(step.done_by)} xong {datetime_text(step.done_at)}]"
    due = f"hạn {day_month(step.due_date)}" if step.due_date else ""
    mail = ":material/mail: gửi ở phần Email" if step.is_email else ""
    parts = [mail, md_escape(step.assignee_name), f":red[{due}]" if step.is_late else due]
    return " · ".join(part for part in parts if part) or ("" if step.planned_date else ":gray[Chưa có người và hạn]")


def _edit(window: Window, steps: list[StepDTO], number: int, people: dict[str, str], save: Save) -> None:
    step = steps[number]
    count = window.note("steps.count", 0)  # typed values start afresh after every saved change

    def key(name: str) -> str:
        return window.key(f"step_{name}.{step.id}.{count}")

    title = st.text_input("Tên bước", step.title, max_chars=STEP_MAX, key=key("title"))
    person = _person(people, step.assignee_id, key=key("person"))
    day = st.date_input("Ngày làm", step.planned_date, format=DATE_FORMAT, key=key("day"))
    start = start_input(step.start_time, key=key("start"))
    hours = duration_input(step.estimated_hours, key=key("hours"))
    due = st.date_input("Hạn của bước", step.due_date, format=DATE_FORMAT, key=key("due"))
    with st.container(horizontal=True, gap="small"):
        if st.button("Lưu", type="primary", key=key("save")):
            edit = step_input(
                step,
                title=title,
                assignee_id=person,
                due_date=due,
                planned_date=day,
                start_time=start,
                estimated_hours=hours,
            )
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
    return [step_input(s, position=i) for i, s in enumerate(order, start=1)]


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


def _quick_steps(window: Window, people: dict[str, str], save: Save) -> None:
    """Many names at once, without days."""
    count = window.note("steps.count", 0)
    with st.expander("Gõ nhanh nhiều tên bước"):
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
