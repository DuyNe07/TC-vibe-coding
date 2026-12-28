"""Screen 2: "Lịch": the month (default) or the week of every person."""

import datetime as dt

import streamlit as st

from backend.core.gateway import gateway
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.week_dto import GetWeekRequest, MonthDTO, WeekResponse
from frontend.core.base_page import BasePage
from frontend.core.components import empty_state, panel
from frontend.features.so_tasks.components.day_board import LEGEND, DayBoard
from frontend.features.so_tasks.components.dialog_state import open_dialog
from frontend.features.so_tasks.components.display import date_text, today_vn
from frontend.features.so_tasks.components.feedback import nonce, show_flash
from frontend.features.so_tasks.components.filters import category_filter, chosen_member, member_filter
from frontend.features.so_tasks.components.month_grid import month_grid
from frontend.features.so_tasks.components.overtime_dialog import overtime_window
from frontend.features.so_tasks.components.task_actions import task_actions, undo_button, undo_move
from frontend.features.so_tasks.components.task_dialogs import add_task_button, render_task_dialog
from frontend.features.so_tasks.components.week_grid import week_grid

ANY_DAY = "week.any_day"  # a day of the week on screen, None = this week
ANY_MONTH = "month.any_day"  # a day of the month on screen, None = this month
MONTH, WEEK = "Tháng", "Tuần"
DRAG_HINT = "Kéo một việc sang ngày khác để dời lịch; việc bị trùng giờ ở ngày đó tự dời theo."


class WeekPage(BasePage):
    title = "Lịch"
    icon = "📅"
    slug = "lich-tuan"  # kept: bookmarks and granted rights use it
    description = "Việc nào vào ngày nào, ai quá tải, ai còn trống."
    menu_group = "Công việc"

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(SoTasksController)
        top = st.container(horizontal=True, vertical_alignment="center", gap="small")
        with panel("Bộ lọc", icon="🔎"):
            view_place, left, right = st.columns([0.8, 1.8, 1.2])
            view = view_place.segmented_control(
                "Kiểu xem",
                [MONTH, WEEK],
                default=MONTH,
                required=True,
                key=self.key("view"),
                persist_state="session",
            )
            with left:
                category = category_filter(self)
        member_id = chosen_member(self)
        by_month = view != WEEK
        week = feature.get_week(
            GetWeekRequest(
                any_day=self.state.get(ANY_DAY),
                category=category,
                member_id=member_id,
                month=(self.state.get(ANY_MONTH) or today_vn()) if by_month else None,
            )
        )
        undo = False
        with top:
            add_task_button(self, week.options)
            if (week.options.is_member or week.options.is_manager) and st.button(
                "Tăng ca", icon=":material/more_time:", key=self.key("overtime")
            ):
                shown = week.month.first if week.month is not None else week.friday
                open_dialog(self, "overtime", month=shown.replace(day=1))
            if week.month is not None:
                undo = not week.notice and undo_button(self, key=self.key("undo_month"))
                self._month_buttons(week.month)
            else:
                self._week_buttons(week)
        if week.options.is_manager:
            with right:
                member_filter(self, week.options)
        if undo:
            undo_move(self, feature)
        if week.notice:
            st.info(week.notice)
        elif week.month is not None:
            if week.month.task_count == 0:
                empty_state("Tháng này chưa có việc nào.")
            st.markdown(f":small[{LEGEND} · {DRAG_HINT}]")
            place, board = st.container(), DayBoard(self, "month")
            month_grid(self, board, week.month, show_person=week.options.is_manager)
            with place:
                board.move_dropped(feature)
        else:
            mark = f"{nonce(self)}.{week.monday:%Y%m%d}.{category.name if category else ''}.{member_id or ''}"
            self._grid(feature, week, mark)
        render_task_dialog(self, feature, week.options, {"overtime": overtime_window})

    def _month_buttons(self, month: MonthDTO) -> None:
        for label, icon, day, disabled in (
            ("Tháng trước", ":material/chevron_left:", month.first - dt.timedelta(days=1), False),
            ("Hôm nay", None, None, month.is_this_month),
            ("Tháng sau", ":material/chevron_right:", month.first + dt.timedelta(days=31), False),
        ):
            st.button(
                label,
                icon=icon,
                disabled=disabled,
                key=self.key(label),
                on_click=self.state.set,
                args=(ANY_MONTH, day),
            )
        st.markdown(f"**Tháng {month.first:%m/%Y}**")

    def _week_buttons(self, week: WeekResponse) -> None:
        for label, icon, day, disabled in (
            ("Tuần trước", ":material/chevron_left:", week.monday - dt.timedelta(days=7), False),
            ("Tuần này", None, None, week.is_this_week),
            ("Tuần sau", ":material/chevron_right:", week.monday + dt.timedelta(days=7), False),
        ):
            st.button(
                label,
                icon=icon,
                disabled=disabled,
                key=self.key(label),
                on_click=self.state.set,
                args=(ANY_DAY, day),
            )
        st.markdown(f"**{date_text(week.monday)} - {date_text(week.friday)}**")

    def _grid(self, feature: SoTasksController, week: WeekResponse, mark: str) -> None:
        bar = st.container(border=True)
        if week.task_count == 0:
            empty_state("Tuần này chưa có việc nào.")
        st.markdown(f":small[{LEGEND}]")
        place, board = st.container(), DayBoard(self, "week")
        selected = week_grid(self, board, week, mark=mark) if week.rows else []
        with place:
            board.move_dropped(feature)
        with bar:
            task_actions(
                self,
                feature,
                selected,
                hint=f"{DRAG_HINT} Hoặc tick vào ô của việc cần dời ngày, đổi trạng thái. Bấm tên việc để xem chi tiết.",
                with_time=True,
            )
