"""Unit tests of thresholds BR-30..BR-46, report rules BR-50..BR-58 and settings / file rules BR-63..BR-75."""

from datetime import date
from decimal import Decimal

import pytest

from backend.core.base import UploadedFileDTO
from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.builders import number_format as fmt
from backend.features.daily_production_report.business.calculation_business import CalculationBusiness
from backend.features.daily_production_report.business.file_rules import ExcelFileRule
from backend.features.daily_production_report.business.history_business import HistoryBusiness
from backend.features.daily_production_report.business.report_business import ReportBusiness, ordinal_suffix
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.business.threshold_business import ThresholdBusiness
from backend.features.daily_production_report.models.daily_report import DailyReport
from backend.features.daily_production_report.models.enums import (
    EntrySource,
    EntryStatus,
    HistoryResult,
    ReportStatus,
    UnitCode,
)
from backend.features.daily_production_report.models.history_record import HistoryRecord
from backend.features.daily_production_report.models.mail_settings import MailSettings
from backend.features.daily_production_report.models.note_template import NoteTemplate
from backend.features.daily_production_report.models.note_threshold import NoteThreshold
from backend.features.daily_production_report.models.unit_daily_entry import UnitDailyEntry
from backend.features.daily_production_report.tests.conftest import valid_values, vn

D = Decimal
DAY = date(2026, 11, 28)
calc = CalculationBusiness()
threshold = ThresholdBusiness()
report_business = ReportBusiness()


def breaches(unit: UnitCode, stored: list[NoteThreshold] | None = None, **changes: Decimal | None) -> list[str]:
    values = valid_values(unit.value) | changes
    metrics = calc.calculate(unit, values, calc.targets(unit, DAY, [], None))
    return [b.rule_code for b in threshold.breaches(unit, metrics, threshold.settings(stored or []))]


# ---- BR-30..BR-46 ----
def test_br30_note_required_when_breached_ac04() -> None:
    metrics = calc.calculate(
        UnitCode.KNIT_HCM,
        valid_values("KNIT_HCM") | {"inside_sale_kg": D(20647)},
        calc.targets(UnitCode.KNIT_HCM, DAY, [], None),
    )
    found = threshold.breaches(UnitCode.KNIT_HCM, metrics, threshold.settings([]))
    assert found[0].message == "% sản lượng tổng là 67,7%, vượt ngưỡng (dưới 70%)."
    with pytest.raises(BusinessRuleViolation, match="Vui lòng ghi chú lý do bằng tiếng Anh"):
        threshold.ensure_note_when_breached(found, "  ")
    threshold.ensure_note_when_breached(found, "Low orders this week.")


def test_br31_br29_threshold_setting_ac29() -> None:
    assert breaches(UnitCode.KNIT_HCM) == []  # 77.2 %
    raised = [NoteThreshold(key="BR-31", value=D(80))]
    assert breaches(UnitCode.KNIT_HCM, raised) == ["BR-31"]
    off = [NoteThreshold(key="BR-31", value=D(80), active=False)]
    assert breaches(UnitCode.KNIT_HCM, off) == []


def test_br32_br33_knitting_dn() -> None:
    assert breaches(UnitCode.KNIT_DN) == []
    assert breaches(UnitCode.KNIT_DN, output_m=D(4000)) == ["BR-32"]
    assert breaches(UnitCode.KNIT_DN, machines_running=D(4)) == ["BR-33"]
    assert breaches(UnitCode.KNIT_DN, machines_running=D(5)) == []  # equal is not below


def test_br34_weaving() -> None:
    assert breaches(UnitCode.WEAVING) == []
    assert breaches(UnitCode.WEAVING, output_m=D(30000), a_grade_m=D(30000)) == ["BR-34"]


def test_br35_br36_br37_br38_dyeing_ac11() -> None:
    plan_targets = {"daily_dyeing_kg": D(37500), "daily_inbound_kg": D(34863)}
    values = valid_values("DYE_HCM") | {"inbound_sales_kg": D(21535), "inbound_processing_kg": D(6750)}
    values |= {"presetting_kg": D(7318), "finishing_kg": D(49087), "dyeing_kg": D(27759), "redye_pct": D("9.3")}
    metrics = calc.calculate(UnitCode.DYE_HCM, values, plan_targets)
    codes = [b.rule_code for b in threshold.breaches(UnitCode.DYE_HCM, metrics, threshold.settings([]))]
    assert codes == ["BR-35", "BR-36", "BR-37"]  # tenter 203 % >= 200 %: no BR-38
    values |= {"presetting_kg": D(1000), "finishing_kg": D(1000), "dyeing_kg": D(37500), "redye_pct": D(5)}
    values |= {"inbound_sales_kg": D(30000), "inbound_processing_kg": D(5000)}
    metrics = calc.calculate(UnitCode.DYE_HCM, values, plan_targets)
    assert [b.rule_code for b in threshold.breaches(UnitCode.DYE_HCM, metrics, threshold.settings([]))] == ["BR-38"]


def test_br39_br40_br43_sewing_ac12() -> None:
    assert breaches(UnitCode.SEW_XM2) == []
    assert breaches(UnitCode.SEW_XM2, output_target_pcs=D(11231)) == ["BR-39"]  # 95 %, hours 8.79 ok
    assert breaches(UnitCode.SEW_XM2, mo_full_day_usd=D(40)) == ["BR-40"]
    assert breaches(UnitCode.SEW_XM2, working_hours=D(8), mo_full_day_usd=D(45)) == ["BR-43"]


def test_br41_br42_xm1vl_ac13() -> None:
    assert breaches(UnitCode.SEW_XM1VL) == []
    # new lines MO 8h 19.50 -> BR-42; old lines 34.46 not below 32
    changed = {"new_mo_full_day_usd": D("21.94"), "old_mo_full_day_usd": D("38.77")}
    assert breaches(UnitCode.SEW_XM1VL, **changed) == ["BR-42"]
    assert breaches(UnitCode.SEW_XM1VL, old_mo_full_day_usd=D(30)) == ["BR-41"]


def test_br44_br45_spinning_ac15() -> None:
    assert breaches(UnitCode.SPIN_1, spinning_closed=D(3)) == ["BR-44"]
    assert breaches(UnitCode.SPIN_1, spinning_closed=D(2)) == []
    assert breaches(UnitCode.SPIN_4, spinning_closed=D(0), mvs_closed=D(1)) == []
    assert breaches(UnitCode.SPIN_4, inbound_kg=D(36753)) == []
    assert breaches(UnitCode.SPIN_4, inbound_kg=D(19000)) == ["BR-45"]


def test_br46_dyeing_dn_ac16() -> None:
    assert breaches(UnitCode.DYE_DN, dyeing_yds=D(20000)) == ["BR-46"]
    assert breaches(UnitCode.DYE_DN, redye_pct=D("8.52")) == []
    assert breaches(UnitCode.DYE_DN, redye_pct=D("10.5")) == ["BR-46"]


# ---- BR-50..BR-57 ----
def entries_all(status: EntryStatus = EntryStatus.SUBMITTED) -> dict[UnitCode, UnitDailyEntry]:
    return {
        unit: UnitDailyEntry(report_date=DAY, unit_code=unit, status=status, values={"x": D(1)}) for unit in UnitCode
    }


def test_br50_br51_approve_ac20() -> None:
    entries = entries_all()
    del entries[UnitCode.DYE_DN]
    with pytest.raises(BusinessRuleViolation, match="Chưa thể duyệt: .*Nhuộm ĐN"):
        report_business.approved(None, DAY, True, entries, "thy", vn(2026, 11, 30, 10, 25))
    approved = report_business.approved(None, DAY, True, entries_all(), "thy", vn(2026, 11, 30, 10, 25))
    assert approved.status == ReportStatus.APPROVED and approved.approved_by == "thy"
    with pytest.raises(BusinessRuleViolation, match="Đã duyệt, không thể duyệt"):
        report_business.approved(approved, DAY, True, entries_all(), "thy", vn(2026, 11, 30, 11))
    with pytest.raises(BusinessRuleViolation, match="ngày nghỉ"):
        report_business.approved(None, date(2026, 11, 29), False, entries_all(), "thy", vn(2026, 11, 30, 11))
    reopened = report_business.reopened(approved, "Spinning 4 inbound corrected.", "thy", vn(2026, 11, 30, 12))
    assert reopened.status == ReportStatus.RECEIVING and reopened.approved_by == "thy"
    with pytest.raises(BusinessRuleViolation, match="không thể mở lại"):
        report_business.reopened(reopened, "again", "thy", vn(2026, 11, 30, 12))


def test_br53_br54_viewer_and_mail() -> None:
    approved = DailyReport(report_date=DAY, status=ReportStatus.APPROVED)
    assert report_business.is_viewable(None, is_approver=True)
    assert not report_business.is_viewable(None, is_approver=False)
    assert report_business.is_viewable(approved, is_approver=False)
    assert report_business.can_copy_mail(approved)
    assert not report_business.can_copy_mail(DailyReport(report_date=DAY))


def test_br55_section_notes_ac18_ac23() -> None:
    entries = entries_all()
    entries[UnitCode.KNIT_HCM] = entries[UnitCode.KNIT_HCM].model_copy(update={"note": "Low orders.\nPower cut."})
    entries[UnitCode.SPIN_1] = entries[UnitCode.SPIN_1].model_copy(
        update={"status": EntryStatus.NO_PRODUCTION, "values": {}, "no_production_reason": "Maintenance."}
    )
    notes = report_business.section_notes(None, entries)
    assert notes[1] == ("- Low orders.\n- Power cut.", False)
    assert notes[2] == ("- The control number of Weaving is normal.", False)
    assert notes[5][0] == "- Spinning Mill 1: No production - Maintenance."
    edited = DailyReport(report_date=DAY, section_notes={"2": "- Weaving edited."})
    assert report_business.section_notes(edited, entries)[2] == ("- Weaving edited.", True)
    with pytest.raises(BusinessRuleViolation, match="tiếng Anh"):
        report_business.edited_note("Ghi chú có dấu")


def test_br56_br57_texts_ac24_ac25() -> None:
    assert report_business.subject(DAY) == "[28th NOV] DAILY PRODUCTION REPORT"
    assert report_business.long_date(DAY) == "28th November 2026"
    assert report_business.heading(1, DAY) == "1/ Knitting (Saturday – 28th November)"
    suffixes = [ordinal_suffix(day) for day in (1, 2, 3, 11, 21, 22, 23)]
    assert suffixes == ["st", "nd", "rd", "th", "st", "nd", "rd"]


def test_br58_number_format() -> None:
    assert fmt.number(D("25075")) == "25,075"
    assert fmt.number(D("40128.7")) == "40,129"
    assert fmt.pct(D("77.15")) == "77.2%"
    assert fmt.pct0(D("90.5")) == "91%"
    assert fmt.money(D("42.125")) == "$42.13"
    assert fmt.pct2(D("8.525")) == "8.53%"
    assert fmt.number(None) == "-"


# ---- BR-63..BR-66, BR-70 ----
def test_br63_threshold_values() -> None:
    SettingsBusiness().ensure_threshold("BR-31", D(1000))
    SettingsBusiness().ensure_threshold("BR-33", D(5000))  # not a % threshold
    with pytest.raises(BusinessRuleViolation, match="0 đến 1000"):
        SettingsBusiness().ensure_threshold("BR-31", D(1001))
    with pytest.raises(BusinessRuleViolation, match="0 đến 1000"):
        SettingsBusiness().ensure_threshold("BR-31", D(-1))


def test_br64_templates_ac30() -> None:
    SettingsBusiness().ensure_templates([NoteTemplate(text="Low output."), NoteTemplate(text="Power cut.")])
    with pytest.raises(BusinessRuleViolation, match="Câu mẫu này đã có"):
        SettingsBusiness().ensure_templates(
            [NoteTemplate(text="Low output."), NoteTemplate(text="low output.", unit_code=UnitCode.SPIN_1)]
        )
    SettingsBusiness().ensure_templates(
        [NoteTemplate(text="Low output."), NoteTemplate(text="Low output.", active=False)]
    )
    with pytest.raises(BusinessRuleViolation, match="tiếng Anh"):
        SettingsBusiness().ensure_templates([NoteTemplate(text="Thiếu sợi")])


def test_br65_holidays_ac31() -> None:
    settings = SettingsBusiness()
    settings.ensure_holidays([date(2026, 11, 24)], [date(2026, 11, 24)], set())
    with pytest.raises(BusinessRuleViolation, match="Chủ nhật"):
        settings.ensure_holidays([date(2026, 11, 29)], [date(2026, 11, 29)], set())
    with pytest.raises(BusinessRuleViolation, match="đã là ngày lễ"):
        settings.ensure_holidays([date(2026, 11, 24), date(2026, 11, 24)], [], set())
    with pytest.raises(BusinessRuleViolation, match="đã có báo cáo duyệt"):
        settings.ensure_holidays([date(2026, 11, 24)], [date(2026, 11, 24)], {date(2026, 11, 24)})


def test_br66_mail_settings_ac32() -> None:
    good = SettingsBusiness.mail_or_default(None)
    SettingsBusiness().ensure_mail(good)
    with pytest.raises(BusinessRuleViolation, match="phải chứa"):
        SettingsBusiness().ensure_mail(good.model_copy(update={"intro_template": "Daily report."}))
    with pytest.raises(BusinessRuleViolation, match="không được trống"):
        SettingsBusiness().ensure_mail(
            MailSettings.model_construct(greeting="", intro_template="{date}", closing="a", signature="b")
        )


def test_br70_excel_file_rule() -> None:
    assert ExcelFileRule().is_satisfied_by(UploadedFileDTO(filename="a.xlsx", content=b"x"))
    assert not ExcelFileRule().is_satisfied_by(UploadedFileDTO(filename="a.pdf", content=b"x"))
    assert not ExcelFileRule().is_satisfied_by(UploadedFileDTO(filename="a.xls", content=b"x" * (10 * 1024 * 1024 + 1)))


# ---- BR-74, BR-75 ----
def test_br74_br75_history_decisions_ac37() -> None:
    def record(day: date, unit: UnitCode = UnitCode.SPIN_4, **changes: Decimal | None) -> HistoryRecord:
        return HistoryRecord(unit_code=unit, report_date=day, values=valid_values(unit.value) | changes)

    screen = UnitDailyEntry(report_date=date(2026, 11, 26), unit_code=UnitCode.SPIN_4, source=EntrySource.SCREEN)
    history = UnitDailyEntry(report_date=date(2026, 11, 25), unit_code=UnitCode.SPIN_4, source=EntrySource.HISTORY)
    existing = {(e.report_date, e.unit_code): e for e in (screen, history)}
    reports = {date(2026, 11, 27): DailyReport(report_date=date(2026, 11, 27), status=ReportStatus.APPROVED)}
    records = [
        record(date(2026, 11, 20)),
        record(date(2026, 11, 25)),
        record(date(2026, 11, 26)),
        record(date(2026, 11, 27)),
        record(date(2026, 11, 30)),  # today: not before yesterday... (today 30/11 -> yesterday 29/11)
        record(date(2025, 12, 31)),
        record(date(2026, 11, 19), spinning_closed=None),
        record(date(2026, 11, 18)),
        record(date(2026, 11, 18)),
        HistoryRecord(
            unit_code=UnitCode.SPIN_4, report_date=date(2026, 11, 17), values=valid_values("SPIN_4"), note="Thiếu thô"
        ),
    ]

    def targets(unit: UnitCode, day: date) -> dict:
        return calc.targets(unit, day, [], None)

    decisions = HistoryBusiness().decide(records, date(2026, 11, 30), existing, reports, targets)
    results = [(d.result, d.reason) for d in decisions]
    assert results[0] == (HistoryResult.NEW, "")
    assert results[1] == (HistoryResult.OVERWRITE, "")
    assert results[2] == (HistoryResult.SKIP, "Đã có số do ngành gửi, không ghi đè")
    assert results[3] == (HistoryResult.SKIP, "Ngày đã duyệt, mở lại báo cáo trước khi ghi đè")
    assert results[4][0] == HistoryResult.SKIP and results[5][0] == HistoryResult.SKIP
    assert "phải là số" in results[6][1]
    assert results[7] == results[8] == (HistoryResult.SKIP, "Ngày bị trùng trong file")
    assert "tiếng Anh" in results[9][1]
