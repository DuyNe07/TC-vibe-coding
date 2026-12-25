"""Buttons for the ticked tasks: move the planned date, undo, change the status (Screens 1, 2, 3)."""

from collections.abc import Sequence

import streamlit as st

from backend.core.base import EmptyRequest
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import MoveMode, TaskRowDTO, TaskStatus
from backend.features.so_tasks.dto.task_dto import ChangeStatusRequest, MoveTasksRequest
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import DATE_FORMAT
from frontend.features.so_tasks.components.feedback import (
    STEPS_LEFT,
    attempt,
    finish,
    guarded,
    needs_reason,
    nonce,
    show_problem,
)

WAITING_MAX = 200
HINT = "Tick vào ô đầu dòng để chọn việc cần dời ngày hoặc đổi trạng thái."


def task_actions(
    page: BasePage,
    feature: SoTasksController,
    selected: Sequence[TaskRowDTO],
    *,
    blocked: str = "",
    can_undo: bool = True,
    hint: str = HINT,
) -> None:
    """``blocked`` = why the ticked tasks cannot be changed right now. "Hoàn tác" needs no tick: see ``can_undo``."""
    st.caption(blocked or (f"Đã chọn {len(selected)} việc" if selected else hint))
    ids = [t.id for t in selected]
    move, undo = _move_buttons(page, ids, locked=bool(blocked), can_undo=can_undo)
    status, waiting_for = _status_fields(page, locked=bool(blocked))
    if move is not None:
        move_tasks(page, feature, move)
    elif undo:
        undo_move(page, feature)
    elif status == TaskStatus.CANCELLED and ids:
        open_dialog(page, "cancel", task_ids=ids, titles=[t.title for t in selected])
    elif status is not None:
        request = ChangeStatusRequest(task_ids=ids, status=status, waiting_for=waiting_for)
        change_status(page, feature, request)


def change_status(
    page: BasePage, feature: SoTasksController, request: ChangeStatusRequest, *, in_window: bool = False
) -> None:
    """Asks first when steps are left (BR-42). ``in_window``: called from an open window, which gives way."""
    result, problem = attempt(lambda: feature.change_status(request))
    if result is not None:
        finish(page, result.message)
    if problem is None or problem.code != STEPS_LEFT:
        show_problem(problem)
        return
    open_dialog(page, "steps_left", request=request, message=problem.message)
    if in_window:
        st.rerun()


def undo_button(page: BasePage, *, key: str, disabled: bool = False) -> bool:
    return st.button(
        "Hoàn tác",
        icon=":material/undo:",
        help="Trả lại ngày cũ của lần dời gần nhất hôm nay",
        disabled=disabled,
        key=key,
    )


def undo_move(page: BasePage, feature: SoTasksController) -> None:
    result = guarded(lambda: feature.undo_last_move(EmptyRequest()))
    if result is not None:
        finish(page, result.message)


def move_tasks(page: BasePage, feature: SoTasksController, request: MoveTasksRequest) -> None:
    result, problem = attempt(lambda: feature.move_tasks(request))
    if result is not None:
        finish(page, result.message)
    if needs_reason(problem):
        open_dialog(page, "reason", request=request, message=problem.message)
    else:
        show_problem(problem)


def _move_buttons(
    page: BasePage, ids: list[str], *, locked: bool, can_undo: bool
) -> tuple[MoveTasksRequest | None, bool]:
    """(the move asked for in this run, whether "Hoàn tác" was clicked)."""

    def key(name: str) -> str:
        return page.key(f"{name}.{nonce(page)}")

    request = None
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        for mode, icon, help_text in (
            (MoveMode.NEXT_DAY, ":material/arrow_forward:", "Sang ngày làm việc kế tiếp"),
            (MoveMode.PREVIOUS_DAY, ":material/arrow_back:", "Về ngày làm việc liền trước"),
            (MoveMode.NEXT_WEEK, ":material/next_week:", "Cùng thứ của tuần sau"),
        ):
            if st.button(mode.value, icon=icon, help=help_text, disabled=locked, key=key(mode.name)):
                request = MoveTasksRequest(mode=mode, task_ids=ids)
        target = st.date_input(
            "Dời đến ngày", value=None, format=DATE_FORMAT, width=150, disabled=locked, key=key("target")
        )
        if st.button("Dời", disabled=locked or target is None, help="Hãy chọn ngày trước", key=key("pick_date")):
            request = MoveTasksRequest(mode=MoveMode.PICK_DATE, task_ids=ids, target_date=target)
        undo = undo_button(page, key=key("undo"), disabled=not can_undo)
    return request, undo


def _status_fields(page: BasePage, *, locked: bool) -> tuple[TaskStatus | None, str]:
    """(the new status, "waiting for") when "Đổi trạng thái" was clicked, else (None, "")."""
    number = nonce(page)
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        status = st.selectbox(
            "Trạng thái mới",
            list(TaskStatus),
            index=None,
            format_func=lambda s: s.value,
            placeholder="Chọn trạng thái",
            width=200,
            disabled=locked,
            key=page.key(f"new_status.{number}"),
        )
        waiting_for = ""
        if status == TaskStatus.WAITING:
            waiting_for = st.text_input(
                "Đang chờ ai, chờ gì",
                max_chars=WAITING_MAX,
                width=300,
                disabled=locked,
                key=page.key(f"waiting_for.{number}"),
            )
        clicked = st.button(
            "Đổi trạng thái", disabled=locked or status is None, key=page.key(f"change_status.{number}")
        )
    return (status, waiting_for) if clicked else (None, "")
