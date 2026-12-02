"""Unit tests of the rules BR-01..BR-28 (passing + failing case each)."""

from datetime import date, datetime
from decimal import Decimal

import pytest

from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.calendar_business import CalendarBusiness
from backend.features.daily_production_report.business.entry_business import EntryBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.business.text_rules import EnglishTextRule, ReasonRule
from backend.features.daily_production_report.constants import VN_TZ
from backend.features.daily_production_report.exceptions import ApproverRequiredError
from backend.features.daily_production_report.models.daily_report import DailyReport
from backend.features.daily_production_report.models.dyeing_monthly_plan import DyeingMonthlyPlan
from backend.features.daily_production_report.models.enums import (
    DisplayStatus,
    EntryStatus,
    ReportStatus,
    UnitCode,
)
from backend.features.daily_production_report.models.fixed_target import FixedTarget
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry
from backend.features.daily_production_report.tests.conftest import valid_values, vn

D = Decimal
calc = CalculationBusiness()
entry_business = EntryBusiness()


def metrics(
    unit: UnitCode, values: dict, day: date = date(2026, 11, 28), plan: DyeingMonthlyPlan | None = None
) -> dict:
    return calc.calculate(unit, values, calc.targets(unit, day, [], plan))


def r1(value: Decimal | None, decimals: int = 1) -> Decimal | None:
    return None if value is None else round(value, decimals)


# ---- BR-01, BR-02, BR-03, BR-05 ----
def test_br01_br02_working_and_rest_days() -> None:
    calendar = CalendarBusiness([date(2026, 11, 24)])
    assert calendar.is_working_day(date(2026, 11, 28))  # Saturday works
    assert calendar.is_rest_day(date(2026, 11, 29))  # Sunday
    assert calendar.is_rest_day(date(2026, 11, 24))  # holiday


def test_br03_deadline_and_lateness_ac06_ac31() -> None:
    calendar = CalendarBusiness()
    assert calendar.deadline(date(2026, 11, 28)) == datetime(2026, 11, 30, 10, tzinfo=VN_TZ)
    assert not calendar.is_late(date(2026, 11, 28), vn(2026, 11, 30, 9, 12))
    assert calendar.is_late(date(2026, 11, 28), vn(2026, 11, 30, 10, 5))
    assert calendar.deadline(date(2026, 11, 29)) is None  # rest day: never late
    assert not calendar.is_late(date(2026, 11, 29), vn(2026, 12, 5))
    with_holiday = CalendarBusiness([date(2026, 11, 24)])
    assert with_holiday.deadline(date(2026, 11, 23)) == datetime(2026, 11, 25, 10, tzinfo=VN_TZ)


def test_br05_default_date_ac01() -> None:
    assert CalendarBusiness().default_date(date(2026, 11, 30)) == date(2026, 11, 28)
    assert CalendarBusiness().default_date(date(2026, 12, 1)) == date(2026, 11, 30)


# ---- BR-04, BR-12, BR-18 ----
def test_br04_future_date() -> None:
    entry_business.ensure_not_future(date(2026, 11, 30), date(2026, 11, 30))
    with pytest.raises(BusinessRuleViolation, match="tương lai"):
        entry_business.ensure_not_future(date(2026, 12, 1), date(2026, 11, 30))


def test_br12_english_only_ac05() -> None:
    assert EnglishTextRule().is_satisfied_by("Loom 12 stopped due to power failure at 14:00.")
    assert EnglishTextRule().is_satisfied_by("Output 5% lower – see note.")
    assert not EnglishTextRule().is_satisfied_by("Sản lượng thấp do thiếu sợi")
    assert not EnglishTextRule().is_satisfied_by("Da Nang ĐN")
    with pytest.raises(BusinessRuleViolation, match="tiếng Anh"):
        entry_business.compose_note([], "Sản lượng thấp do thiếu sợi")


def test_br18_reason_required() -> None:
    assert ReasonRule().is_satisfied_by("Machines stopped for maintenance.")
    assert not ReasonRule().is_satisfied_by("   ")
    assert not ReasonRule().is_satisfied_by("x" * 501)
    with pytest.raises(BusinessRuleViolation, match="Vui lòng nhập lý do"):
        entry_business.ensure_reason("", english=True)


# ---- BR-10, BR-11, BR-19 ----
def test_br10_br11_submit_then_return_keeps_numbers() -> None:
    calendar = CalendarBusiness()
    draft = UnitDailyEntry(
        report_date=date(2026, 11, 28), unit_code=UnitCode.SPIN_4, status=EntryStatus.SUBMITTED, values={"x": D(1)}
    )
    first = entry_business.submitted(None, draft, vn(2026, 11, 30, 10, 5), calendar)
    assert first.is_late and first.first_submitted_at == vn(2026, 11, 30, 10, 5)
    again = entry_business.submitted(first, draft, vn(2026, 11, 30, 11), calendar)
    assert again.id == first.id and again.is_late and again.first_submitted_at == first.first_submitted_at
    returned = entry_business.returned(again, "Please check.")
    assert returned.status == EntryStatus.RETURNED and returned.values == {"x": D(1)}
    with pytest.raises(BusinessRuleViolation):
        entry_business.returned(returned, "again")


def test_br19_display_status() -> None:
    deadline = vn(2026, 11, 30, 10)
    assert entry_business.display_status(None, deadline, vn(2026, 11, 30, 9)) == DisplayStatus.NOT_SUBMITTED
    assert entry_business.display_status(None, deadline, vn(2026, 11, 30, 10, 30)) == DisplayStatus.OVERDUE
    late = UnitDailyEntry(report_date=date(2026, 11, 28), unit_code=UnitCode.WEAVING, status=EntryStatus.SUBMITTED)
    assert entry_business.display_status(late, deadline, deadline) == DisplayStatus.SUBMITTED
    late = late.model_copy(update={"is_late": True})
    assert entry_business.display_status(late, deadline, deadline) == DisplayStatus.LATE


# ---- BR-13..BR-17 ----
def cell_errors(unit: UnitCode, **changes: Decimal | None) -> list[str]:
    values = valid_values(unit.value) | changes
    targets = calc.targets(unit, date(2026, 11, 28), [], None)
    return [v.rule_code for v in entry_business.cell_violations(unit, values, targets)]


def test_br13_non_negative_and_integer() -> None:
    assert cell_errors(UnitCode.KNIT_HCM) == []
    assert cell_errors(UnitCode.KNIT_HCM, inside_sale_kg=D(-1)) == ["BR-13"]
    assert cell_errors(UnitCode.KNIT_HCM, inside_sale_kg=D("10.5")) == ["BR-13"]
    assert cell_errors(UnitCode.KNIT_HCM, inside_sale_kg=None) == ["BR-13"]


def test_br14_percent_range() -> None:
    assert cell_errors(UnitCode.DYE_DN, redye_pct=D(100)) == []
    assert cell_errors(UnitCode.DYE_DN, redye_pct=D(101)) == ["BR-14"]


def test_br15_machines_ac07() -> None:
    assert cell_errors(UnitCode.KNIT_HCM, single_running=D(103)) == []
    values = valid_values("KNIT_HCM") | {"single_running": D(110)}
    violations = entry_business.cell_violations(
        UnitCode.KNIT_HCM, values, calc.targets(UnitCode.KNIT_HCM, date(2026, 11, 28), [], None)
    )
    assert violations[0].message == 'Ô "Máy Single chạy" (110) lớn hơn tổng máy (103).'
    assert violations[0].field == "single_running"
    assert cell_errors(UnitCode.SPIN_1, spinning_closed=D(5)) == ["BR-15"]


def test_br16_a_grade_ac08() -> None:
    assert cell_errors(UnitCode.WEAVING, output_m=D(35185), a_grade_m=D(35185)) == []
    assert cell_errors(UnitCode.WEAVING, output_m=D(35185), a_grade_m=D(36000)) == ["BR-16"]


def test_br17_sewing_positive() -> None:
    assert cell_errors(UnitCode.SEW_XM2, working_hours=D(24)) == []
    assert cell_errors(UnitCode.SEW_XM2, working_hours=D(25)) == ["BR-17"]
    assert cell_errors(UnitCode.SEW_XM2, output_target_pcs=D(0)) == ["BR-17"]


# ---- BR-20..BR-28 ----
def test_br20_knitting_ac03() -> None:
    m = metrics(UnitCode.KNIT_HCM, valid_values("KNIT_HCM"))
    assert m["actual_total"] == 25075 and m["target_total"] == 32500
    assert r1(m["pct_total"]) == D("77.2")
    assert r1(m["pct__single_running"]) == D("81.6")
    assert (m["run_knitting"], m["mc_knitting"], r1(m["pct_knitting"])) == (150, 189, D("79.4"))
    assert metrics(UnitCode.KNIT_HCM, {})["pct_total"] is None  # no numbers -> "-"


def test_br21_br22_dyeing_monthly_plan_ac10() -> None:
    plan = DyeingMonthlyPlan(
        month="2026-11",
        dyeing_total_kg=D(825000),
        presetting_total_kg=D(293575),
        finishing_total_kg=D(1315326),
        inbound_total_kg=D(742500),
        working_days=D(22),
    )
    assert calc.dyeing_daily_targets(plan)["daily_dyeing_kg"] == 37500
    assert calc.dyeing_daily_targets(None) == {}
    SettingsBusiness().ensure_plan(plan.model_copy(update={"working_days": D("21.5")}))
    with pytest.raises(BusinessRuleViolation, match="Số ngày làm việc"):
        SettingsBusiness().ensure_plan(plan.model_copy(update={"working_days": D(0)}))
    with pytest.raises(BusinessRuleViolation, match="Chưa có mục tiêu tháng 12/2026"):
        SettingsBusiness().ensure_plan_exists(None, UnitCode.DYE_HCM, date(2026, 12, 3))
    SettingsBusiness().ensure_plan_exists(None, UnitCode.SPIN_1, date(2026, 12, 3))


def test_br23_br24_dyeing_ac11() -> None:
    assert r1(calc.inbound_percent(D(21535 + 6750), D(34863)), 0) == 81
    assert r1(calc.tenter_ratio(D(7318), D(49087), D(27759)), 0) == 203
    assert calc.tenter_ratio(D(1), D(1), D(0)) is None


def test_br25_br26_sewing_ac12() -> None:
    values = valid_values("SEW_XM2") | {"output_target_pcs": D(11231)}
    m = metrics(UnitCode.SEW_XM2, values)
    assert m["mo_8h"] == D("42.13")
    assert r1(m["pct_mo"], 0) == 91
    assert r1(m["pct__output_pcs"], 0) == 95
    assert calc.mo_8h(D(10), None) is None


def test_br27_cutting_ac13() -> None:
    m = metrics(UnitCode.SEW_XM1VL, valid_values("SEW_XM1VL"))
    assert m["pct__cutting_actual_pcs"] is None  # empty cutting target -> "-"
    m = metrics(UnitCode.SEW_XM2, valid_values("SEW_XM2"))
    assert r1(m["pct__cutting_actual_pcs"], 0) == 66


def test_br28_spinning() -> None:
    m1 = metrics(UnitCode.SPIN_1, {"spinning_closed": D(1), "mvs_closed": D(0), "inbound_kg": D(302)})
    assert (m1["run_spinning"], r1(m1["pct__inbound_kg"])) == (3, D("60.4"))
    m4 = metrics(UnitCode.SPIN_4, {"inbound_kg": D(36753)})
    assert r1(m4["pct__inbound_kg"]) == D("169.4")


def test_br61_fixed_targets_by_date_ac28() -> None:
    new = FixedTarget(
        unit_code=UnitCode.KNIT_HCM, item_code="target_inside_sale_kg", value=D(27000), effective_from=date(2026, 12, 1)
    )
    assert calc.fixed_targets(UnitCode.KNIT_HCM, date(2026, 11, 28), [new])["target_inside_sale_kg"] == 26500
    assert calc.fixed_targets(UnitCode.KNIT_HCM, date(2026, 12, 1), [new])["target_inside_sale_kg"] == 27000
    with pytest.raises(BusinessRuleViolation, match="01/01/2026"):
        SettingsBusiness().ensure_target(D(1), date(2025, 12, 31), "x")
    SettingsBusiness().ensure_target(D(1), date(2026, 1, 1), "x")


# ---- BR-62 / roles ----
def test_br62_unit_access_ac33() -> None:
    access_business = AccessBusiness()
    reporter = access_business.access_of("thu.le", {"SPIN_4"}, False)
    assert reporter.units == (UnitCode.SPIN_4,) and not reporter.is_approver
    access_business.ensure_unit(reporter, UnitCode.SPIN_4)
    with pytest.raises(BusinessRuleViolation, match="không được nhập số"):
        access_business.ensure_unit(reporter, UnitCode.SPIN_1)
    with pytest.raises(ApproverRequiredError):
        access_business.ensure_approver(reporter)
    approver = access_business.access_of("thy", {"APPROVER"}, False)
    assert len(approver.units) == 11 and approver.is_approver
    assert access_business.access_of(None, (), False).is_approver  # system / tests


def test_br52_lock() -> None:
    approved = DailyReport(report_date=date(2026, 11, 28), status=ReportStatus.APPROVED)
    entry_business.ensure_not_locked(None, True, date(2026, 11, 28))
    entry_business.ensure_not_locked(approved, False, date(2026, 11, 28))  # rest day: never locked
    with pytest.raises(BusinessRuleViolation, match="đã duyệt, không sửa được"):
        entry_business.ensure_not_locked(approved, True, date(2026, 11, 28))
