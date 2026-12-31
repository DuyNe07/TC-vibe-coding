"""PersonResult -> everything a screen shows about one employee in one period."""

from datetime import date

from backend.core.base import BaseBuilder
from backend.features.attendance.builders.text_builder import (
    KEPT_NOTE,
    ChangeNoteBuilder,
    clock,
    duration,
    entries_text,
    leave_label,
    number,
)
from backend.features.attendance.constants import NIGHT_CODE, NO_TEAM, STATUS_LABELS, TEAM_SEPARATOR, WEEKDAYS
from backend.features.attendance.dto.common_dto import DayDTO, OptionDTO, PersonViewDTO, TrendDTO
from backend.features.attendance.models.day_result import CodeEntry, DayResult, PersonResult
from backend.features.attendance.models.enums import DayStatus
from backend.features.attendance.models.pay_period import PayPeriod

SATURDAY = 5
ACTION = frozenset({DayStatus.MISSING_PUNCH, DayStatus.ABSENT, DayStatus.SHORT})


def team_label(team: list[str]) -> str:
    """The biggest unit is the same for everybody in a file: left out."""
    return TEAM_SEPARATOR.join(team[1:] or team) or NO_TEAM


def night_days(person: PersonResult) -> float:
    """HR prints normal night hours apart from "công hưởng lương": added up from the days its totals cover."""
    if person.hr_first is None or person.hr_last is None:
        return 0.0
    covered = [d for d in person.days if person.hr_first <= d.day <= person.hr_last]
    return round(sum(e.hours for d in covered for e in d.entries if e.code == NIGHT_CODE) / 8, 2)


class DayBuilder(BaseBuilder[DayDTO]):
    def __init__(self, day: DayResult, change_entries: list[tuple[list[CodeEntry], list[CodeEntry]]]) -> None:
        self.day, self.change_entries = day, change_entries

    def build(self) -> DayDTO:
        day = self.day
        punched = day.seen_in is not None or day.seen_out is not None or self._no_punch()
        return DayDTO(
            day=day.day, weekday=WEEKDAYS[day.day.weekday()], status=day.status,
            label=self._label(),
            times=f"{clock(day.seen_in)} – {clock(day.seen_out)}" if punched else "",
            shift_times=f"{clock(day.plan[0])} – {clock(day.plan[1])}" if day.plan else "",
            hours_text=entries_text(day.entries), note=self._note(),
            time_in=clock(day.seen_in) if punched else "", time_out=clock(day.seen_out) if punched else "", work_hours=round(day.work_hours, 2),
            leave_hours=round(day.leave_hours, 2), other_leave_hours=round(day.insurance_hours + day.unpaid_hours, 2),
            overtime_hours=round(day.overtime_hours, 2), required_hours=day.required_hours,
            arrival=day.arrival, needs_action=day.status in ACTION,
        )  # fmt: skip

    def _note(self) -> str:
        """A few words: what the status alone does not say. The whole story of a change is on the tab "Điều chỉnh"."""
        tags = ["Hụt phép"] if self.day.leave_hours and self.day.shortfall_minutes else []
        tags += [
            ChangeNoteBuilder(change, before, after).build()
            for change, (before, after) in zip(self.day.changes, self.change_entries, strict=True)
        ]
        return ", ".join(dict.fromkeys(t for t in tags if t != KEPT_NOTE))

    def _no_punch(self) -> bool:
        """Nobody punched, and the machine file says so (BR-05: without that file nothing is known)."""
        return self.day.status is DayStatus.ABSENT and self.day.punches_known

    def _label(self) -> str:
        if self.day.status is DayStatus.ABSENT and not self.day.punches_known:
            return "Chưa có công"
        if self.day.status is DayStatus.LEAVE:
            return leave_label(self.day.entries)
        if self.day.status is DayStatus.EXTRA and self.day.day.weekday() >= SATURDAY:
            return f"Làm {WEEKDAYS[self.day.day.weekday()]}"
        return STATUS_LABELS[self.day.status]


class PersonViewBuilder(BaseBuilder[PersonViewDTO]):
    """``history``: the same employee in every period, oldest first (``result`` is one of them)."""

    def __init__(
        self, period: PayPeriod, result: PersonResult, days: list[DayDTO], history: list[tuple[PayPeriod, PersonResult]]
    ) -> None:
        self.period, self.result, self.days, self.history = period, result, days, history

    def build(self) -> PersonViewDTO:
        result = self.result
        return PersonViewDTO(
            employee_code=result.employee_code, name=result.name, team=team_label(result.team),
            period=OptionDTO(key=self.period.key, label=self.period.label),
            periods=[OptionDTO(key=p.key, label=p.label) for p, _ in reversed(self.history)], days=self.days,
            summary=result.summary, headline=self._headline(), insights=self._insights(),
            trend=[
                TrendDTO(
                    period=p.label.split(" (")[0].removeprefix("Tháng "), credit_days=r.summary.credit_days,
                    leave_days=r.summary.leave_days, action_days=r.summary.action_days,
                    shortfall_minutes=r.summary.shortfall_minutes,
                )
                for p, r in self.history
            ],
            hr_text=self._hr_text(),
            no_machine=any(d.record.code_at and not d.record.punch_at and d.work_hours for d in result.days),
            provisional=any(d.provisional and d.status is not DayStatus.INACTIVE for d in result.days),
        )  # fmt: skip

    def _headline(self) -> str:
        summary = self.result.summary
        if not summary.expected_days and summary.inactive_days:
            return "Kỳ này không có dữ liệu chấm vân tay"
        if summary.action_days:
            return f"Còn {summary.action_days} ngày cần xác nhận với HR"
        return "Không có ngày nào cần xác nhận với HR"

    def _hr_text(self) -> str:
        hr, result = self.result.hr, self.result
        if hr is None or result.hr_first is None or result.hr_last is None:
            return ""
        parts = [f"{number(hr.paid_days)} công hưởng lương"]
        parts += [f"{number(v)} {t}" for v, t in (
            (night_days(result), "công ca đêm"),
            (hr.leave_days, "ngày phép"), (hr.holiday_days, "công lễ"), (hr.insurance_days, "công BHXH"),
        ) if v]  # fmt: skip
        return (
            f"HR ghi từ {result.hr_first:%d/%m} đến {result.hr_last:%d/%m}: {', '.join(parts)} "
            f"(quy đổi 8 giờ một công, định mức {number(hr.standard_days)} công)."
        )

    def _insights(self) -> list[str]:
        summary = self.result.summary
        found = []
        if summary.average_in is not None and summary.average_out is not None:
            found.append(f"Thường đến lúc {clock(summary.average_in)} và về lúc {clock(summary.average_out)}.")
        if summary.streak > 1:
            found.append(f"Chuỗi đủ công dài nhất: {summary.streak} ngày làm việc liền.")
        late: dict[int, int] = {}
        for day in self.result.days:
            if day.late_minutes:
                late[day.day.weekday()] = late.get(day.day.weekday(), 0) + 1
        if late:
            worst = max(late, key=lambda weekday: late[weekday])
            where = f", nhiều nhất vào {WEEKDAYS[worst]}" if late[worst] > 1 else ""
            found.append(f"Vào trễ {summary.late_days} ngày{where}.")
        if summary.overtime_hours:
            found.append(f"Tăng ca {duration(round(summary.overtime_hours * 60))}.")
        previous = [r.summary for p, r in self.history if p.key < self.period.key]
        if previous and (summary.leave_days or previous[-1].leave_days):
            found.append(
                f"Dùng {number(summary.leave_days)} ngày phép, kỳ trước {number(previous[-1].leave_days)} ngày."
            )
        blank: list[list[date]] = []  # runs of days: before joining, after leaving
        for day, before in zip(self.result.days, [None, *self.result.days], strict=False):
            if day.status is DayStatus.INACTIVE:
                if before is None or before.status is not DayStatus.INACTIVE:
                    blank.append([])
                blank[-1].append(day.day)
        if blank and summary.expected_days:
            spans = " và ".join(f"từ {run[0]:%d/%m} đến {run[-1]:%d/%m}" for run in blank)
            found.append(f"Không có dữ liệu chấm công {spans}, không tính là thiếu.")
        return found
