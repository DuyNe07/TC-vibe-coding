"""Screen 7: "Cả team": everybody's day on one screen (BR-34), members only look (BR-37)."""

import streamlit as st

from backend.core.gateway import gateway
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import PersonTodayDTO
from backend.features.so_tasks.dto.task_dto import ListMyTasksRequest
from frontend.core.base_page import BasePage
from frontend.core.components import empty_state
from frontend.features.so_tasks.components.display import date_text, hours_text, md_escape, part_copy
from frontend.features.so_tasks.components.feedback import show_flash
from frontend.features.so_tasks.components.risk_list import risk_list
from frontend.features.so_tasks.components.task_card import title_button
from frontend.features.so_tasks.components.task_dialogs import render_task_dialog

WIDTHS = [1.3, 3.6, 1.7, 0.8, 0.8]


class TeamPage(BasePage):
    title = "Cả team"
    icon = "👥"
    slug = "ca-team"
    description = "Hôm nay ai làm gì, ai quá tải, ai đang trễ."
    menu_group = "Quản lý"
    team_view = True  # BR-37

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(SoTasksController)
        data = feature.list_my_tasks(ListMyTasksRequest(whole_team=True, team_view=True))
        if not data.people:
            empty_state("Chưa có thành viên nào.", "Hãy thêm thành viên ở màn hình Cài đặt.")
        else:
            st.markdown(f"**Hôm nay {date_text(data.options.today)}**")
            for person in data.people:
                self._person(person)
            risk_list(self, data.risks)
        render_task_dialog(self, feature, data.options)

    def _person(self, person: PersonTodayDTO) -> None:
        with st.container(border=True):
            name, tasks, load, late, opened = st.columns(WIDTHS, gap="small", vertical_alignment="center")
            name.markdown(f"**{md_escape(person.full_name)}**")
            with tasks, st.container(gap="xxsmall"):
                if not person.tasks:
                    st.caption("Hôm nay chưa có việc")
                for task in person.tasks:
                    title = md_escape(task.title if task.is_late else task.part_title)
                    if task.time_text and not task.is_late:
                        title = f"**{task.time_text}** {title}"
                    label = f":red[{title} (trễ {task.days_late} ngày)]" if task.is_late else title
                    title_button(self, task, spot="team", label=label, copy=f"{part_copy(task)}.{person.member_id}")
            with load:
                text = f"{hours_text(person.hours)}/{hours_text(person.limit_hours)} giờ"
                st.progress(min(person.hours / person.limit_hours, 1.0), text=text)
                if person.overloaded:
                    st.badge("Quá tải", color="red", icon=":material/warning:")
            late.metric("Trễ hạn", person.late_count)
            opened.metric("Đang mở", person.open_count)
