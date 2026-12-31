"""Everybody's attendance: filter by period, team and person (UC-07, UC-08, UC-09)."""

import streamlit as st

from backend.core.gateway import gateway
from backend.features.attendance import AttendanceController
from backend.features.attendance.dto.export_dto import ExportOverviewRequest
from backend.features.attendance.dto.overview_dto import OverviewRequest, OverviewResponse, PersonRowDTO
from backend.features.attendance.dto.timesheet_dto import PersonTimesheetRequest
from frontend.core.base_page import BasePage
from frontend.core.components import (
    bar_chart,
    data_table,
    download_button,
    empty_state,
    panel,
    section_title,
    stat_row,
)
from frontend.features.attendance.components.day_marks import RED, YELLOW, updated_text
from frontend.features.attendance.components.person_view import days_text, render_person

ALL = ""
TOP_TEAMS = 12
ISSUES = {"missing_punch": "Thiếu vân tay", "short": "Thiếu từ 30 phút"}
ISSUE_COLORS = {"Thiếu vân tay": RED, "Thiếu từ 30 phút": YELLOW}


class AttendanceDataPage(BasePage):
    title = "Dữ liệu chấm công"
    icon = "🗂️"
    slug = "data"
    description = "Chấm công của tất cả mọi người, lọc theo kỳ lương, theo nhóm rồi theo từng người."
    menu_group = "Quản lý"

    def render(self) -> None:
        attendance = gateway.open(AttendanceController)
        period = st.session_state.get(self.key("period")) or ""
        everybody = attendance.get_overview(OverviewRequest(period_key=period))
        if everybody.period is None:
            empty_state("Chưa có dữ liệu chấm công.", "Tải hai file của HR lên ở màn hình Nhập dữ liệu.")
            return
        if everybody.updated_at:
            self.corner.caption(updated_text(everybody.updated_at))
        with panel():
            left, middle, right = st.columns(3)
            periods = {p.key: p.label for p in everybody.periods}
            left.selectbox("Kỳ lương", list(periods), format_func=periods.get, key=self.key("period"))
            teams = {ALL: "Tất cả các nhóm"} | {t.key: t.label for t in everybody.teams}
            # a new period or team starts with everybody again: the key changes, so does the widget
            scope = everybody.period.key
            team = middle.selectbox("Nhóm", list(teams), format_func=teams.get, key=self.key(f"team.{scope}"))
            data = attendance.get_overview(OverviewRequest(period_key=scope, team=team)) if team else everybody
            names = {ALL: "Tất cả mọi người"} | {
                p.employee_code: f"{p.name} ({p.employee_code})" for p in sorted(data.people, key=lambda p: p.name)
            }
            person = right.selectbox("Người", list(names), format_func=names.get, key=self.key(f"who.{scope}.{team}"))
        if person:
            self._person(person, scope)
            return
        self._numbers(data)
        people, charts, changes = st.tabs(
            [
                ":material/groups: Danh sách",
                ":material/insights: Biểu đồ",
                ":material/history: Điều chỉnh",
            ],
            key=self.key("tabs"),
            on_change="rerun",
        )
        if people.open:
            with people:
                self._people(data, team)
        if charts.open:
            with charts:
                self._charts(data)
        if changes.open:
            with changes:
                self._changes(data)

    def _person(self, code: str, period: str) -> None:
        view = (
            gateway.open(AttendanceController)
            .get_person_timesheet(PersonTimesheetRequest(employee_code=code, period_key=period))
            .person
        )
        if view is not None:
            st.markdown(f"**{view.name}**, mã {view.employee_code}  \n{view.team}")
            render_person(self, view, "person")

    def _numbers(self, data: OverviewResponse) -> None:
        active = [p for p in data.people if p.active]
        stat_row([
            ("Nhân viên", len(active), f"{len(data.people) - len(active)} người khác không chấm công trong kỳ."),
            ("Tổng ngày công", days_text(round(sum(p.credit_days for p in active), 1)),
             "Cộng ngày công của mọi người đang chọn."),
            ("Ngày phép đã dùng", days_text(round(sum(p.leave_days for p in active), 1))),
            ("Người cần xác nhận", sum(p.action_days > 0 for p in active),
             "Có ngày thiếu vân tay hoặc thiếu từ 30 phút."),
        ])  # fmt: skip

    def _people(self, data: OverviewResponse, team: str) -> None:
        assert data.period is not None
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            only = st.toggle("Chỉ hiện người còn ngày cần xác nhận", key=self.key("only"))
            request = ExportOverviewRequest(period_key=data.period.key, team=team)
            download_button(
                lambda: gateway.open(AttendanceController).export_overview(request),
                label="Xuất Excel", key=self.key("export"), file_name=f"cham-cong-{data.period.key}.xlsx",
            )  # fmt: skip
        picked = data_table(
            [self._row(p) for p in data.people if p.action_days or not only],
            selection="single",
            key=self.key(f"people.{data.period.key}.{team}.{only}"),
            column_config={
                "Ngày công": st.column_config.NumberColumn(format="localized"),
                "Phải làm": st.column_config.NumberColumn(format="localized", help="Số ngày làm việc đã có dữ liệu"),
                "Công HR": st.column_config.NumberColumn(
                    format="localized",
                    help="Công hưởng lương và công ca đêm trên file HR, quy đổi 8 giờ một công, chưa gồm phép và lễ",
                ),
                "Tăng ca (giờ)": st.column_config.NumberColumn(format="localized"),
            },
            empty_message="Không còn ai phải xác nhận.",
        )
        if picked:
            self._person(picked[0]["Mã NV"], data.period.key)
        else:
            st.caption("Tick một dòng để mở lịch chấm công của người đó.")

    @staticmethod
    def _row(p: PersonRowDTO) -> dict[str, object]:
        return {
            "Mã NV": p.employee_code, "Họ tên": p.name, "Nhóm": p.team.split(" › ")[-1], "Ngày công": p.credit_days,
            "Phải làm": p.expected_days, "Cần xác nhận": p.action_days, "Thiếu vân tay": p.missing_punch_days,
            "Thiếu từ 30 phút": p.short_days, "Phép": p.leave_days, "Vào trễ": p.late_days,
            "Tăng ca (giờ)": p.overtime_hours, "Công HR": p.hr_paid_days,
        }  # fmt: skip

    def _charts(self, data: OverviewResponse) -> None:
        section_title("Ngày nào nhiều người thiếu nhất")
        bar_chart(
            [{"Ngày": f"{d.day:%d/%m}", **{label: getattr(d, f) for f, label in ISSUES.items()}} for d in data.daily
             if d.missing_punch or d.short],
            x="Ngày", y=list(ISSUES.values()), key=self.key("daily"), height=300, max_categories=31,
            colors=ISSUE_COLORS,
            empty_message="Không có ngày nào thiếu.",
        )  # fmt: skip
        teams, arrivals = st.columns(2, gap="large")
        with teams:
            section_title("Nhóm cần nhắc nhiều nhất")
            worst = [t for t in data.team_issues if t.missing_punch or t.short][:TOP_TEAMS]
            bar_chart(
                [{"Nhóm": t.team, **{label: getattr(t, f) for f, label in ISSUES.items()}} for t in reversed(worst)],
                x="Nhóm", y=list(ISSUES.values()), horizontal=True, key=self.key("teams"), height=420,
                colors=ISSUE_COLORS,
                empty_message="Không có nhóm nào thiếu.",
            )  # fmt: skip
        with arrivals:
            section_title("Mọi người đến lúc mấy giờ (ca 08:00)")
            bar_chart(
                [{"Giờ đến": a.label, "Lượt": a.count} for a in data.arrivals],
                x="Giờ đến", y="Lượt", key=self.key("arrivals"), height=420,
            )  # fmt: skip

    def _changes(self, data: OverviewResponse) -> None:
        st.caption(
            f"{len(data.changes)} ngày mà file chốt sau ghi khác file chốt trước, "
            "ví dụ bù phép sau khi nhân viên kiểm tra."
        )
        data_table(
            [
                {"Ngày": f"{c.day:%d/%m/%Y}", "Mã NV": c.employee_code, "Họ tên": c.name, "Nguồn": c.source,
                 "Trước": c.before or "(trống)", "Sau": c.after or "(trống)", "Ngày chốt": c.data_day, "Ghi chú": c.note}
                for c in data.changes
            ],
            empty_message="Chưa có ngày nào được điều chỉnh trong kỳ này.",
        )  # fmt: skip
