"""Screen 4: "Việc định kỳ": everybody looks (BR-37), a member declares and plans their own (BR-56)."""

import streamlit as st

from backend.core.base import EmptyRequest
from backend.core.gateway import gateway
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.email_dto import EmailTemplateDTO
from backend.features.so_tasks.dto.recurring_dto import (
    ListRecurringRequest,
    RecurringAccess,
    RecurringRowDTO,
    RepeatKind,
)
from frontend.core.base_page import BasePage
from frontend.core.components import empty_state
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import date_text, hours_text, md_escape
from frontend.features.so_tasks.components.feedback import finish, guarded, show_flash
from frontend.features.so_tasks.components.recurring_dialog import recurring_window
from frontend.features.so_tasks.components.task_dialogs import render_task_dialog
from frontend.features.so_tasks.components.template_dialog import template_window

WIDTHS = [2, 1.1, 1.4, 1.3, 1.3, 1.1]


class RecurringPage(BasePage):
    title = "Việc định kỳ"
    icon = "🔁"
    slug = "viec-dinh-ky"
    description = "Khai báo một lần, mỗi tuần hoặc mỗi tháng tự có việc."
    menu_group = "Quản lý"

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(SoTasksController)
        data = feature.list_recurring(ListRecurringRequest(team_view=True))
        if data.options.is_manager or data.options.is_member:
            self._buttons(feature, data.templates, manager=data.options.is_manager)
        self._list(data.items, data.templates)
        windows = {"recurring": recurring_window, "templates": template_window}
        render_task_dialog(self, feature, data.options, windows)

    def _buttons(self, feature: SoTasksController, templates: list[EmailTemplateDTO], *, manager: bool) -> None:
        with st.container(horizontal=True, gap="small"):
            if st.button("Thêm việc định kỳ", type="primary", icon=":material/add:", key=self.key("add")):
                open_dialog(self, "recurring", item=None, templates=templates)
            if st.button("Mẫu email", icon=":material/mail:", key=self.key("templates")):
                open_dialog(self, "templates", templates=templates)
            create = manager and st.button(
                "Tạo việc đến hạn ngay", icon=":material/event_repeat:", key=self.key("create_due")
            )
            if not manager:
                st.caption("Bạn tạo việc định kỳ cho mình, và chia bước cho việc được giao.")
        if create:
            result = guarded(lambda: feature.create_due_recurring(EmptyRequest()))
            if result is not None:
                finish(self, result.message)

    def _list(self, items: list[RecurringRowDTO], templates: list[EmailTemplateDTO]) -> None:
        if not items:
            empty_state("Chưa có việc định kỳ nào. Hãy thêm việc đầu tiên.")
        for item in items:
            with st.container(border=True):
                name, person, due, following, more, edit = st.columns(WIDTHS, gap="small", vertical_alignment="center")
                off = "" if item.is_active else " :gray-badge[Ngừng áp dụng]"
                maker = "Tự tạo" if item.self_made else "Được giao"
                if item.created_by_name and not item.self_made:
                    maker += f" · {md_escape(item.created_by_name)}"
                name.markdown(f"**{md_escape(item.title)}**{off}  \n:small[:gray[{maker}]]")
                hours = f"{hours_text(item.total_hours)} giờ" if item.total_hours else "Chưa ghi giờ"
                if item.steps:
                    hours += f", {len(item.steps)} bước"
                for column, label, value in (
                    (person, "Người làm", md_escape(item.assignee_name)),
                    (due, "Lặp lại", _repeat_text(item)),
                    (following, "Hạn kế tiếp", date_text(item.next_due_date)),
                    (more, "Ưu tiên, số giờ", f"{item.priority.value}, {hours}"),
                ):
                    column.markdown(f":small[:gray[{label}]]  \n{value}")
                if item.access != RecurringAccess.NONE:
                    edit.button(
                        "Sửa" if item.access == RecurringAccess.ALL else "Sửa bước",
                        wrap=True,
                        key=self.key(f"edit.{item.id}"),
                        on_click=open_dialog,
                        args=(self, "recurring"),
                        kwargs={"item": item, "templates": templates},
                    )


def _repeat_text(item: RecurringRowDTO) -> str:
    start = f", {item.start_time:%H:%M}" if item.start_time and not item.steps else ""
    return _day_text(item) + start


def _day_text(item: RecurringRowDTO) -> str:
    if item.repeat == RepeatKind.WEEKLY and item.due_weekday is not None:
        return f"{item.due_weekday.value} hằng tuần"
    if item.repeat == RepeatKind.WORKING_DAY:
        return f"Ngày làm việc thứ {item.due_working_day} hằng tháng"
    return f"Ngày {item.due_day} hằng tháng"
