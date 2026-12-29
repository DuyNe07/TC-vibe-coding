"""Screen 3: the window "Dự án" and the plan table of a project (managers, and who made it: BR-39)."""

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
from frontend.features.so_tasks.components.display import DATE_FORMAT, member_labels, staff_only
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
    "Người cùng làm": "co_worker_ids",
    "Ngày kế hoạch": "planned_date",
    "Deadline": "due_date",
    "Ưu tiên": "priority",
    "Số giờ dự kiến": "estimated_hours",
}
PLAN_COLUMNS = (
    LINE,
    "Tên việc",
    "Người làm",
    "Người cùng làm",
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
    owner_id = _owner(window, project, options)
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
        disabled=project is None or not project.can_close,
        help="Chỉ người phụ trách đóng hoặc mở lại được dự án" if project else "Dự án mới luôn là Đang làm",
        key=window.key("status"),
    )
    if not st.button("Lưu", type="primary", key=window.key("save")):
        return
    if owner_id is None:
        st.warning("Hãy chọn người phụ trách là trưởng phòng hoặc trưởng team.")
        return
    if start_date is None or end_date is None:
        st.warning("Hãy chọn ngày bắt đầu và ngày kết thúc.")
        return
    request = SaveProjectRequest(
        project_id=project.id if project else None,
        data_stamp=project.data_stamp if project else "",
        name=name,
        description=description,
        start_date=start_date,
        end_date=end_date,
        status=status,
        owner_id=owner_id,
    )
    result = guarded(lambda: feature.save_project(request))
    if result is not None:
        set_open_project(window.page, result.project_id)
        finish(window.page, result.message)


def _owner(window: Window, project: ProjectRowDTO | None, options: FormOptionsDTO) -> str | None:
    """BR-40 the person in charge: a Trưởng phòng / Trưởng team; only managers change it later."""
    people = member_labels([m for m in options.members if m.is_lead])
    stored = project.owner_id if project else None
    if not people:
        st.warning("Chưa có trưởng phòng / trưởng team nào. Hãy nhờ sếp hoặc trưởng team đánh dấu ở màn hình Cài đặt.")
    if project is not None and stored:
        people.setdefault(stored, project.owner_name)
    ids = list(people)
    return st.selectbox(
        "Người phụ trách",
        ids,
        index=ids.index(stored) if stored in people else None,
        format_func=lambda member_id: people.get(member_id, ""),
        placeholder="Chọn trưởng phòng hoặc trưởng team",
        disabled=project is not None and not options.is_manager,
        help="Chỉ sếp hoặc trưởng team đổi được người phụ trách" if project else None,
        key=window.key("owner"),
    )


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
        _save_plan(page, feature, project.id, table, reason, data.tasks_stamp)


def _save_plan(
    page: BasePage, feature: SoTasksController, project_id: str, table: EditTable, reason: str, stamp: str
) -> None:
    merged = guarded(lambda: rows_to_save(table, keep_removed=True))
    if merged is None:
        return
    rows = [PlanRowDTO(**{**_cells(row), "co_worker_ids": list(row.get("Người cùng làm") or [])}) for row in merged]
    result, problem = attempt(
        lambda: feature.save_project_plan(
            SaveProjectPlanRequest(project_id=project_id, rows=rows, reason=reason, data_stamp=stamp)
        )
    )
    if result is not None:
        forget_reason(page, PLAN)
        finish(page, result.message, PLAN)
    if needs_reason(problem):
        ask_reason(page, PLAN, problem)
    show_problem(problem)


def _cells(row: dict[str, Any]) -> dict[str, Any]:
    return {field: row.get(column) for column, field in PLAN_FIELDS.items()}


def _plan_rows(data: ProjectsResponse) -> list[dict[str, Any]]:
    return numbered(
        [
            {
                ID: task.id,
                "Tên việc": task.title,
                "Người làm": task.assignee_id,
                "Người cùng làm": list(task.co_worker_ids),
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
    options = data.options
    people = member_labels(options.members if options.is_manager else staff_only(options.members, options.my_member_id))
    names = member_labels(options.members)
    for task in data.tasks:  # someone who left the team still has a name in the table
        people.setdefault(task.assignee_id, task.assignee_name)
        for person in task.co_worker_ids:
            people.setdefault(person, names.get(person, "Người đã nghỉ"))
    return {
        LINE: st.column_config.NumberColumn(format="%d", width="small"),
        "Tên việc": st.column_config.TextColumn(max_chars=TITLE_MAX, width=240),
        "Người làm": st.column_config.SelectboxColumn(
            options=list(people), format_func=lambda member_id: people.get(member_id, member_id)
        ),
        "Người cùng làm": st.column_config.MultiselectColumn(
            options=list(people), format_func=lambda member_id: people.get(member_id, member_id), width="medium"
        ),
        "Ngày kế hoạch": st.column_config.DateColumn(format=DATE_FORMAT),
        "Deadline": st.column_config.DateColumn(format=DATE_FORMAT),
        "Trạng thái": st.column_config.TextColumn(),
        "Ưu tiên": st.column_config.SelectboxColumn(options=[p.value for p in Priority]),
        "Số giờ dự kiến": st.column_config.NumberColumn(format="localized"),
    }
