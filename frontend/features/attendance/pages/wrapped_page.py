"""Screen "Wrapped đi làm 2026" (UC-10, UC-11)."""

import streamlit as st

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.core.gateway import gateway
from backend.features.attendance import AttendanceController
from frontend.core.base_page import BasePage
from frontend.core.components import empty_state, show_error
from frontend.features.attendance.components.wrapped_view import wrapped_view


class MyWrappedPage(BasePage):
    title = "Wrapped đi làm 2026"
    icon = "🎁"
    slug = "wrapped"
    description = "Một năm đi làm của riêng bạn."
    menu_group = "Của tôi"

    def render(self) -> None:
        attendance = gateway.open(AttendanceController)
        mine = attendance.get_my_wrapped(EmptyRequest())
        if not mine.employee_code:
            empty_state("Chưa biết bạn là ai trong bảng chấm công.", "Nhập mã nhân viên ở Chấm công của tôi trước.")
            return
        wanted = wrapped_view(mine.data, self.key("view"))
        if mine.outdated:
            st.caption("HR đã cập nhật dữ liệu mới từ lần bạn khởi tạo.")
            wanted = st.button("Khởi tạo lại với dữ liệu mới", key=self.key("again")) or wanted
        if wanted:
            try:
                with st.spinner("Đang dệt Wrapped của bạn. Hãy để nguyên trang này."):
                    attendance.create_my_wrapped(EmptyRequest())
            except AppError as exc:
                show_error(exc)
            else:
                st.rerun()
