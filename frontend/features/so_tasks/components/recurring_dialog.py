"""Screen 4: the window "Việc định kỳ"."""

from typing import Any

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, Priority
from backend.features.so_tasks.dto.recurring_dto import RecurringRowDTO, RepeatKind, SaveRecurringRequest, Weekday
from frontend.features.so_tasks.components.dialog_state import Window
from frontend.features.so_tasks.components.display import member_labels
from frontend.features.so_tasks.components.feedback import finish, guarded
from frontend.features.so_tasks.components.task_fields import (
    DESCRIPTION_MAX,
    hours_input,
    person_input,
    priority_input,
)

RECURRING_TITLE_MAX = 180


@st.dialog("Việc định kỳ", width="large", icon=":material/event_repeat:")
def recurring_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    item: RecurringRowDTO | None = window.data["item"]
    people = member_labels(options.members)
    if item is not None:
        people.setdefault(item.assignee_id, item.assignee_name)
    title = st.text_input(
        "Tên việc", item.title if item else "", max_chars=RECURRING_TITLE_MAX, key=window.key("title")
    )
    left, right = st.columns(2)
    with left:
        assignee_id = person_input(people, item.assignee_id if item else None, key=window.key("assignee"))
        priority = priority_input(item.priority if item else Priority.MEDIUM, key=window.key("priority"))
    with right:
        repeat, due = _repeat(window, item)
        hours = hours_input(item.estimated_hours if item else None, key=window.key("hours"))
    description = st.text_area(
        "Mô tả", item.description if item else "", max_chars=DESCRIPTION_MAX, key=window.key("description")
    )
    is_active = st.toggle("Còn áp dụng", item.is_active if item else True, key=window.key("active"))
    st.caption("Thay đổi chỉ áp dụng cho việc sinh ra sau này.")
    if not st.button("Lưu", type="primary", key=window.key("save")):
        return
    if assignee_id is None:
        st.warning("Hãy chọn người làm.")
        return
    request = SaveRecurringRequest(
        recurring_id=item.id if item else None,
        title=title,
        description=description,
        assignee_id=assignee_id,
        repeat=repeat,
        **due,
        priority=priority,
        estimated_hours=hours,
        is_active=is_active,
    )
    result = guarded(lambda: feature.save_recurring(request))
    if result is not None:
        finish(window.page, result.message)


def _repeat(window: Window, item: RecurringRowDTO | None) -> tuple[RepeatKind, dict[str, Any]]:
    """Every month on a day or on its N-th working day, or every week on a weekday."""
    kind = st.segmented_control(
        "Lặp lại",
        [k.value for k in RepeatKind],
        default=(item.repeat if item else RepeatKind.MONTHLY).value,
        required=True,
        key=window.key("repeat"),
    )
    if kind == RepeatKind.WEEKLY.value:
        days = list(Weekday)
        stored = item.due_weekday if item else None
        weekday = st.selectbox(
            "Hạn mỗi tuần",
            days,
            index=days.index(stored) if stored else None,
            format_func=lambda day: day.value,
            placeholder="Chọn thứ",
            key=window.key("due_weekday"),
        )
        return RepeatKind.WEEKLY, {"due_weekday": weekday}
    if kind == RepeatKind.WORKING_DAY.value:
        nth = st.number_input(
            "Hạn là ngày làm việc thứ mấy của tháng",
            min_value=1,
            max_value=20,
            value=(item.due_working_day if item else None) or 1,
            step=1,
            help="Bỏ qua thứ 7, Chủ nhật và ngày nghỉ khai trong Cài đặt.",
            key=window.key("due_working_day"),
        )
        return RepeatKind.WORKING_DAY, {"due_working_day": nth}
    due_day = st.number_input(
        "Ngày hạn hằng tháng",
        min_value=1,
        max_value=31,
        value=item.due_day if item else 1,
        step=1,
        key=window.key("due_day"),
    )
    return RepeatKind.MONTHLY, {"due_day": due_day}
