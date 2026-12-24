"""Screen 3: the tasks of a project over a few weeks, one line per task (BR-36)."""

import datetime as dt

import streamlit as st

from backend.features.so_tasks.dto.common_dto import TaskRowDTO, TaskStatus
from backend.features.so_tasks.dto.project_dto import ProgressDTO
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.board import limit_of, more_button
from frontend.features.so_tasks.components.display import STATUS_COLORS, day_month, md_escape
from frontend.features.so_tasks.components.task_card import title_button

FIRST_WEEK = "project.first_week"  # (project id, any day of the first week); another project starts afresh
LINES = "progress"
JUMP = dt.timedelta(weeks=4)


def first_week(page: BasePage, project_id: str | None) -> dt.date | None:
    chosen, day = page.state.get(FIRST_WEEK, (None, None))
    return day if chosen is not None and chosen == project_id else None


def week_progress(page: BasePage, progress: ProgressDTO, project_id: str) -> None:
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown("**Tiến độ theo tuần**")
        for label, icon, day in (
            ("Các tuần trước", ":material/chevron_left:", progress.mondays[0] - JUMP),
            ("Về mặc định", None, None),
            ("Các tuần sau", ":material/chevron_right:", progress.mondays[0] + JUMP),
        ):
            st.button(
                label,
                icon=icon,
                key=page.key(f"progress.{label}"),
                on_click=page.state.set,
                args=(FIRST_WEEK, (project_id, day)),
            )
    widths = [2.6, *([1] * len(progress.mondays))]
    with st.container(border=True, gap="small"):
        heads = st.columns(widths, gap="xsmall", vertical_alignment="center")
        heads[0].markdown("**Việc**")
        for head, monday in zip(heads[1:], progress.mondays, strict=True):
            now = monday == progress.this_monday
            head.markdown(":primary-badge[Tuần này]" if now else f":small[Tuần {day_month(monday)}]")
        for row in progress.rows[: limit_of(page, LINES)]:
            cells = st.columns(widths, gap="xsmall", vertical_alignment="center")
            with cells[0], st.container(gap="xxsmall"):
                title_button(page, row.task, spot="progress")
                dates = f"{day_month(row.task.planned_date)} đến {day_month(row.task.due_date)}"
                st.caption(f"{md_escape(row.task.assignee_name)} · {dates}")
            for cell, runs in zip(cells[1:], row.weeks, strict=True):
                if runs:
                    cell.markdown(_mark(row.task))
        more_button(page, LINES, len(progress.rows))


def _mark(task: TaskRowDTO) -> str:
    if task.is_late:
        return ":red-badge[Trễ]"
    text = "Đang chờ" if task.status == TaskStatus.WAITING else task.status.value  # a week is a narrow column
    return f":{STATUS_COLORS[task.status]}-badge[{text}]"
