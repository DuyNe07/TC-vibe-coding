"""Windows about days and starts: "Dời lịch" (BR-48), "Trùng giờ" (BR-47) and the reason of a late day (BR-13)."""

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, MoveMode, TaskRowDTO
from backend.features.so_tasks.dto.task_dto import MoveTasksRequest, PartMoveDTO
from frontend.features.so_tasks.components.dialog_state import Window, open_dialog, rerun_window
from frontend.features.so_tasks.components.display import DATE_FORMAT, date_text, hours_text, md_escape
from frontend.features.so_tasks.components.feedback import (
    REASON_MAX,
    TIME_CLASH,
    attempt,
    finish,
    needs_reason,
    plain_lines,
    show_problem,
)
from frontend.features.so_tasks.components.submit import Request, call_of, submit
from frontend.features.so_tasks.components.task_fields import duration_input, in_overtime, span_caption, start_input

WIDTHS = [2.6, 1.5, 1.3, 0.8]


@st.dialog("Dời lịch", icon=":material/edit_calendar:")
def move_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    task: TaskRowDTO = window.data["task"]
    st.markdown(f"**{md_escape(task.part_title)}**")
    hours = f" ({hours_text(task.part_hours)} giờ)" if task.part_hours else ""
    now = date_text(task.part_date) + (f", {task.time_text}" if task.time_text else "")
    st.caption(f"Đang là {now}{hours} · Hạn {date_text(task.due_date)}")
    left, right = st.columns(2)
    day = left.date_input("Ngày mới", task.part_date, format=DATE_FORMAT, key=window.key("day"))
    with right:
        start = start_input(task.part_start, key=window.key("start"), label="Giờ mới")
    length = task.part_hours
    if not length and start is not None:  # BR-50 a start needs a duration
        length = duration_input(None, key=window.key("hours"), placeholder="Chọn thời lượng")
    team = [task.assignee_id, *task.co_worker_ids]
    span_caption(start, length, declared=in_overtime(options, team, day, start, length))
    with st.container(horizontal=True, gap="small"):
        save = st.button("Dời", type="primary", disabled=day is None, key=window.key("save"))
        close = st.button("Đóng", key=window.key("close"))
    if save:
        request = MoveTasksRequest(
            mode=MoveMode.PICK_DATE,
            task_ids=[] if task.step_id else [task.id],
            step_ids=[task.step_id] if task.step_id else [],
            target_date=day,
            change_time=True,
            target_time=start,
            target_hours=None if task.part_hours else length,
        )
        submit(window.page, feature, request, in_window=True)
    if close:
        st.rerun()


@st.dialog("Trùng giờ", width="large", icon=":material/event_busy:")
def clash_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    """The request waits here until every task in the way has another time, or the overlap is accepted."""
    request: Request = window.data["request"]
    st.markdown(plain_lines(window.data["message"]))
    moves = {m.part_id: m for m in request.adjustments}  # chosen in an earlier round of the same question
    for column, title in zip(
        st.columns(WIDTHS, gap="small"), ("Việc bị trùng", "Ngày", "Giờ bắt đầu", "Số giờ"), strict=True
    ):
        column.markdown(f":small[:gray[{title}]]")
    editable = False
    for item in window.data["clashes"]:
        name, day_place, start_place, hours = st.columns(WIDTHS, gap="small", vertical_alignment="center")
        due = f" · hạn {date_text(item.due_date)}"
        name.markdown(
            f"{md_escape(item.title)}  \n:small[:gray[{md_escape(item.people_names)} · "
            f"đang {date_text(item.date)}, {item.time_text}{due}]]"
        )
        hours.markdown(f"{hours_text(item.hours)} giờ" if item.hours else ":gray[Chưa ghi]")
        if not item.can_edit:
            day_place.markdown(":small[:gray[Bạn không đổi được giờ của việc này]]")
            continue
        editable = True
        day = day_place.date_input(
            "Ngày",
            item.new_date,
            format=DATE_FORMAT,
            label_visibility="collapsed",
            key=window.key(f"day.{item.part_id}"),
        )
        with start_place:
            start = start_input(
                item.new_start, key=window.key(f"start.{item.part_id}"), label="Giờ bắt đầu", hidden_label=True
            )
        moves[item.part_id] = PartMoveDTO(part_id=item.part_id, new_date=day, new_start=start)
    reason = request.reason
    if message := window.note("reason_needed"):
        st.warning(plain_lines(message), icon=":material/edit_note:")
        reason = st.text_area("Lý do", max_chars=REASON_MAX, key=window.key("reason"))
    with st.container(horizontal=True, gap="small"):
        save = editable and st.button("Lưu tất cả", type="primary", key=window.key("save"))
        keep = st.button("Vẫn để trùng", key=window.key("keep"))
        close = st.button("Bỏ, không đổi", key=window.key("close"))
    if save:
        _save(window, feature, request.model_copy(update={"adjustments": list(moves.values()), "reason": reason}))
    if keep:
        submit(window.page, feature, request.model_copy(update={"allow_clash": True}), in_window=True)
    if close:
        st.rerun()


def _save(window: Window, feature: SoTasksController, request: Request) -> None:
    result, problem = attempt(call_of(feature, request))
    if result is not None:
        finish(window.page, result.message)
    if needs_reason(problem):  # keeps the typed times on screen
        window.set_note("reason_needed", problem.message)
        rerun_window()
    if problem.code == TIME_CLASH:
        open_dialog(window.page, "clash", request=request, message=problem.message, clashes=problem.clashes)
        st.rerun()
    show_problem(problem)


@st.dialog("Ngày mới nằm sau deadline", icon=":material/event_busy:")
def reason_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    request: Request = window.data["request"]
    st.markdown(plain_lines(window.data["message"]))
    reason = st.text_area("Lý do", max_chars=REASON_MAX, key=window.key("reason"))
    with st.container(horizontal=True, gap="small"):
        save = st.button("Dời ngày", type="primary", key=window.key("save"))
        close = st.button("Đóng", key=window.key("close"))
    if save:
        filled = request.model_copy(update={"reason": reason})
        result, problem = attempt(call_of(feature, filled))
        if result is not None:
            finish(window.page, result.message)
        if problem.code == TIME_CLASH:
            open_dialog(window.page, "clash", request=filled, message=problem.message, clashes=problem.clashes)
            st.rerun()
        show_problem(problem)
    if close:
        st.rerun()
