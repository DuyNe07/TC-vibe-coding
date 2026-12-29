"""Screen 4: the window "Việc định kỳ"."""

from typing import Any

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, Priority
from backend.features.so_tasks.dto.email_dto import EmailTemplateDTO
from backend.features.so_tasks.dto.recurring_dto import (
    RecurringAccess,
    RecurringRowDTO,
    RecurringStepDTO,
    RepeatKind,
    SaveRecurringRequest,
    Weekday,
)
from frontend.core.components import editable_table
from frontend.features.so_tasks.components.dialog_state import Window
from frontend.features.so_tasks.components.display import (
    EMPTY,
    cell_clock,
    cell_hours,
    clock_cell,
    hours_cell,
    hours_text,
    member_labels,
)
from frontend.features.so_tasks.components.feedback import finish, guarded
from frontend.features.so_tasks.components.step_table import LENGTH, START, TITLE, has_text, time_columns
from frontend.features.so_tasks.components.task_fields import (
    DESCRIPTION_MAX,
    duration_input,
    person_input,
    priority_input,
    span_caption,
    start_input,
)

RECURRING_TITLE_MAX = 180
NTH, WEEKDAY = "Ngày làm việc thứ", "Thứ"
BEFORE, EMAIL = "Ngày tháng trước", "Gửi email"


@st.dialog("Việc định kỳ", width="large", icon=":material/event_repeat:")
def recurring_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    item: RecurringRowDTO | None = window.data["item"]
    limited = item is not None and item.access == RecurringAccess.STEPS  # BR-56 given by a manager
    if limited:
        st.caption("Việc được giao: bạn sửa được các bước, giờ bắt đầu và thời lượng.")
    people = member_labels(options.members)
    if item is not None:
        people.setdefault(item.assignee_id, item.assignee_name)
    title = st.text_input(
        "Tên việc", item.title if item else "", max_chars=RECURRING_TITLE_MAX, disabled=limited, key=window.key("title")
    )
    left, right = st.columns(2)
    with left:
        doer = item.assignee_id if item else None if options.is_manager else options.my_member_id
        assignee_id = person_input(people, doer, disabled=not options.is_manager, key=window.key("assignee"))
        priority = priority_input(
            item.priority if item else Priority.MEDIUM, disabled=limited, key=window.key("priority")
        )
    with right:
        repeat, due = _repeat(window, item, disabled=limited)
    steps = _steps(window, item, repeat)
    step_hours = sum(step.estimated_hours or 0 for step in steps)
    start, hours = item.start_time if item else None, item.estimated_hours if item else None
    if steps:
        total = f"Tổng {hours_text(step_hours)} giờ. " if step_hours else ""
        st.caption(f"{total}Mỗi việc được tạo có sẵn {len(steps)} bước này, mỗi bước nằm ở ngày của nó trên Lịch.")
    if not (steps and step_hours):
        left, right = st.columns(2)
        with left:
            hours = duration_input(hours, key=window.key("hours"))
        if not steps:
            with right:
                start = start_input(start, key=window.key("start"))
            span_caption(start, hours)
    description = st.text_area(
        "Mô tả",
        item.description if item else "",
        max_chars=DESCRIPTION_MAX,
        disabled=limited,
        key=window.key("description"),
    )
    is_active = st.toggle("Còn áp dụng", item.is_active if item else True, disabled=limited, key=window.key("active"))
    st.caption("Thay đổi chỉ áp dụng cho việc sinh ra sau này.")
    if not st.button("Lưu", type="primary", key=window.key("save")):
        return
    if assignee_id is None:
        st.warning("Hãy chọn người làm.")
        return
    request = SaveRecurringRequest(
        recurring_id=item.id if item else None,
        data_stamp=item.data_stamp if item else "",
        title=title,
        description=description,
        assignee_id=assignee_id,
        repeat=repeat,
        **due,
        priority=priority,
        estimated_hours=hours,
        start_time=start,
        steps=steps,
        is_active=is_active,
        own=not options.is_manager,
    )
    result = guarded(lambda: feature.save_recurring(request))
    if result is not None:
        finish(window.page, result.message)


def _steps(window: Window, item: RecurringRowDTO | None, repeat: RepeatKind) -> list[RecurringStepDTO]:
    """BR-49: one row per step; the empty rows of the table are no steps."""
    weekly = repeat == RepeatKind.WEEKLY
    day, field = (WEEKDAY, "weekday") if weekly else (NTH, "working_day")
    st.markdown("**Các bước** :small[:gray[(không bắt buộc)]]")
    stored = item.steps if item else []
    used = {s.template_id for s in stored if s.template_id}
    templates: list[EmailTemplateDTO] = window.data["templates"]
    names = {t.id: t.name for t in templates if t.is_active or t.id in used}  # no two have the same name
    ids = {name: template_id for template_id, name in names.items()}
    shown = [TITLE, *([EMAIL] if names else []), day, *([] if weekly else [BEFORE]), START, LENGTH]
    times = time_columns([s.estimated_hours for s in stored])
    rows = editable_table(
        [
            {
                TITLE: s.title,
                day: str(getattr(s, field) or EMPTY),
                BEFORE: str(s.previous_day or EMPTY),
                EMAIL: names.get(s.template_id or "", EMPTY),
                START: clock_cell(s.start_time, EMPTY),
                LENGTH: hours_cell(s.estimated_hours),
            }
            for s in stored
        ],
        key=window.key(f"steps.{field}"),
        columns=[TITLE, day, BEFORE, START, LENGTH, EMAIL],
        column_order=shown,
        column_config={
            TITLE: st.column_config.TextColumn(width=150, max_chars=200, default=""),
            WEEKDAY: st.column_config.SelectboxColumn(
                options=[EMPTY, *(d.value for d in Weekday)], default=EMPTY, width=110
            ),
            NTH: st.column_config.SelectboxColumn(
                options=[EMPTY, *map(str, range(1, 21))],
                default=EMPTY,
                width=110,
                help="Ngày làm việc thứ mấy của tháng có hạn",
            ),
            BEFORE: st.column_config.SelectboxColumn(
                options=[EMPTY, *map(str, range(1, 32))],
                default=EMPTY,
                width=110,
                help="Ví dụ 26: ngày 26 của tháng trước tháng có hạn; rơi vào ngày nghỉ thì lấy ngày làm việc liền trước",
            ),
            EMAIL: st.column_config.SelectboxColumn(
                options=[EMPTY, *ids],
                default=EMPTY,
                width=130,
                help="Bước này là gửi email theo mẫu; nhiều việc có thể dùng chung",
            ),
            **{name: {**config, "width": 105} for name, config in times.items()},
        },
        allow_add_delete=True,
    )
    exact = {hours_cell(s.estimated_hours): s.estimated_hours for s in stored}
    return [
        RecurringStepDTO(
            title=row[TITLE] or "",
            start_time=cell_clock(row[START]),
            estimated_hours=cell_hours(row[LENGTH], exact.get(row[LENGTH])),
            previous_day=None if weekly or row[BEFORE] in (None, EMPTY) else int(row[BEFORE]),
            template_id=ids.get(row[EMAIL] or ""),
            **{field: None if row[day] in (None, EMPTY) else row[day] if weekly else int(row[day])},
        )
        for row in rows
        if has_text(row)
    ]


def _repeat(window: Window, item: RecurringRowDTO | None, *, disabled: bool) -> tuple[RepeatKind, dict[str, Any]]:
    """Every month on a day or on its N-th working day, or every week on a weekday."""
    kind = st.segmented_control(
        "Lặp lại",
        [k.value for k in RepeatKind],
        default=(item.repeat if item else RepeatKind.MONTHLY).value,
        required=True,
        disabled=disabled,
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
            disabled=disabled,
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
            disabled=disabled,
            key=window.key("due_working_day"),
        )
        return RepeatKind.WORKING_DAY, {"due_working_day": nth}
    due_day = st.number_input(
        "Ngày hạn hằng tháng",
        min_value=1,
        max_value=31,
        value=item.due_day if item else 1,
        step=1,
        disabled=disabled,
        key=window.key("due_day"),
    )
    return RepeatKind.MONTHLY, {"due_day": due_day}
