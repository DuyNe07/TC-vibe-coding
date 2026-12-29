"""Screen 6: "Cài đặt" (managers)."""

import streamlit as st

from backend.core.base import EmptyRequest
from backend.core.gateway import gateway
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.settings_dto import (
    HolidayDTO,
    HolidayInputDTO,
    MemberDTO,
    MemberInputDTO,
    SaveHolidaysRequest,
    SaveMembersRequest,
)
from frontend.core.base_page import BasePage
from frontend.core.components import panel
from frontend.features.so_tasks.components.display import DATE_FORMAT
from frontend.features.so_tasks.components.edit_buffer import ID, LINE, edit_table, numbered, rows_to_save
from frontend.features.so_tasks.components.feedback import finish, guarded, nonce, show_flash

MEMBERS, HOLIDAYS = "members", "holidays"  # saving one table never empties what was typed in the other
MEMBER_FIELDS = {
    "Tên đăng nhập": "username",
    "Họ tên": "full_name",
    "Trưởng phòng / Trưởng team": "is_lead",
    "Email": "email",
    "Nhận nhắc việc": "receives_reminder",
    "Nhận tổng hợp": "receives_summary",
    "Nhận tổng kết tuần": "receives_weekly",
    "Thứ tự": "sort_order",
    "Còn làm": "is_active",
}
HOLIDAY_FIELDS = {"Ngày": "date", "Tên ngày nghỉ": "name"}


class SettingsPage(BasePage):
    title = "Cài đặt"
    icon = "⚙️"
    slug = "cai-dat"
    description = "Thành viên, người nhận email và ngày nghỉ."
    menu_group = "Quản lý"

    def render(self) -> None:
        show_flash(self.state)
        feature = gateway.open(SoTasksController)
        data = feature.get_settings_view(EmptyRequest())
        st.caption(
            "Email nhắc việc gửi lúc 07:30, thứ 2 đến thứ 6, trừ ngày nghỉ. "
            "Tổng kết tuần gửi cùng lúc vào ngày làm việc đầu tiên của tuần."
        )
        with panel("Thành viên", icon="👥"):
            self._members(feature, data.members, data.members_stamp)
        with panel("Ngày nghỉ", icon="🏖️"):
            self._holidays(feature, data.holidays, data.holidays_stamp)

    def _members(self, feature: SoTasksController, members: list[MemberDTO], stamp: str) -> None:
        stored = [{ID: m.id, **{label: getattr(m, name) for label, name in MEMBER_FIELDS.items()}} for m in members]
        table = edit_table(
            self,
            MEMBERS,
            numbered(stored),
            key=self.key(f"members.{nonce(self, MEMBERS)}"),
            columns=(LINE, *MEMBER_FIELDS),
            column_config={
                LINE: st.column_config.NumberColumn(format="%d", width="small"),
                "Tên đăng nhập": st.column_config.TextColumn(max_chars=50, help="Đúng như tên đăng nhập vào ứng dụng"),
                "Họ tên": st.column_config.TextColumn(max_chars=100),
                "Email": st.column_config.TextColumn(max_chars=200, width="medium"),
                "Nhận nhắc việc": st.column_config.CheckboxColumn(default=True),
                "Nhận tổng hợp": st.column_config.CheckboxColumn(default=False),
                "Nhận tổng kết tuần": st.column_config.CheckboxColumn(
                    default=False, help="Đã xong tuần trước, đang trễ, công việc dự kiến tuần này"
                ),
                "Trưởng phòng / Trưởng team": st.column_config.CheckboxColumn(
                    default=False, help="Được chọn làm người phụ trách dự án; nhân viên không giao việc cho người này"
                ),
                "Thứ tự": st.column_config.NumberColumn(format="%d", step=1, default=1),
                "Còn làm": st.column_config.CheckboxColumn(default=True),
            },
            disabled=(LINE,),
        )
        st.caption(
            "Không xóa thành viên: bỏ tick Còn làm khi người đó nghỉ. "
            "Tick Trưởng phòng / Trưởng team cho người phụ trách dự án; việc này không thay cho cấp quyền."
        )
        if st.button("Lưu thành viên", type="primary", key=self.key("save_members")):
            merged = guarded(lambda: rows_to_save(table, keep_removed=True))
            if merged is None:
                return
            rows = [
                MemberInputDTO(id=row.get(ID), **{name: row.get(label) for label, name in MEMBER_FIELDS.items()})
                for row in merged
            ]
            result = guarded(lambda: feature.save_members(SaveMembersRequest(rows=rows, data_stamp=stamp)))
            if result is not None:
                finish(self, result.message, MEMBERS)

    def _holidays(self, feature: SoTasksController, holidays: list[HolidayDTO], stamp: str) -> None:
        table = edit_table(
            self,
            HOLIDAYS,
            [{ID: h.id, "Ngày": h.date, "Tên ngày nghỉ": h.name} for h in holidays],
            key=self.key(f"holidays.{nonce(self, HOLIDAYS)}"),
            columns=tuple(HOLIDAY_FIELDS),
            column_config={
                "Ngày": st.column_config.DateColumn(format=DATE_FORMAT),
                "Tên ngày nghỉ": st.column_config.TextColumn(max_chars=100, width="large"),
            },
            dates=("Ngày",),
        )
        if st.button("Lưu ngày nghỉ", type="primary", key=self.key("save_holidays")):
            merged = guarded(lambda: rows_to_save(table, keep_removed=False))
            if merged is None:
                return
            rows = [
                HolidayInputDTO(id=row.get(ID), **{name: row.get(label) for label, name in HOLIDAY_FIELDS.items()})
                for row in merged
            ]
            result = guarded(lambda: feature.save_holidays(SaveHolidaysRequest(rows=rows, data_stamp=stamp)))
            if result is not None:
                finish(self, result.message, HOLIDAYS)
