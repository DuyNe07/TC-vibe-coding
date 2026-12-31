"""Landing page of "Chấm công": the attendance of the logged-in user (UC-04, UC-05, UC-06)."""

import streamlit as st

from backend.core.base import EmptyRequest
from backend.core.exceptions import BusinessRuleViolation
from backend.core.gateway import gateway
from backend.features.attendance import AttendanceController
from backend.features.attendance.dto.profile_dto import MyProfileResponse
from backend.features.attendance.dto.timesheet_dto import MyTimesheetRequest
from frontend.core.base_page import BasePage
from frontend.core.components import empty_state, show_error
from frontend.features.attendance.components.day_marks import updated_text
from frontend.features.attendance.components.person_view import render_person
from frontend.features.attendance.components.profile_dialog import profile_dialog


class MyAttendancePage(BasePage):
    title = "Chấm công của tôi"
    icon = "🧵"
    description = "Giờ vào ra, ngày công và ngày phép của riêng bạn trong từng kỳ lương."
    menu_group = "Của tôi"

    def render(self) -> None:
        attendance = gateway.open(AttendanceController)
        profile = attendance.get_my_profile(EmptyRequest())
        if not profile.complete:
            empty_state(
                "Chưa biết bạn là ai trong bảng chấm công.", "Nhập mã nhân viên và email một lần là xong.", icon="🧵"
            )
            clicked = st.button("Nhập mã nhân viên", type="primary", key=self.key("profile.open"))
            if clicked or not self.state.get("asked"):  # opens by itself once; closing it does not trap the user
                self.state.set("asked", True)
                profile_dialog(profile.suggested_email, self.key)
            return
        st.session_state.pop(self.key("profile.done"), None)
        chosen = st.session_state.get(self.key("period"))
        try:
            found = attendance.get_my_timesheet(MyTimesheetRequest(period_key=chosen or ""))
        except BusinessRuleViolation as exc:  # the name behind the code is another one (BR-10)
            show_error(exc)
            self._correct_code(profile)
            return
        view = found.person
        if view is None:
            empty_state(
                f"Chưa có dữ liệu chấm công của mã {profile.employee_code}.",
                "Lịch sẽ hiện ra khi HR tải lên file có mã này.",
            )
            self._correct_code(profile)
            return
        if found.data_date:
            self.corner.caption(updated_text(found.data_date))
        who, when = st.columns([3, 2], vertical_alignment="bottom")
        who.markdown(f"**{view.name}**, mã {view.employee_code}  \n{view.team}")
        labels = {p.key: p.label for p in view.periods}
        when.selectbox("Kỳ lương", list(labels), format_func=labels.get, key=self.key("period"))
        render_person(self, view, "me")

    def _correct_code(self, profile: MyProfileResponse) -> None:
        if not profile.can_correct:
            st.caption("Mã nhân viên sai? Hãy nhờ quản trị viên sửa giúp.")
        elif st.button("Sửa mã nhân viên", icon=":material/edit:", key=self.key("profile.correct")):
            profile_dialog(profile.suggested_email, self.key)
