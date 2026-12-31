"""The pop-up asking for the employee code + e-mail, only while the account has none."""

from collections.abc import Callable

import streamlit as st

from backend.core.exceptions import AppError
from backend.core.gateway import gateway
from backend.features.attendance import AttendanceController
from backend.features.attendance.dto.profile_dto import SaveMyProfileRequest, SaveMyProfileResponse


@st.dialog("Nhập mã nhân viên của bạn", icon=":material/fingerprint:", on_dismiss="rerun")
def profile_dialog(suggested_email: str, key: Callable[[str], str]) -> None:
    done_key, ask_key = key("profile.done"), key("profile.ask")
    if (done := st.session_state.get(done_key)) is not None:
        _saved(done, done_key)
        return
    st.write("Chỉ cần nhập một lần để xem chấm công của bạn. Sau này email sẽ dùng để nhắc khi thiếu vân tay.")
    with st.form(key("profile.form"), border=False):
        code = st.text_input("Mã nhân viên", placeholder="Ví dụ: 01234", key=key("profile.code"))
        email = st.text_input("Email", value=suggested_email, placeholder="ten@congty.com.vn", key=key("profile.email"))
        unknown = st.session_state.get(ask_key) == code.strip() != ""
        if unknown:
            st.warning(
                "Mã này chưa có trong dữ liệu chấm công. Kiểm tra lại, hoặc bấm lưu lần nữa nếu mã đã đúng.",
                icon=":material/help:",
            )
        if not st.form_submit_button("Lưu thông tin", type="primary", width="stretch"):
            return
    if not code.strip() or not email.strip():
        st.error("Điền cả mã nhân viên và email.")
        return
    try:
        result = gateway.open(AttendanceController).save_my_profile(
            SaveMyProfileRequest(employee_code=code, email=email, accept_unknown=unknown)
        )
    except AppError as exc:
        st.error(exc.message)
        return
    if result.saved:
        st.session_state[done_key] = result
    else:
        st.session_state[ask_key] = code.strip()
    st.rerun(scope="fragment")


def _saved(done: SaveMyProfileResponse, done_key: str) -> None:
    st.success(
        f"Đã lưu mã nhân viên **{done.employee_code}** và email **{done.email}**.", icon=":material/check_circle:"
    )
    if done.name:
        st.write(f"{done.name}, {done.team}")
    else:
        st.write("Lịch chấm công sẽ hiện ra khi HR tải lên dữ liệu có mã của bạn.")
    if st.button("Xem chấm công của tôi", type="primary", width="stretch"):
        del st.session_state[done_key]
        st.rerun()
