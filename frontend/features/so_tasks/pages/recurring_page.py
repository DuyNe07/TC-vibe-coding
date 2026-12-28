"""Screen 4: "Việc định kỳ", members only look (BR-37)."""

import streamlit as st

from backend.core.base import EmptyRequest
from backend.core.gateway import gateway
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.recurring_dto import ListRecurringRequest, RecurringRowDTO, RepeatKind
from frontend.core.base_page import BasePage
from frontend.core.components import empty_state
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import date_text, hours_text, md_escape
from frontend.features.so_tasks.components.feedback import finish, guarded, show_flash
from frontend.features.so_tasks.components.recurring_dialog import recurring_window
from frontend.features.so_tasks.components.task_dialogs import render_task_dialog

WIDTHS = [2.4, 1.3, 1.4, 1.1, 1.3, 0.7]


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
        if data.options.is_manager:
            self._buttons(feature)
        self._list(data.items, data.options.is_manager)
        render_task_dialog(self, feature, data.options, {"recurring": recurring_window})

    def _buttons(self, feature: SoTasksController) -> None:
        with st.container(horizontal=True, gap="small"):
            if st.button("Thêm việc định kỳ", type="primary", icon=":material/add:", key=self.key("add")):
                open_dialog(self, "recurring", item=None)
            create = st.button("Tạo việc đến hạn ngay", icon=":material/event_repeat:", key=self.key("create_due"))
        if create:
            result = guarded(lambda: feature.create_due_recurring(EmptyRequest()))
            if result is not None:
                finish(self, result.message)

    def _list(self, items: list[RecurringRowDTO], manager: bool) -> None:
        if not items:
            empty_state("Chưa có việc định kỳ nào." + (" Hãy thêm việc đầu tiên." if manager else ""))
        for item in items:
            with st.container(border=True):
                name, person, due, following, more, edit = st.columns(WIDTHS, gap="small", vertical_alignment="center")
                off = "" if item.is_active else " :gray-badge[Ngừng áp dụng]"
                name.markdown(f"**{md_escape(item.title)}**{off}")
                hours = f"{hours_text(item.estimated_hours)} giờ" if item.estimated_hours else "Chưa ghi giờ"
                for column, label, value in (
                    (person, "Người làm", md_escape(item.assignee_name)),
                    (due, "Lặp lại", _repeat_text(item)),
                    (following, "Hạn kế tiếp", date_text(item.next_due_date)),
                    (more, "Ưu tiên, số giờ", f"{item.priority.value}, {hours}"),
                ):
                    column.markdown(f":small[:gray[{label}]]  \n{value}")
                if manager:
                    edit.button(
                        "Sửa",
                        icon=":material/edit:",
                        key=self.key(f"edit.{item.id}"),
                        on_click=open_dialog,
                        args=(self, "recurring"),
                        kwargs={"item": item},
                    )


def _repeat_text(item: RecurringRowDTO) -> str:
    if item.repeat == RepeatKind.WEEKLY and item.due_weekday is not None:
        return f"{item.due_weekday.value} hằng tuần"
    if item.repeat == RepeatKind.WORKING_DAY:
        return f"Ngày làm việc thứ {item.due_working_day} hằng tháng"
    return f"Ngày {item.due_day} hằng tháng"
