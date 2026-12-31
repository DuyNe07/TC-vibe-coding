"""Tab "Nhân sự" of /admin: who works here (HR files loaded in any app) and which login account is theirs."""

from datetime import timedelta

import streamlit as st

from backend.core.profile import AccountStatus, Person
from frontend.core.base_page import BasePage
from frontend.core.components import data_table, empty_state

ALL = "Tất cả"
LEFT_AFTER = timedelta(days=45)  # not in the files for longer than a pay period: no longer expected to sign up
MARKS = {
    AccountStatus.IDENTIFIED: "🟢", AccountStatus.OTHER_NAME: "🔴", AccountStatus.NOT_LISTED: "🟡",
    AccountStatus.NO_CODE: "🟡", AccountStatus.NO_ACCOUNT: "⚪",
}  # fmt: skip


def working_codes(people: list[Person]) -> set[str]:
    """Employees the newest files still list."""
    seen = {p.employee.employee_code: p.employee.seen_on for p in people if p.employee}
    newest = max(seen.values(), default=None)
    return {code for code, day in seen.items() if newest and newest - day <= LEFT_AFTER}


def render_people_tab(page: BasePage, everybody: list[Person]) -> None:
    working = working_codes(everybody)
    # who left before making an account is no longer expected to make one
    people = [p for p in everybody if p.user or (p.employee and p.employee.employee_code in working)]
    if not people:
        empty_state("Chưa có nhân sự.", "Danh sách lấy từ file nhân sự nạp ở các ứng dụng, ví dụ Chấm công.", icon="🪪")
        return
    units = sorted(
        {" › ".join(p.employee.team[:n]) for p in people if p.employee for n in range(1, len(p.employee.team) + 1)}
    )
    unit = st.selectbox("Phòng ban", [ALL, *units], key=page.key("people.unit")) if units else ALL
    if unit != ALL:
        people = [p for p in people if p.employee and f"{p.employee.unit} › ".startswith(f"{unit} › ")]

    count = {status: sum(p.status == status for p in people) for status in AccountStatus}
    staff = [p for p in people if p.employee and p.employee.employee_code in working]
    signed_up = sum(p.user is not None for p in staff)
    left, middle, right = st.columns(3)
    left.metric("Nhân viên", len(staff))
    middle.metric("Đã có tài khoản", f"{signed_up} ({signed_up / len(staff):.0%})" if staff else signed_up)
    if unit == ALL:  # an account that is not identified belongs to no unit
        unknown = sum(p.user is not None and p.status != AccountStatus.IDENTIFIED for p in people)
        right.metric("Tài khoản chưa xác định", unknown)

    status = st.pills(
        "Trạng thái", [ALL, *(s for s in AccountStatus if count[s])], default=ALL, required=True,
        key=page.key(f"people.status.{unit}"), label_visibility="collapsed",
        format_func=lambda s: s if s == ALL else f"{MARKS[s]} {s} ({count[s]})",
    )  # fmt: skip
    data_table(
        [
            {
                "Mã NV": p.employee.employee_code if p.employee else p.profile.employee_code if p.profile else "",
                "Họ tên": p.employee.name if p.employee else p.user.full_name if p.user else "",
                "Phòng ban": p.employee.unit if p.employee else "",
                "Tài khoản": p.user.username if p.user else "",
                "Email": p.profile.email if p.profile else "",
                "Trạng thái": f"{MARKS[p.status]} {p.status}",
            }
            for p in people
            if status in (ALL, p.status)
        ],
        key=page.key("people.table"),
    )
