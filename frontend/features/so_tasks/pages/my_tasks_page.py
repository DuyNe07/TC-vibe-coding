"""Screen 1: "Bảng việc" (landing page): cards by status, deadline or person, or the table with ticks."""

import streamlit as st

from backend.core.gateway import gateway
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import MoveMode, TaskGroup, TaskRowDTO, TaskStatus
from backend.features.so_tasks.dto.task_dto import (
    ListMyTasksRequest,
    MoveTasksRequest,
    MyTasksResponse,
    TaskDateDTO,
)
from frontend.core.base_page import BasePage
from frontend.core.components import editable_table, empty_state, section_title, stat_row
from frontend.features.so_tasks.components.board import Lane, board, status_lanes
from frontend.features.so_tasks.components.display import ALL, DATE_FORMAT, hours_text, md_escape, member_labels
from frontend.features.so_tasks.components.edit_buffer import is_dirty
from frontend.features.so_tasks.components.feedback import (
    ask_reason,
    attempt,
    finish,
    forget_reason,
    needs_reason,
    nonce,
    reason_field,
    show_flash,
    show_problem,
)
from frontend.features.so_tasks.components.filters import category_filter, chosen_member, member_filter
from frontend.features.so_tasks.components.task_actions import task_actions, undo_button, undo_move
from frontend.features.so_tasks.components.task_card import is_open
from frontend.features.so_tasks.components.task_dialogs import add_task_button, render_task_dialog
from frontend.features.so_tasks.components.task_table import NAME, WARNING, ids_mark, task_table

PERSON = "Người làm"  # managers only
COLUMNS = (
    NAME,
    WARNING,
    PERSON,
    "Phân loại",
    "Dự án",
    "Ngày kế hoạch",
    "Deadline",
    "Trạng thái",
    "Ưu tiên",
    "Số giờ dự kiến",
    "Đang chờ",
    "Số lần dời",
)
DATES = "dates"  # its own typed reason
BY_STATUS, BY_DUE, BY_PERSON, TABLE = "Theo trạng thái", "Theo hạn", "Theo người", "Dạng bảng"


class MyTasksPage(BasePage):
    title = "Bảng việc"
    icon = "✅"
    description = "Việc chưa làm, đang làm, đang chờ và đã xong."
    menu_group = "Công việc"

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(SoTasksController)
        head, numbers = st.container(), st.container()
        view_place = st.container()
        with st.container(border=True):
            left, middle, right = st.columns([1.8, 1, 1])
            with left:
                category = category_filter(self)
            keyword = right.text_input("Tìm tên việc", key=self.key("keyword"), persist_state="session")
        request = ListMyTasksRequest(category=category, keyword=keyword, whole_team=True, member_id=chosen_member(self))
        data = feature.list_my_tasks(request)
        manager = data.options.is_manager
        if manager:
            with middle:
                member_filter(self, data.options)
        if data.notice:
            st.info(data.notice)
        else:
            with numbers:
                self._numbers(data)
            with view_place:
                view = self._view(manager=manager)
            with head:
                self._head(feature, data, request, undo=view != TABLE)
            if view == TABLE:
                self._table(feature, data, request)
            else:
                self._cards(feature, data, view, filtered=bool(category or keyword or request.member_id))
        render_task_dialog(self, feature, data.options)

    def _view(self, *, manager: bool) -> str:
        views = [BY_STATUS, BY_DUE, *([BY_PERSON] if manager else []), TABLE]
        return st.segmented_control(
            "Cách xem", views, default=BY_STATUS, required=True, key=self.key("view"), persist_state="session"
        )

    def _head(
        self, feature: SoTasksController, data: MyTasksResponse, request: ListMyTasksRequest, *, undo: bool
    ) -> None:
        name = "Việc của tôi"
        if data.options.is_manager:
            person = member_labels(data.options.members).get(request.member_id or "")
            name = f"Việc của {md_escape(person)}" if person else "Việc của cả team"
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown(f"#### {name}", width="stretch")
            clicked = undo and undo_button(self, key=self.key("undo_top"))
            add_task_button(self, data.options)
        if clicked:
            undo_move(self, feature)

    def _numbers(self, data: MyTasksResponse) -> None:
        numbers = data.summary
        stat_row(
            [
                ("Trễ hạn", numbers.late),
                ("Hạn hôm nay", numbers.due_today),
                ("Đang chờ người khác", numbers.waiting),
                ("Đã xong", numbers.done),
            ]
        )

    # ---- cards ----
    def _cards(self, feature: SoTasksController, data: MyTasksResponse, view: str, *, filtered: bool) -> None:
        if not data.tasks:
            hint = "Hãy thử bỏ bớt bộ lọc." if filtered else "Bấm Thêm việc để bắt đầu."
            empty_state("Chưa có việc nào.", hint)
            return
        if view == BY_DUE:
            lanes = [
                Lane(code=g.code.name, title=f"**{g.label}**", tasks=g.tasks)
                for g in data.groups
                if g.code != TaskGroup.DONE
            ]
        elif view == BY_PERSON:
            lanes = self._person_lanes(data)
        else:
            lanes = status_lanes(data.tasks, add={})
        board(self, feature, lanes)

    def _person_lanes(self, data: MyTasksResponse) -> list[Lane]:
        return [
            Lane(
                code=person.member_id,
                title=f"**{md_escape(person.full_name)}**",
                tasks=[t for t in data.tasks if person.member_id in (t.assignee_id, *t.co_worker_ids) and is_open(t)],
                note=f":small[{hours_text(person.hours)}/{hours_text(person.limit_hours)} giờ hôm nay]"
                + (" :red-badge[Quá tải]" if person.overloaded else ""),
                add={"assignee_id": person.member_id},
                personal=True,
            )
            for person in data.people
        ]

    # ---- table with ticks ----
    def _table(self, feature: SoTasksController, data: MyTasksResponse, request: ListMyTasksRequest) -> None:
        status = st.selectbox(
            "Trạng thái",
            [None, *TaskStatus],
            format_func=lambda s: s.value if s else ALL,
            width=240,
            key=self.key("status"),
            persist_state="session",
        )
        if status is not None:
            data = feature.list_my_tasks(request.model_copy(update={"status": status}))
        bar = st.container(border=True)
        if not data.tasks:
            empty_state("Chưa có việc nào.", "Hãy thử bỏ bớt bộ lọc.")
            with bar:
                task_actions(self, feature, [], hint="Chưa có việc nào để chọn.")
            return
        if st.toggle("Sửa ngày trong bảng", key=self.key("edit_dates")):
            typing = self._date_editor(feature, data)
            with bar:
                task_actions(
                    self,
                    feature,
                    [],
                    blocked="Đang sửa ngày trong bảng. Tắt công tắc để tick chọn việc.",
                    can_undo=not typing,
                )
            return
        forget_reason(self, DATES)
        selected = self._groups(data)
        with bar:
            task_actions(self, feature, selected)

    def _groups(self, data: MyTasksResponse) -> list[TaskRowDTO]:
        selected: list[TaskRowDTO] = []
        columns = [c for c in COLUMNS if c != PERSON or data.options.is_manager]
        for group in data.groups:
            if not group.tasks:
                continue
            title, name = f"{group.label} ({group.count})", f"group_{group.code.value}"
            if group.code != TaskGroup.DONE:
                section_title(title)
                selected += task_table(self, group.tasks, name=name, columns=columns)
                continue
            done = st.expander(title, key=self.key("done"), on_change="rerun")
            if done.open:
                with done:
                    selected += task_table(self, group.tasks, name=name, columns=columns)
        return selected

    def _date_editor(self, feature: SoTasksController, data: MyTasksResponse) -> bool:
        """The planned dates in the cells; returns True while dates are typed but not saved."""
        rows = [
            (group.label, task)
            for group in data.groups
            if group.code != TaskGroup.DONE
            for task in group.tasks
            if task.can_edit_plan
        ]
        if not rows:
            empty_state("Không có việc nào đang mở để sửa ngày.")
            return False
        planned = {task.id: task.planned_date for _, task in rows}
        key = self.key(f"dates.{nonce(self)}.{ids_mark(list(planned))}")
        person = (PERSON,) if data.options.is_manager else ()
        columns = ("Nhóm", NAME, *person, "Deadline", "Ngày kế hoạch", "Trạng thái")
        edited = editable_table(
            [
                {
                    "id": task.id,
                    "Nhóm": label,
                    NAME: task.title,
                    PERSON: task.people_names,
                    "Deadline": task.due_date,
                    "Ngày kế hoạch": task.planned_date,
                    "Trạng thái": task.status.value,
                }
                for label, task in rows
            ],
            key=key,
            column_order=columns,
            column_config={
                NAME: st.column_config.TextColumn(width="large"),
                "Deadline": st.column_config.DateColumn(format=DATE_FORMAT),
                "Ngày kế hoạch": st.column_config.DateColumn(format=DATE_FORMAT, required=True),
            },
            disabled=[c for c in columns if c != "Ngày kế hoạch"],
        )
        changed = [
            TaskDateDTO(task_id=row["id"], new_date=row["Ngày kế hoạch"])
            for row in edited
            if row["Ngày kế hoạch"] != planned[row["id"]]
        ]
        if not changed:
            forget_reason(self, DATES)
        reason = reason_field(self, DATES)
        if st.button("Lưu", type="primary", key=self.key("save_dates")):
            if changed:
                self._save_dates(feature, changed, reason)
            else:
                st.info("Chưa đổi ngày nào.")
        return is_dirty(key)

    def _save_dates(self, feature: SoTasksController, items: list[TaskDateDTO], reason: str) -> None:
        request = MoveTasksRequest(mode=MoveMode.EACH, items=items, reason=reason)
        result, problem = attempt(lambda: feature.move_tasks(request))
        if result is not None:
            forget_reason(self, DATES)
            finish(self, result.message)
        if needs_reason(problem):
            ask_reason(self, DATES, problem)
        show_problem(problem)
