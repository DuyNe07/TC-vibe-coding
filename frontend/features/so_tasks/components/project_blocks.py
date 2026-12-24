"""Screen 3: the window "Dự án" and the plan table of a project (managers)."""

from typing import Any

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, Priority, ProjectStatus
from backend.features.so_tasks.dto.project_dto import (
    PlanRowDTO,
    ProjectRowDTO,
    ProjectsResponse,
    SaveProjectPlanRequest,
    SaveProjectRequest,
)
from frontend.core.base_page import BasePage
from frontend.features.so_tasks.components.dialog_state import Window
from frontend.features.so_tasks.components.display import DATE_FORMAT, member_labels
from frontend.features.so_tasks.components.edit_buffer import (
    ID,
    LINE,
    EditTable,
    edit_table,
    numbered,
    rows_to_save,
)
from frontend.features.so_tasks.components.feedback import (
    ask_reason,
    attempt,
    bump,
    finish,
    forget_reason,
    guarded,
    needs_reason,
    nonce,
    reason_field,
    show_problem,
)
from frontend.features.so_tasks.components.task_fields import DESCRIPTION_MAX, TITLE_MAX

PLAN = "plan"
PLAN_FIELDS = {
    ID: "task_id",
    "Tên việc": "title",
    "Người làm": "assignee_id",
    "Ngày kế hoạch": "planned_date",
    "Deadline": "due_date",
    "Ưu tiên": "priority",
    "Số giờ dự kiến": "estimated_hours",
}
PLAN_COLUMNS = (
    LINE,
    "Tên việc",
    "Người làm",
    "Ngày kế hoạch",
    "Deadline",
    "Trạng thái",
    "Ưu tiên",
    "Số giờ dự kiến",
)


def open_project(page: BasePage) -> str | None:
    return page.state.get("project.id")


def set_open_project(page: BasePage, project_id: str) -> None:
    page.state.set("project.id", project_id)


# ---- window ----
@st.dialog("Dự án", width="large", icon=":material/folder:")
def project_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    project: ProjectRowDTO | None = window.data["project"]
    name = st.text_input("Tên dự án", project.name if project else "", max_chars=TITLE_MAX, key=window.key("name"))
    description = st.text_area(
        "Mô tả", project.description if project else "", max_chars=DESCRIPTION_MAX, key=window.key("description")
    )
    left, middle, right = st.columns(3)
    start_date = left.date_input(
        "Ngày bắt đầu", project.start_date if project else options.today, format=DATE_FORMAT, key=window.key("start")
    )
    end_date = middle.date_input(
        "Ngày kết thúc", project.end_date if project else None, format=DATE_FORMAT, key=window.key("end")
    )
    statuses = list(ProjectStatus)
    status = right.selectbox(
        "Trạng thái",
        statuses,
        index=statuses.index(project.status) if project else 0,
        format_func=lambda s: s.value,
        key=window.key("status"),
    )
    if not st.button("Lưu", type="primary", key=window.key("save")):
        return
    if start_date is None or end_date is None:
        st.warning("Hãy chọn ngày bắt đầu và ngày kết thúc.")
        return
    request = SaveProjectRequest(
        project_id=project.id if project else None,
        name=name,
        description=description,
        start_date=start_date,
        end_date=end_date,
        status=status,
    )
    result = guarded(lambda: feature.save_project(request))
    if result is not None:
        set_open_project(window.page, result.project_id)
        finish(window.page, result.message)


# ---- plan table ----
def plan_key(page: BasePage, project_id: str) -> str:
    """Widget key of the plan table: its own counter, so other actions never empty what was typed."""
    return page.key(f"plan.{nonce(page, PLAN)}.{project_id}")


def plan_editor(page: BasePage, feature: SoTasksController, data: ProjectsResponse, project: ProjectRowDTO) -> None:
    table = edit_table(
        page,
        PLAN,
        _plan_rows(data),
        key=plan_key(page, project.id),
        columns=PLAN_COLUMNS,
        column_config=_plan_config(data),
        dates=("Ngày kế hoạch", "Deadline"),
        disabled=(LINE, "Trạng thái"),
    )
    st.caption(
        "Gõ thêm dòng ở cuối bảng, dòng mới được đánh số tiếp theo. "
        "Việc đã Hoàn thành hoặc Hủy không đổi khi lưu. "
        "Muốn bỏ một việc đã lưu, đổi trạng thái việc đó sang Hủy."
    )
    if not table.dirty:
        forget_reason(page, PLAN)
    reason = reason_field(page, PLAN)
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        save = st.button("Lưu kế hoạch", type="primary", key=page.key("save_plan"))
        if table.dirty:
            if st.button("Bỏ thay đổi", key=page.key("drop_plan")):
                forget_reason(page, PLAN)
                bump(page, PLAN)
                st.rerun()
            st.caption("Có thay đổi chưa lưu.")
    if save:
        _save_plan(page, feature, project.id, table, reason)


def _save_plan(page: BasePage, feature: SoTasksController, project_id: str, table: EditTable, reason: str) -> None:
    rows = [
        PlanRowDTO(**{field: row.get(column) for column, field in PLAN_FIELDS.items()})
        for row in rows_to_save(table, keep_removed=True)
    ]
    result, problem = attempt(
        lambda: feature.save_project_plan(SaveProjectPlanRequest(project_id=project_id, rows=rows, reason=reason))
    )
    if result is not None:
        forget_reason(page, PLAN)
        finish(page, result.message, PLAN)
    if needs_reason(problem):
        ask_reason(page, PLAN, problem)
    show_problem(problem)


def _plan_rows(data: ProjectsResponse) -> list[dict[str, Any]]:
    return numbered(
        [
            {
                ID: task.id,
                "Tên việc": task.title,
                "Người làm": task.assignee_id,
                "Ngày kế hoạch": task.planned_date,
                "Deadline": task.due_date,
                "Trạng thái": task.status.value,
                "Ưu tiên": task.priority.value,
                "Số giờ dự kiến": task.estimated_hours,
            }
            for task in data.tasks
        ]
    )


def _plan_config(data: ProjectsResponse) -> dict[str, Any]:
    people = member_labels(data.options.members)
    for task in data.tasks:  # someone who left the team still has a name in the table
        people.setdefault(task.assignee_id, task.assignee_name)
    return {
        LINE: st.column_config.NumberColumn(format="%d", width="small"),
        "Tên việc": st.column_config.TextColumn(max_chars=TITLE_MAX, width=240),
        "Người làm": st.column_config.SelectboxColumn(
            options=list(people), format_func=lambda member_id: people.get(member_id, member_id)
        ),
        "Ngày kế hoạch": st.column_config.DateColumn(format=DATE_FORMAT),
        "Deadline": st.column_config.DateColumn(format=DATE_FORMAT),
        "Trạng thái": st.column_config.TextColumn(),
        "Ưu tiên": st.column_config.SelectboxColumn(options=[p.value for p in Priority]),
        "Số giờ dự kiến": st.column_config.NumberColumn(format="localized"),
    }
