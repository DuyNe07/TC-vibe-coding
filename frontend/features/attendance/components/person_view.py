"""One employee in one pay period: calendar, report, day by day. Used by "Của tôi" and by "Dữ liệu chấm công"."""

import streamlit as st

from backend.features.attendance.dto.common_dto import DayDTO, DayStatus, PersonViewDTO
from frontend.core.base_page import BasePage
from frontend.core.components import (
    bar_chart,
    data_table,
    empty_state,
    month_days,
    section_title,
    stat_row,
    week_days,
)
from frontend.core.components.charts import OTHER_COLOR
from frontend.core.formatting import format_number
from frontend.features.attendance.components.day_marks import BLUE, GREEN, RED, to_marks, weeks_of

DAYS_IN_PERIOD = 31
DATES_SHOWN = 10
MONTH, WEEK = "Cả kỳ", "Từng tuần"
QUIET = frozenset({DayStatus.NO_DATA, DayStatus.INACTIVE})


def days_text(value: float) -> str:
    """16.0 -> "16", 15.5 -> "15,5"."""
    return format_number(value, 0 if value == int(value) else 1 if round(value, 1) == value else 2)


def hours_text(minutes: int) -> str:
    """Short enough for a KPI tile: 18 -> "18 phút", 1338 -> "22,3 giờ"."""
    return f"{minutes} phút" if 0 < minutes < 60 else f"{days_text(round(minutes / 60, 1))} giờ"


def render_person(page: BasePage, view: PersonViewDTO, prefix: str) -> None:
    _headline(view)
    calendar, report, table = st.tabs(
        [":material/calendar_month: Lịch chấm công", ":material/insights: Báo cáo", ":material/list: Từng ngày"],
        key=page.key(f"{prefix}.tabs"),
        on_change="rerun",
    )
    if calendar.open:
        with calendar:
            _calendar(page, view, prefix)
    if report.open:
        with report:
            _report(page, view, prefix)
    if table.open:
        with table:
            _table(view)


def _headline(view: PersonViewDTO) -> None:
    summary = view.summary
    st.subheader(view.headline, anchor=False)
    todo = [f"{d.day:%d/%m}" for d in view.days if d.needs_action]
    if todo:
        more = f" và {len(todo) - DATES_SHOWN} ngày khác" if len(todo) > DATES_SHOWN else ""
        st.markdown(", ".join(todo[:DATES_SHOWN]) + more)
    if view.provisional:
        st.info(
            "Một số ngày mới có dữ liệu từ máy vân tay, chưa có bảng chấm công của HR nên đang tạm tính.",
            icon=":material/hourglass_top:",
        )
    if view.no_machine:
        st.info(
            "Một số ngày mới có bảng chấm công của HR, chưa có file chi tiết vào ra nên chưa thấy giờ bấm vân tay.",
            icon=":material/fingerprint:",
        )
    stat_row([
        ("Ngày công", f"{days_text(summary.credit_days)} / {days_text(summary.expected_days)}",
         "Nghỉ phép và nghỉ lễ cũng tính là ngày công."),
        ("Ngày phép đã dùng", days_text(summary.leave_days), "Theo bảng chấm công của HR."),
        ("Giờ công còn thiếu", hours_text(summary.shortfall_minutes),
         "Cộng cả ngày thiếu vân tay, ngày chưa có phép và những lần vào trễ, ra sớm."),
        ("Tăng ca", hours_text(round(summary.overtime_hours * 60)), "Tổng giờ tăng ca HR ghi nhận."),
    ])  # fmt: skip


def _calendar(page: BasePage, view: PersonViewDTO, prefix: str) -> None:
    mode = st.segmented_control(
        "Cách xem", [MONTH, WEEK], default=MONTH, required=True, key=page.key(f"{prefix}.mode"),
        label_visibility="collapsed",
    )  # fmt: skip
    if mode == MONTH:
        month_days(to_marks(view.days))
    else:
        weeks = weeks_of(view.days)
        with_data = [label for label, days in weeks.items() if any(d.status not in QUIET for d in days)]
        label = st.pills(
            "Tuần", list(weeks), default=(with_data or list(weeks))[-1], required=True,
            key=page.key(f"{prefix}.week.{view.period.key}"), label_visibility="collapsed",
        )  # fmt: skip
        week_days(to_marks(weeks[label]))


def _report(page: BasePage, view: PersonViewDTO, prefix: str) -> None:
    if all(d.status in QUIET for d in view.days):
        empty_state("Kỳ này chưa có gì để báo cáo.")
        return
    if view.insights:
        st.markdown("\n".join(f"- {text}" for text in view.insights))
    if view.hr_text:
        st.caption(view.hr_text)
    hours, arrival = st.columns(2, gap="large")
    with hours:
        section_title("Giờ công mỗi ngày")
        bar_chart(
            [
                {"Ngày": f"{d.day:%d/%m}", "Đi làm": d.work_hours, "Nghỉ phép": d.leave_hours,
                 "Nghỉ khác": d.other_leave_hours, "Tăng ca": d.overtime_hours}
                for d in view.days
                if d.work_hours or d.leave_hours or d.other_leave_hours or d.overtime_hours or d.needs_action
            ],
            x="Ngày", y=["Đi làm", "Nghỉ phép", "Nghỉ khác", "Tăng ca"], key=page.key(f"{prefix}.hours"), height=300,
            max_categories=DAYS_IN_PERIOD, colors={"Đi làm": GREEN, "Nghỉ phép": BLUE, "Nghỉ khác": OTHER_COLOR},
        )  # fmt: skip
    with arrival:
        section_title("Đến sớm hay trễ (phút)")
        bar_chart(
            _arrivals(view.days), x="Ngày", y=["Sớm", "Trễ"], key=page.key(f"{prefix}.arrival"), height=300,
            max_categories=DAYS_IN_PERIOD,
        )  # fmt: skip
    if len(view.trend) > 1:
        section_title("So với các kỳ trước")
        bar_chart(
            [{"Kỳ": t.period, "Ngày công": t.credit_days, "Ngày phép": t.leave_days, "Ngày cần xác nhận": t.action_days}
             for t in view.trend],
            x="Kỳ", y=["Ngày công", "Ngày phép", "Ngày cần xác nhận"], stacked=False, labels=True,
            colors={"Ngày công": GREEN, "Ngày phép": BLUE, "Ngày cần xác nhận": RED},
            key=page.key(f"{prefix}.trend"), height=280,
        )  # fmt: skip


def _arrivals(days: list[DayDTO]) -> list[dict[str, object]]:
    """Two columns on one row per day: both colours stay in date order."""
    return [
        {"Ngày": f"{d.day:%d/%m}", "Sớm": max(d.arrival, 0), "Trễ": min(d.arrival, 0)}
        for d in days
        if d.arrival is not None
    ]


def _table(view: PersonViewDTO) -> None:
    columns = ["Ngày", "Thứ", "Vào", "Ra", "Giờ công", "Trạng thái"]
    data_table(
        [
            {
                "Ngày": f"{d.day:%d/%m/%Y}", "Thứ": d.weekday, "Vào": d.time_in, "Ra": d.time_out,
                "Giờ công": round(d.work_hours + d.leave_hours, 2) or None, "Trạng thái": d.label, "Ghi chú": d.note,
            }
            for d in view.days
            if d.status not in QUIET
        ],
        column_config={"Giờ công": st.column_config.NumberColumn(format="localized")},
        column_order=[*columns, "Ghi chú"] if any(d.note for d in view.days) else columns,
        height="content",
        empty_message="Kỳ này chưa có dữ liệu.",
    )  # fmt: skip
