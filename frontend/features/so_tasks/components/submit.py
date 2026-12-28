"""Sending a change that the backend may answer with a question: a reason (BR-13) or times that overlap (BR-47)."""

from collections.abc import Callable
from functools import partial

import streamlit as st

from backend.core.base import BaseResponseDTO
from backend.core.exceptions import AppError
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.task_dto import AddTaskRequest, MoveTasksRequest, PartMoveDTO, UpdateTaskRequest
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import day_month
from frontend.features.so_tasks.components.feedback import (
    TIME_CLASH,
    attempt,
    finish,
    needs_reason,
    plain_lines,
    show_problem,
)

Request = AddTaskRequest | UpdateTaskRequest | MoveTasksRequest


def call_of(feature: SoTasksController, request: Request) -> Callable[[], BaseResponseDTO]:
    if isinstance(request, AddTaskRequest):
        return partial(feature.add_task, request)
    if isinstance(request, UpdateTaskRequest):
        return partial(feature.update_task, request)
    return partial(feature.move_tasks, request)


def _places(problem: AppError | None) -> list[PartMoveDTO]:
    """The free place the backend found for every task in the way; [] when one of them has none (BR-47)."""
    clashes = problem.clashes if problem is not None and problem.code == TIME_CLASH else []
    if not all(c.can_edit and c.new_date and c.new_start for c in clashes):
        return []
    return [PartMoveDTO(part_id=c.part_id, new_date=c.new_date, new_start=c.new_start) for c in clashes]


def submit(
    page: BasePage,
    feature: SoTasksController,
    request: Request,
    *,
    in_window: bool = False,
    done: Callable[[str], None] | None = None,
    make_room: bool = False,
) -> None:
    """``in_window``: called from an open window, which gives way to the question.

    ``done(message)`` instead of closing the window and reloading the page.
    ``make_room``: the tasks in the way go to the free places found by the backend, without asking."""
    result, problem = attempt(call_of(feature, request))
    pushed = ""
    if make_room and (places := _places(problem)):
        names = (
            f"{c.title} ({day_month(c.new_date)} lúc {c.new_start.hour}:{c.new_start:%M})" for c in problem.clashes
        )
        pushed = f" Dời theo vì trùng giờ: {', '.join(names)}."
        request = request.model_copy(update={"adjustments": places})
        result, problem = attempt(call_of(feature, request))
    if result is not None:
        message = result.message + pushed
        if done is None:
            finish(page, message)
        done(message)
        return
    if needs_reason(problem):
        open_dialog(page, "reason", request=request, message=problem.message)
    elif problem.code == TIME_CLASH:
        open_dialog(page, "clash", request=request, message=problem.message, clashes=problem.clashes)
    else:
        show_problem(problem)
        if make_room:  # dropped far below the message
            st.toast(plain_lines(problem.message), icon=":material/error:", duration="long")
        return
    if in_window:
        st.rerun()
