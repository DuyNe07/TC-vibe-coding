"""Screen 3: "Dự án"."""

import streamlit as st

from backend.core.gateway import gateway
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import ProjectStatus, TaskCategory
from backend.features.so_tasks.dto.project_dto import GetProjectsRequest, ProjectRowDTO, ProjectsResponse
from frontend.core.base_page import BasePage
from frontend.core.components import empty_state, panel, section_title
from frontend.features.so_tasks.components.board import board, status_lanes
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import (
    ALL,
    PROJECT_STATUS_COLORS,
    date_text,
    md_escape,
)
from frontend.features.so_tasks.components.edit_buffer import is_dirty
from frontend.features.so_tasks.components.feedback import show_flash
from frontend.features.so_tasks.components.project_blocks import (
    open_project,
    plan_editor,
    plan_key,
    project_window,
    set_open_project,
)
from frontend.features.so_tasks.components.risk_list import risk_list
from frontend.features.so_tasks.components.task_actions import task_actions
from frontend.features.so_tasks.components.task_dialogs import render_task_dialog
from frontend.features.so_tasks.components.task_table import NAME, WARNING, task_table
from frontend.features.so_tasks.components.week_progress import first_week, week_progress

TASK_COLUMNS = (
    NAME,
    WARNING,
    "Người làm",
    "Ngày kế hoạch",
    "Deadline",
    "Trạng thái",
    "Ưu tiên",
    "Số giờ dự kiến",
)
CARDS_PER_ROW = 3
UNSAVED_PLAN = "Kế hoạch có thay đổi chưa lưu. Hãy bấm Lưu kế hoạch hoặc Bỏ thay đổi trước."


class ProjectPage(BasePage):
    title = "Dự án"
    icon = "📁"
    slug = "du-an"
    description = "Lập kế hoạch dự án, phân bổ việc và theo dõi tiến độ."
    menu_group = "Công việc"
    team_view = True  # BR-39: every member looks at every project

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(SoTasksController)
        top = st.container(horizontal=True, vertical_alignment="bottom", horizontal_alignment="distribute")
        with top:
            picked = st.segmented_control(
                "Trạng thái dự án",
                [ALL, *(s.value for s in ProjectStatus)],
                default=ProjectStatus.ACTIVE.value,
                required=True,
                key=self.key("status"),
                persist_state="session",
            )
        status = None if picked in (None, ALL) else ProjectStatus(picked)
        data = feature.get_projects(
            GetProjectsRequest(
                status=status,
                project_id=open_project(self),
                first_week=first_week(self, open_project(self)),
                team_view=True,
            )
        )
        if top.button("Thêm dự án", type="primary", icon=":material/add:", key=self.key("add_project")):
            open_dialog(self, "project", project=None)
        self._list(data)
        if data.selected is None:
            if data.projects:
                st.caption("Bấm Xem ở một dự án để mở kế hoạch và các việc.")
        else:
            self._project(feature, data, data.selected)
        render_task_dialog(self, feature, data.options, {"project": project_window})

    def _list(self, data: ProjectsResponse) -> None:
        if not data.projects:
            empty_state("Chưa có dự án nào.")
        for first in range(0, len(data.projects), CARDS_PER_ROW):
            row = data.projects[first : first + CARDS_PER_ROW]
            for column, project in zip(st.columns(CARDS_PER_ROW, gap="small"), row, strict=False):
                with column, st.container(border=True, gap="xsmall", height="stretch"):
                    self._card(project)

    def _card(self, project: ProjectRowDTO) -> None:
        st.markdown(f"**{md_escape(project.name)}**")
        with st.container(horizontal=True, gap="small"):
            st.badge(project.status.value, color=PROJECT_STATUS_COLORS[project.status])
            if project.late_count:
                st.badge(f"{project.late_count} việc trễ", color="red", icon=":material/warning:")
            if project.risk_count:
                st.badge(f"{project.risk_count} việc dự kiến trễ", color="red")
        st.caption(_owner_text(project))
        st.caption(f"{date_text(project.start_date)} - {date_text(project.end_date)}")
        done = f"{project.done_count}/{project.task_count} việc xong, {project.progress_percent}%"
        st.progress(project.progress_percent / 100, text=done)
        st.caption(md_escape(", ".join(project.people)) or "Chưa giao cho ai")
        opened = project.id == open_project(self)
        st.button(
            "Đang xem" if opened else "Xem",
            disabled=opened,
            key=self.key(f"see.{project.id}"),
            on_click=set_open_project,
            args=(self, project.id),
        )

    def _project(self, feature: SoTasksController, data: ProjectsResponse, project: ProjectRowDTO) -> None:
        with panel():
            self._project_head(project)
            risk_list(self, data.risks)
            if not project.can_plan:
                st.caption("Bạn dời ngày và đổi trạng thái được việc của mình.")
                cards, tasks = st.tabs(["Bảng việc", "Dời nhiều việc"])
                with cards:
                    self._board(feature, data, project, blocked="")
                with tasks:
                    self._task_list(feature, data, blocked="")
                return
            cards, plan, tasks = st.tabs(["Bảng việc", "Kế hoạch", "Dời nhiều việc"])  # all drawn: typing is never lost
            with plan:
                plan_editor(self, feature, data, project)
            blocked = UNSAVED_PLAN if is_dirty(plan_key(self, project.id)) else ""
            with cards:
                self._board(feature, data, project, blocked=blocked)
            with tasks:
                self._task_list(feature, data, blocked=blocked)

    def _board(
        self, feature: SoTasksController, data: ProjectsResponse, project: ProjectRowDTO, *, blocked: str
    ) -> None:
        """BR-36 the weeks above, the cards below."""
        if blocked:
            st.warning(blocked)
        add = None
        if project.can_plan and project.status == ProjectStatus.ACTIVE:
            add = {"category": TaskCategory.PROJECT, "project_id": project.id}
            st.button(
                "Giao việc trong dự án",
                type="primary",
                icon=":material/add:",
                disabled=bool(blocked),
                key=self.key("assign"),
                on_click=open_dialog,
                args=(self, "add"),
                kwargs=add,
            )
        if not data.tasks:
            empty_state("Chưa có việc nào.")
            return
        if data.progress is not None and data.progress.rows:
            week_progress(self, data.progress, project.id)
        board(self, feature, status_lanes(data.tasks, add=add), locked=bool(blocked))

    def _project_head(self, project: ProjectRowDTO) -> None:
        section_title(md_escape(project.name))
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.badge(project.status.value, color=PROJECT_STATUS_COLORS[project.status])
            st.caption(f"{date_text(project.start_date)} - {date_text(project.end_date)}")
            if project.can_plan and st.button("Sửa dự án", icon=":material/edit:", key=self.key("edit_project")):
                open_dialog(self, "project", project=project)
        made_by = f" · Người tạo: {md_escape(project.created_by_name)}" if project.created_by_name else ""
        st.caption(f"{_owner_text(project)}{made_by}")
        if project.description:
            st.text(project.description)
        st.progress(project.progress_percent / 100, text=f"Hoàn thành {project.progress_percent}%")

    def _task_list(self, feature: SoTasksController, data: ProjectsResponse, *, blocked: str) -> None:
        if not data.tasks:
            empty_state("Chưa có việc nào.")
            return
        bar = st.container(border=True)
        selected = task_table(self, data.tasks, name="project_tasks", columns=TASK_COLUMNS, openable=not blocked)
        with bar:
            task_actions(self, feature, selected, blocked=blocked, can_undo=not blocked)


def _owner_text(project: ProjectRowDTO) -> str:
    if not project.owner_id:
        return "Chưa chọn người phụ trách"
    return f"Phụ trách: {md_escape(project.owner_name)}"
