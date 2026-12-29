"""The window "Tăng ca" of the calendar: who works extra hours on which day, everybody declares their own (BR-53)."""

import datetime as dt

import streamlit as st

from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, OvertimeDTO
from backend.features.so_tasks.dto.settings_dto import OvertimeInputDTO, SaveHolidaysRequest
from backend.features.so_tasks.dto.week_dto import GetWeekRequest
from frontend.features.so_tasks.components.dialog_state import Window, rerun_window
from frontend.features.so_tasks.components.display import (
    DATE_FORMAT,
    day_month,
    hours_text,
    md_escape,
    member_labels,
    weekday_text,
)
from frontend.features.so_tasks.components.feedback import guarded, plain_lines
from frontend.features.so_tasks.components.task_fields import duration_input, person_input, span_caption, start_input

WIDTHS = [1.5, 1.7, 1.4, 2, 0.8, 0.8]
FIRST_START = dt.time(17)


@st.dialog("Tăng ca", width="large", icon=":material/more_time:", on_dismiss="rerun")
def overtime_window(window: Window, feature: SoTasksController, options: FormOptionsDTO) -> None:
    month = window.note("month") or window.data["month"]
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        for label, icon, day in (
            ("Tháng trước", ":material/chevron_left:", month - dt.timedelta(days=1)),
            ("Tháng sau", ":material/chevron_right:", month + dt.timedelta(days=31)),
        ):
            if st.button(label, icon=icon, key=window.key(label)):
                window.set_note("month", day.replace(day=1))
                window.set_note("edit", None)
                rerun_window()
        st.markdown(f"**Tháng {month:%m/%Y}**")
    data = guarded(lambda: feature.get_week(GetWeekRequest(overtime_month=month)))
    if data is None:
        return
    if message := window.pop_note("done"):
        st.success(plain_lines(message), icon=":material/check:")
    if options.my_member_id:
        mine = sum(o.hours for o in data.overtime if o.member_id == options.my_member_id)
        st.caption(f"Bạn đã khai {hours_text(mine) or '0'} giờ tăng ca trong tháng này.")
    if not data.overtime:
        st.caption("Tháng này chưa ai khai tăng ca.")
    for item in data.overtime:
        _line(window, feature, item)
    if options.my_member_id or options.is_manager:
        edited = next((o for o in data.overtime if o.id == window.note("edit")), None)
        _form(window, feature, options, edited)


def _line(window: Window, feature: SoTasksController, item: OvertimeDTO) -> None:
    day, person, time, note, edit, drop = st.columns(WIDTHS, gap="small", vertical_alignment="center")
    day.markdown(f"**{weekday_text(item.date)}, {day_month(item.date)}**")
    person.markdown(md_escape(item.full_name))
    time.markdown(f"{item.time_text}  \n:small[:gray[{hours_text(item.hours)} giờ]]")
    note.markdown(f":small[{md_escape(item.note)}]" if item.note else "")
    if not item.can_edit:
        return
    if edit.button("Sửa", type="tertiary", key=window.key(f"edit.{item.id}")):
        window.set_note("edit", item.id)
        rerun_window()
    if drop.button("Bỏ", type="tertiary", key=window.key(f"drop.{item.id}")):
        _send(window, feature, SaveHolidaysRequest(removed_overtime=item.id))


def _form(window: Window, feature: SoTasksController, options: FormOptionsDTO, item: OvertimeDTO | None) -> None:
    """One form for a new day and for the one being changed; typed values start afresh after every saved change."""
    number = f"{window.note('count', 0)}.{item.id if item else 'new'}"

    def key(name: str) -> str:
        return window.key(f"ot_{name}.{number}")

    stamp = window.page.state.opened_with(key("save"), item.data_stamp) if item else ""
    with st.container(border=True, gap="small"):
        st.markdown("**Sửa ngày tăng ca**" if item else "**Khai thêm ngày tăng ca**")
        member_id = item.member_id if item else options.my_member_id
        if options.is_manager:
            member_id = person_input(
                member_labels(options.members), member_id, key=key("person"), label="Người tăng ca"
            )
        left, middle, right = st.columns(3)
        day = left.date_input("Ngày", item.date if item else None, format=DATE_FORMAT, key=key("day"))
        with middle:
            start = start_input(item.start_time if item else FIRST_START, key=key("start"))
        with right:
            hours = duration_input(item.hours if item else None, key=key("hours"), placeholder="Chọn thời lượng")
        if hours:
            span_caption(start, hours, declared=True)
        note = st.text_input("Ghi chú", item.note if item else "", max_chars=200, key=key("note"))
        with st.container(horizontal=True, gap="small"):
            save = st.button("Lưu", type="primary", key=key("save"))
            cancel = item is not None and st.button("Thôi sửa", key=key("cancel"))
        if save:
            typed = OvertimeInputDTO(
                id=item.id if item else None,
                member_id=member_id,
                date=day,
                start_time=start,
                hours=hours,
                note=note,
                data_stamp=stamp,
            )
            _send(window, feature, SaveHolidaysRequest(overtime=typed), day)
        if cancel:
            window.set_note("edit", None)
            rerun_window()


def _send(window: Window, feature: SoTasksController, request: SaveHolidaysRequest, day: dt.date | None = None) -> None:
    result = guarded(lambda: feature.save_holidays(request))
    if result is None:
        return
    window.page.state.forms_saved()
    window.set_note("done", result.message)
    window.set_note("edit", None)
    window.set_note("count", window.note("count", 0) + 1)
    if day is not None:
        window.set_note("month", day.replace(day=1))  # the saved day is on screen
    rerun_window()
