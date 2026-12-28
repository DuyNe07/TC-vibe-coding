"""Screen 5: "Tổng quan", members only look (BR-37)."""

import calendar
from typing import Any

import streamlit as st

from backend.core.gateway import gateway
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import TaskStatus
from backend.features.so_tasks.dto.overview_dto import OverviewRequest, OverviewResponse
from frontend.core.base_page import BasePage
from frontend.core.components import (
    bar_chart,
    data_table,
    download_button,
    empty_state,
    panel,
    pie_chart,
    section_title,
    stat_row,
)
from frontend.features.so_tasks.components.display import DATE_FORMAT, percent_text, today_vn
from frontend.features.so_tasks.components.feedback import guarded, show_flash
from frontend.features.so_tasks.components.filters import category_filter, chosen_member, member_filter
from frontend.features.so_tasks.components.task_dialogs import render_task_dialog
from frontend.features.so_tasks.components.task_table import NAME, task_table

LATE_COLUMNS = ("Người làm", NAME, "Deadline", "Số ngày trễ", "Trạng thái", "Đang chờ", "Số lần dời")


class OverviewPage(BasePage):
    title = "Tổng quan"
    icon = "📊"
    slug = "tong-quan"
    description = "Tình hình công việc của cả team."
    menu_group = "Quản lý"
    team_view = True  # BR-37

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(SoTasksController)
        with panel("Bộ lọc", icon="🔎"):
            columns = st.columns([1, 1, 2, 1.3])
            request = self._request(columns)
        if request.date_from and request.date_to and request.date_from > request.date_to:
            guarded(lambda: feature.get_overview(request))  # the backend says what is wrong with the dates
            return
        data = feature.get_overview(request)
        with columns[3]:
            member_filter(self, data.options)
        if data.options.is_manager:
            self._export(feature, request, data)
        stat_row(
            [
                ("Tổng số việc", data.total),
                ("Hoàn thành", data.done),
                ("Đang mở", data.open),
                ("Trễ hạn", data.late),
                ("Tỷ lệ đúng hạn", percent_text(data.on_time_percent)),
            ]
        )
        if data.total:
            self._charts(data)
            self._tables(data)
        else:
            empty_state("Không có việc nào trong khoảng ngày này.")
        render_task_dialog(self, feature, data.options)

    def _request(self, columns: list[Any]) -> OverviewRequest:
        today = today_vn()
        last_day = calendar.monthrange(today.year, today.month)[1]
        date_from = columns[0].date_input(
            "Từ ngày", today.replace(day=1), format=DATE_FORMAT, key=self.key("date_from"), persist_state="session"
        )
        date_to = columns[1].date_input(
            "Đến ngày",
            today.replace(day=last_day),
            format=DATE_FORMAT,
            key=self.key("date_to"),
            persist_state="session",
        )
        with columns[2]:
            category = category_filter(self)
        return OverviewRequest(
            date_from=date_from, date_to=date_to, member_id=chosen_member(self), category=category, team_view=True
        )

    def _export(self, feature: SoTasksController, request: OverviewRequest, data: OverviewResponse) -> None:
        if data.total:
            download_button(
                lambda: feature.export_overview(request),
                label="Xuất Excel",
                file_name=f"cong-viec-so_{data.date_from:%Y%m%d}_{data.date_to:%Y%m%d}.xlsx",
                primary=True,
                key=self.key("export"),
            )
        else:
            st.button(
                "Xuất Excel",
                icon=":material/download:",
                disabled=True,
                help="Không có việc nào để xuất. Hãy đổi bộ lọc.",
                key=self.key("export_empty"),
            )

    def _charts(self, data: OverviewResponse) -> None:
        left, right = st.columns([1, 2])
        with left, panel("Tỷ trọng theo phân loại"):
            pie_chart(
                [{"Phân loại": c.category.value, "Số việc": c.count} for c in data.by_category],
                names="Phân loại",
                values="Số việc",
                labels=True,
                height=360,
                key=self.key("by_category"),
            )
        order = list(TaskStatus)
        counts = sorted(data.by_member_status, key=lambda c: order.index(c.status))  # fixed colours
        with right, panel("Số việc theo người và trạng thái"):
            bar_chart(
                [{"Người làm": c.full_name, "Trạng thái": c.status.value, "Số việc": c.count} for c in counts],
                x="Người làm",
                y="Số việc",
                color="Trạng thái",
                stacked=True,
                labels=True,
                key=self.key("by_member"),
            )

    def _tables(self, data: OverviewResponse) -> None:
        section_title("Tổng hợp từng người")
        data_table(
            [
                {
                    "Người làm": m.full_name,
                    "Tổng số việc": m.total,
                    "Hoàn thành": m.done,
                    "Đang mở": m.open,
                    "Trễ hạn": m.late,
                    "Tỷ lệ đúng hạn (%)": percent_text(m.on_time_percent),
                    "Phát sinh": m.ad_hoc,
                    "Định kỳ": m.recurring,
                    "Dự án": m.project,
                    "Số giờ dự kiến": m.hours,
                    "Giờ tăng ca": m.overtime_hours,
                }
                for m in data.members
            ],
            column_config={
                name: st.column_config.NumberColumn(format="localized") for name in ("Số giờ dự kiến", "Giờ tăng ca")
            },
            key=self.key("members"),
        )
        section_title("Việc trễ hạn")
        if data.late_tasks:
            task_table(self, data.late_tasks, name="late", columns=LATE_COLUMNS, selectable=False)
        else:
            empty_state("Không có việc trễ hạn.", icon="👍")
