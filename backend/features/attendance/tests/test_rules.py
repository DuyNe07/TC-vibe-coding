"""BR-01 .. BR-08 and BR-10 on single days and periods."""

from datetime import date, timedelta

import pytest

from backend.core.exceptions import BusinessRuleViolation
from backend.features.attendance.business.day_business import DayBusiness
from backend.features.attendance.business.pay_period_business import PayPeriodBusiness
from backend.features.attendance.business.period_business import PeriodBusiness
from backend.features.attendance.business.profile_rules import OwnCodeRule
from backend.features.attendance.models.day_result import DayResult
from backend.features.attendance.models.enums import DayStatus
from backend.features.attendance.models.name_match import NameMatch
from backend.features.attendance.models.timesheet import DayRecord, Timesheet, pack

MONDAY = date(2026, 11, 16)
SATURDAY = date(2026, 11, 21)


def day(code: str = "", punches: tuple[str, str] = ("", ""), *, on: date = MONDAY, shift: str = "CaHC", **more) -> DayResult:  # fmt: skip
    record = DayRecord(
        shift=shift, start=more.pop("start", "08:00"), end=more.pop("end", "17:00"), punch_in=punches[0],
        punch_out=punches[1], punch_at="1", code=code, code_at=more.pop("code_at", "1"), punch_hours=more.pop("hours", ""),
    )  # fmt: skip
    return DayBusiness().evaluate(on, record, **more)


@pytest.mark.parametrize(
    ("value", "key", "first", "last"),
    [
        (date(2025, 12, 16), "2026-01", date(2025, 12, 16), date(2026, 1, 15)),
        (date(2026, 2, 28), "2026-03", date(2026, 2, 16), date(2026, 3, 15)),
        (date(2026, 11, 15), "2026-11", date(2026, 10, 16), date(2026, 11, 15)),
        (date(2026, 12, 15), "2026-12", date(2026, 11, 16), date(2026, 12, 15)),
        (date(2026, 12, 16), "2026-12b", date(2026, 12, 16), date(2026, 12, 31)),
        (date(2026, 12, 31), "2026-12b", date(2026, 12, 16), date(2026, 12, 31)),
        (date(2027, 1, 1), "2027-01", date(2027, 1, 1), date(2027, 1, 31)),
        (date(2027, 2, 28), "2027-02", date(2027, 2, 1), date(2027, 2, 28)),
    ],
)
def test_pay_period_of_a_day(value: date, key: str, first: date, last: date) -> None:
    period = PayPeriodBusiness().period_of(value)
    assert (period.key, period.first, period.last) == (key, first, last)
    assert PayPeriodBusiness().period_by_key(key) == period


def test_every_day_belongs_to_exactly_one_period() -> None:
    periods = PayPeriodBusiness()
    for offset in range(800):
        value = date(2025, 12, 1) + timedelta(days=offset)
        assert value in periods.period_of(value).days
    keys = [periods.period_of(date(2025, 12, 1) + timedelta(days=n)).key for n in range(800)]
    assert keys == sorted(keys), "period keys sort by time"


@pytest.mark.parametrize(
    ("code", "punches", "status", "credit", "short"),
    [
        ("9,X_HC", ("07:53:49", "17:08:26"), DayStatus.FULL, 1, 0),
        ("8.9989,X_HC", ("08:00:04", "17:08:26"), DayStatus.FULL, 1, 0),  # four seconds are not a shortage
        ("8.9,X_HC", ("08:06:00", "17:08:26"), DayStatus.SLIGHT, 0.99, 6),
        ("4,X_HC", ("07:45:00", "12:06:00"), DayStatus.SHORT, 0.44, 300),
        ("8,F", ("", ""), DayStatus.LEAVE, 1, 0),  # leave: 8 hours are a full day, not 9
        ("4,F", ("", ""), DayStatus.SHORT, 0.5, 240),
        ("4,X_HC;5,F", ("07:45:00", "12:06:00"), DayStatus.LEAVE, 1, 0),
        ("8,X_HC;1,Cth", ("07:54:00", "16:02:00"), DayStatus.FULL, 1, 0),
        ("9,X_HC", ("", ""), DayStatus.ADDED, 1, 0),
        ("8,Ro", ("", ""), DayStatus.LEAVE, 0, 0),
        ("8,HS", ("", ""), DayStatus.LEAVE, 0, 0),
        ("", ("17:02:43", ""), DayStatus.MISSING_PUNCH, 0, 540),
        ("", ("07:21:07", "07:21:09"), DayStatus.MISSING_PUNCH, 0, 540),  # one punch made twice
        ("", ("", ""), DayStatus.ABSENT, 0, 540),
        ("9,L", ("", ""), DayStatus.HOLIDAY, 1, 0),
        ("8,ZZ", ("", ""), DayStatus.LEAVE, 0, 0),  # a code the app does not know still explains the day
    ],
)
def test_a_working_day(code: str, punches: tuple[str, str], status: DayStatus, credit: float, short: int) -> None:
    result = day(code, punches)
    assert result.status is status
    assert (round(result.credit, 2), result.shortfall_minutes) == (credit, short)


def test_shift_length_decides_a_full_day() -> None:
    assert day("8,X", ("07:20:00", "16:31:00"), shift="SX1TC").status is DayStatus.FULL
    assert day("8.5,X_BX", ("07:45:00", "16:31:00"), shift="BXKHO").status is DayStatus.FULL
    assert day("8,X_BX", ("07:45:00", "16:01:00"), shift="BXKHO").shortfall_minutes == 30


def test_a_lone_punch_goes_to_the_nearer_end_of_the_shift() -> None:
    late = day("", ("17:02:43", ""))
    assert (late.seen_in, late.seen_out) == (None, 17 * 60 + 2)
    early = day("", ("", "07:57:00"))
    assert (early.seen_in, early.seen_out) == (7 * 60 + 57, None)
    night = day("", ("06:02:00", ""), start="18:00", end="06:00")
    assert (night.seen_in, night.seen_out) == (None, 30 * 60 + 2)


def test_night_shift_runs_past_midnight() -> None:
    result = day("4,X;4,XN;4,OT15N", ("17:43:04", "06:02:13"), shift="D_MT", start="18:00", end="06:00", rotating=True)
    assert result.status is DayStatus.FULL
    assert (result.plan, result.seen_out) == ((1080, 1800), 30 * 60 + 2)
    assert (result.credit, result.overtime_hours) == (1, 4)


def test_days_off() -> None:
    assert day(on=SATURDAY).status is DayStatus.OFF
    assert day(rotating=True).status is DayStatus.OFF, "the days off of a 12-hour shift are not missing days"
    worked = day("4,X_BX;2,OT15", ("07:46:00", "14:00:00"), on=SATURDAY, shift="BXKHO")
    assert (worked.status, worked.credit, worked.expected, worked.shortfall_minutes) == (DayStatus.EXTRA, 0.5, 0.5, 0)


def test_a_twelve_hour_worker_is_still_checked_on_working_days() -> None:
    assert day("", ("05:50:00", ""), rotating=True).status is DayStatus.MISSING_PUNCH
    short = day("5.9417,X_HC", ("11:03:00", "17:11:00"), rotating=True)
    assert (short.status, short.shortfall_minutes) == (DayStatus.SHORT, 183)
    assert day("12,OT20", ("05:50:00", "18:05:00"), rotating=True).status is DayStatus.EXTRA


def test_machine_hours_count_until_hr_has_checked_the_day() -> None:
    result = day("", ("07:50:00", "19:00:00"), code_at="", hours="11")
    assert result.provisional
    assert (result.work_hours, result.overtime_hours, result.status) == (9, 2, DayStatus.FULL)


def sheet(cells: dict[int, str], *, length: int = 22, shift: str = "CaHC") -> Timesheet:
    days = {
        (MONDAY + timedelta(days=n)).isoformat(): pack(DayRecord(shift=shift, code=cells.get(n, ""), code_at="1"))
        for n in range(length)
    }
    return Timesheet(employee_code="00001", period_key="2026-12", days=days)


def statuses(item: Timesheet) -> list[DayStatus]:
    period = PayPeriodBusiness().period_by_key(item.period_key)
    return [d.status for d in PeriodBusiness().evaluate(period, item, [item])]


def test_days_before_joining_are_not_missing() -> None:
    found = statuses(sheet({n: "9,X_HC" for n in (10, 11, 14, 15, 16, 17, 18, 21)}))
    assert found[0] is DayStatus.INACTIVE and DayStatus.ABSENT not in found
    assert found[22:] == [DayStatus.NO_DATA] * 8


def test_a_few_blank_days_at_the_start_are_missing() -> None:
    assert statuses(sheet({n: "9,X_HC" for n in range(3, 22)}))[:3] == [DayStatus.ABSENT] * 3


def test_maternity_leave_is_no_streak_of_full_days() -> None:
    period, rules = PayPeriodBusiness().period_by_key("2026-12"), PeriodBusiness()
    away, paid = sheet(dict.fromkeys(range(22), "8,HS")), sheet(dict.fromkeys(range(5), "8,F"))
    assert rules.summarize(rules.evaluate(period, away, [away])).streak == 0
    assert rules.summarize(rules.evaluate(period, paid, [paid])).streak == 5


def test_summary_counts_working_days() -> None:
    period = PayPeriodBusiness().period_by_key("2026-12")
    item = sheet({0: "9,X_HC", 1: "8,F", 2: "", 3: "4,X_HC", 4: "9,L"}, length=7)
    rules = PeriodBusiness()
    summary = rules.summarize(rules.evaluate(period, item, [item]))
    assert (summary.expected_days, summary.credit_days) == (5, 3.44)
    assert (summary.leave_days, summary.blank_days, summary.short_days, summary.action_days) == (1, 1, 1, 2)


def test_own_code_rule_compares_family_and_given_name() -> None:
    rule = OwnCodeRule()
    rule.check(NameMatch(account_name="Le Thi Thu (IT)", employee_name="Lê Thị  Thử"))
    rule.check(NameMatch(account_name="Lê Thử", employee_name="Lê Thị Thử"))
    rule.check(NameMatch(account_name="Lê Thị Thử - Phòng SO", employee_name="Lê Thị Thử"))
    many = "Nguyễn Trần Lê Phạm Văn Thị Thử An Lan Hương"  # typed at sign-up to fit as many people as possible
    for other in ("Trần Văn Khác", "Lê Văn Thử", "Lê Thị", many):
        with pytest.raises(BusinessRuleViolation, match="khác tên"):
            rule.check(NameMatch(account_name=other, employee_name="Lê Thị Thử"))
    with pytest.raises(BusinessRuleViolation, match="chưa có họ tên"):
        rule.check(NameMatch(account_name="", employee_name="Lê Thị Thử"))
