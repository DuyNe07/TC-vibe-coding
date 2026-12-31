"""PersonResults of a period -> overview screen and Excel report."""

from collections import Counter
from datetime import date, datetime

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.attendance.builders.person_view_builder import night_days, team_label
from backend.features.attendance.builders.text_builder import clock
from backend.features.attendance.constants import (
    ARRIVAL_BIN_MINUTES,
    ARRIVAL_FROM,
    ARRIVAL_TO,
    NO_TEAM,
    OFFICE_START,
    TEAM_SEPARATOR,
)
from backend.features.attendance.dto.common_dto import ChangeDTO, DayDTO, OptionDTO
from backend.features.attendance.dto.overview_dto import (
    ArrivalDTO,
    DailyIssueDTO,
    OverviewResponse,
    PersonRowDTO,
    TeamIssueDTO,
)
from backend.features.attendance.models.day_result import PersonResult
from backend.features.attendance.models.enums import DayStatus
from backend.features.attendance.models.pay_period import PayPeriod
from backend.shared.file_io import ExcelWriter


def team_options(teams: list[list[str]]) -> list[OptionDTO]:
    """Every unit and team, each unit before the teams in it."""
    paths = {tuple(team[:depth]) for team in teams for depth in range(1, len(team) + 1)}
    roots = {path[0] for path in paths}
    return [
        OptionDTO(key=TEAM_SEPARATOR.join(path), label=team_label(list(path)))
        for path in sorted(paths)
        if len(path) > 1 or len(roots) > 1 or not any(len(p) > 1 for p in paths)
    ]


class PersonRowBuilder(BaseBuilder[PersonRowDTO]):
    def __init__(self, person: PersonResult) -> None:
        self.person = person

    def build(self) -> PersonRowDTO:
        person, summary = self.person, self.person.summary
        return PersonRowDTO(
            employee_code=person.employee_code, name=person.name, team=team_label(person.team),
            credit_days=summary.credit_days, expected_days=summary.expected_days,
            hr_paid_days=self._hr_paid(), leave_days=summary.leave_days,
            missing_punch_days=summary.missing_punch_days + summary.absent_days,
            short_days=summary.short_days, shortfall_minutes=summary.shortfall_minutes, late_days=summary.late_days,
            overtime_hours=summary.overtime_hours, action_days=summary.action_days,
            active=bool(summary.expected_days),
        )  # fmt: skip

    def _hr_paid(self) -> float | None:
        """Nothing when the totals of HR stop before the days the app counts: the two numbers would not compare."""
        person = self.person
        if person.hr is None or person.hr_first is None or person.hr_last is None:
            return None
        if any(d.record.code_at and not person.hr_first <= d.day <= person.hr_last for d in person.days):
            return None
        return round(person.hr.paid_days + night_days(person), 2)


class OverviewBuilder(BaseBuilder[OverviewResponse]):
    def __init__(
        self, period: PayPeriod, periods: list[PayPeriod], teams: list[list[str]], people: list[PersonResult],
        changes: list[ChangeDTO], updated_at: datetime | None,
    ) -> None:  # fmt: skip
        self.period, self.periods, self.teams, self.people, self.changes = period, periods, teams, people, changes
        self.updated_at = updated_at

    def build(self) -> OverviewResponse:
        rows = [PersonRowBuilder(person).build() for person in self.people]
        return OverviewResponse(
            period=OptionDTO(key=self.period.key, label=self.period.label),
            periods=[OptionDTO(key=p.key, label=p.label) for p in self.periods], teams=team_options(self.teams),
            people=sorted(rows, key=lambda r: (-r.action_days, r.team, r.name)), daily=self._daily(),
            team_issues=self._team_issues(), arrivals=self._arrivals(), changes=self.changes,
            updated_at=self.updated_at,
        )  # fmt: skip

    def _daily(self) -> list[DailyIssueDTO]:
        counts: dict[date, Counter[str]] = {}
        for person in self.people:
            for day in person.days:
                if day.expected:
                    found = counts.setdefault(day.day, Counter())
                    found["missing"] += day.status is DayStatus.MISSING_PUNCH or (
                        day.status is DayStatus.ABSENT and day.punches_known
                    )
                    found["short"] += day.status is DayStatus.SHORT
        return [
            DailyIssueDTO(day=day, missing_punch=c["missing"], short=c["short"]) for day, c in sorted(counts.items())
        ]

    def _team_issues(self) -> list[TeamIssueDTO]:
        found: dict[str, list[PersonResult]] = {}
        for person in self.people:
            found.setdefault(person.team[-1] if person.team else NO_TEAM, []).append(person)
        issues = [
            TeamIssueDTO(
                team=team, people=len(people), short=sum(p.summary.short_days for p in people),
                missing_punch=sum(p.summary.missing_punch_days + p.summary.absent_days for p in people),
            )
            for team, people in found.items()
        ]  # fmt: skip
        return sorted(issues, key=lambda t: -(t.missing_punch + t.short))

    def _arrivals(self) -> list[ArrivalDTO]:
        """First punches of the shifts starting at 08:00, in bins of ten minutes."""
        bins: Counter[int] = Counter()
        for person in self.people:
            for day in person.days:
                if day.seen_in is not None and day.seen_out is not None and day.record.start == OFFICE_START:
                    minute = min(max(day.seen_in, ARRIVAL_FROM), ARRIVAL_TO)
                    bins[minute // ARRIVAL_BIN_MINUTES * ARRIVAL_BIN_MINUTES] += 1
        if not bins:
            return []
        return [
            ArrivalDTO(label=self._bin_label(m), count=bins[m])
            for m in range(ARRIVAL_FROM, ARRIVAL_TO + 1, ARRIVAL_BIN_MINUTES)
        ]

    @staticmethod
    def _bin_label(minute: int) -> str:
        if minute == ARRIVAL_FROM:
            return f"trước {clock(minute + ARRIVAL_BIN_MINUTES)}"
        return f"từ {clock(minute)}" if minute == ARRIVAL_TO else clock(minute)


class OverviewFileBuilder(BaseBuilder[FileDownloadDTO]):
    """``days``: (employee, day) for every day of the report."""

    def __init__(self, period: PayPeriod, people: list[PersonResult], days: list[tuple[PersonResult, DayDTO]]) -> None:
        self.period, self.people, self.days = period, people, days

    def build(self) -> FileDownloadDTO:
        totals = [
            {
                "Mã NV": p.employee_code, "Họ tên": p.name, "Nhóm": p.team, "Ngày công": p.credit_days,
                "Ngày phải làm": p.expected_days, "Công HR (8 giờ)": p.hr_paid_days, "Ngày phép": p.leave_days,
                "Thiếu vân tay": p.missing_punch_days, "Thiếu từ 30 phút": p.short_days,
                "Tổng phút thiếu": p.shortfall_minutes, "Ngày vào trễ": p.late_days, "Giờ tăng ca": p.overtime_hours,
            }
            for p in (PersonRowBuilder(person).build() for person in self.people)
        ]  # fmt: skip
        details = [
            {
                "Mã NV": person.employee_code, "Họ tên": person.name, "Nhóm": team_label(person.team),
                "Ngày": f"{day.day:%d/%m/%Y}", "Thứ": day.weekday, "Giờ vào – ra": day.times, "Ca": day.shift_times,
                "Tình trạng": day.label, "Công ghi nhận": day.hours_text, "Ghi chú": day.note,
            }
            for person, day in self.days
            if day.status is not DayStatus.NO_DATA
        ]  # fmt: skip
        return FileDownloadDTO(
            filename=f"cham-cong-{self.period.key}.xlsx",
            content=ExcelWriter().write({"Tổng hợp": totals, "Chi tiết từng ngày": details}),
            mime_type=MimeType.XLSX,
        )
