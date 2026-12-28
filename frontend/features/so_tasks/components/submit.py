"""Sending a change that the backend may answer with a question: a reason (BR-13) or times that overlap (BR-47)."""

from collections.abc import Callable
from functools import partial

import streamlit as st

from backend.core.base import BaseResponseDTO
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.task_dto import AddTaskRequest, MoveTasksRequest, UpdateTaskRequest
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.feedback import TIME_CLASH, attempt, finish, needs_reason, show_problem

Request = AddTaskRequest | UpdateTaskRequest | MoveTasksRequest


def call_of(feature: SoTasksController, request: Request) -> Callable[[], BaseResponseDTO]:
    if isinstance(request, AddTaskRequest):
        return partial(feature.add_task, request)
    if isinstance(request, UpdateTaskRequest):
        return partial(feature.update_task, request)
    return partial(feature.move_tasks, request)


def submit(
    page: BasePage,
    feature: SoTasksController,
    request: Request,
    *,
    in_window: bool = False,
    done: Callable[[str], None] | None = None,
) -> None:
    """``in_window``: called from an open window, which gives way to the question.

    ``done(message)`` instead of closing the window and reloading the page."""
    result, problem = attempt(call_of(feature, request))
    if result is not None:
        if done is None:
            finish(page, result.message)
        done(result.message)
        return
    if needs_reason(problem):
        open_dialog(page, "reason", request=request, message=problem.message)
    elif problem.code == TIME_CLASH:
        open_dialog(page, "clash", request=request, message=problem.message, clashes=problem.clashes)
    else:
        show_problem(problem)
        return
    if in_window:
        st.rerun()
