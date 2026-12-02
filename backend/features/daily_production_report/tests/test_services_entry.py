"""Service tests of Screen 1 (UC-01..UC-06, UC-25) with a fixed Vietnam clock (Monday 30/11/2026 09:12)."""

from datetime import date
from decimal import Decimal

import pytest

from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.controllers.daily_production_report_controller import (
    DailyProductionReportController,
)
from backend.features.daily_production_report.dto.entry_dto import (
    NoProductionRequest,
    OpenEntryFormRequest,
    PreviewEntryRequest,
    ReadSewingFileRequest,
    SaveDyeingPlanRequest,
    SewingTemplateRequest,
    SubmitEntryRequest,
)
from backend.features.daily_production_report.exceptions import NotSewingUnitError, ReportFileError
from backend.features.daily_production_report.models.enums import EntrySource, EntryStatus, UnitCode
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)
from backend.features.daily_production_report.services.open_entry_form_service import OpenEntryFormService
from backend.features.daily_production_report.services.report_no_production_service import (
    ReportNoProductionService,
)
from backend.features.daily_production_report.services.submit_entry_service import SubmitEntryService
from backend.features.daily_production_report.tests.conftest import excel_file, valid_values, vn

D = Decimal
DAY = date(2026, 11, 28)


def submit(clock, unit: str, day: date = DAY, note: str = "", **changes) -> str:
    values = valid_values(unit) | changes
    request = SubmitEntryRequest(unit_code=unit, report_date=day, values=values, extra_note=note)
    return SubmitEntryService(clock).handle(request).message


def at(hour: int, minute: int):
    """Clock of Monday 30/11/2026 at hh:mm."""
    return lambda: vn(2026, 11, 30, hour, minute)


def save_plan(month: str = "2026-11") -> None:
    DailyProductionReportController().save_dyeing_plan(
        SaveDyeingPlanRequest(
            month=month,
            dyeing_total_kg=D(825000),
            presetting_total_kg=D(660000),
            finishing_total_kg=D(1100000),
            inbound_total_kg=D(742500),
            working_days=D(22),
        )
    )


def test_ac01_reporter_opens_own_unit_with_default_date(clock, as_user) -> None:
    as_user("thu.le", "SPIN_4")
    form = OpenEntryFormService(clock).handle(OpenEntryFormRequest())
    assert form.unit_code == "SPIN_4" and [u.code for u in form.allowed_units] == ["SPIN_4"]
    assert form.report_date == DAY
    assert form.deadline == vn(2026, 11, 30, 10)
    assert form.status_label == "Chưa gửi"
    assert {row.field for row in form.rows} >= {"spinning_closed", "inbound_kg", "run_spinning"}


def test_ac02_reporter_without_unit(clock, as_user) -> None:
    as_user("nobody")
    form = OpenEntryFormService(clock).handle(OpenEntryFormRequest())
    assert form.message == "Bạn chưa được phân đơn vị nào. Liên hệ người phụ trách báo cáo."
    assert form.allowed_units == []


def test_ac33_reporter_cannot_open_other_unit(clock, as_user) -> None:
    as_user("thu.le", "SPIN_4")
    with pytest.raises(BusinessRuleViolation, match="Bạn không được nhập số cho đơn vị này"):
        OpenEntryFormService(clock).handle(OpenEntryFormRequest(unit_code="SPIN_1"))
    with pytest.raises(BusinessRuleViolation, match="Bạn không được nhập số cho đơn vị này"):
        submit(clock, "SPIN_1")


def test_ac03_preview_knitting() -> None:
    preview = DailyProductionReportController().preview_entry(
        PreviewEntryRequest(unit_code="KNIT_HCM", report_date=DAY, values=valid_values("KNIT_HCM"))
    )
    rows = {row.field: row for row in preview.rows}
    assert rows["actual_total"].actual == 25075 and rows["actual_total"].target == 32500
    assert round(rows["actual_total"].percent, 1) == D("77.2")
    assert round(rows["single_running"].percent, 1) == D("81.6")
    assert round(rows["run_knitting"].percent, 1) == D("79.4") and not rows["run_knitting"].editable
    assert preview.breaches == []


def test_ac04_breach_needs_english_note(clock) -> None:
    with pytest.raises(BusinessRuleViolation, match=r"% sản lượng tổng là 67,7%, vượt ngưỡng \(dưới 70%\)"):
        submit(clock, "KNIT_HCM", inside_sale_kg=D(20647))
    with pytest.raises(BusinessRuleViolation, match="tiếng Anh"):
        submit(clock, "KNIT_HCM", note="Sản lượng thấp do thiếu sợi", inside_sale_kg=D(20647))
    message = submit(clock, "KNIT_HCM", note="Low orders this week.", inside_sale_kg=D(20647))
    assert message == "Đã gửi số của Dệt kim HCM ngày 28/11/2026."
    form = OpenEntryFormService(clock).handle(OpenEntryFormRequest(unit_code="KNIT_HCM", report_date=DAY))
    assert form.breaches and form.extra_note == "Low orders this week." and form.already_submitted


def test_ac06_late_first_sending_stays_late(clock) -> None:
    assert submit(clock, "SPIN_4").endswith("28/11/2026.")
    assert "(gửi trễ)" in submit(at(10, 5), "SPIN_1")
    assert "(gửi trễ)" in submit(at(11, 0), "SPIN_1")
    entries = UnitDailyEntryRepository().by_date(DAY)
    assert not entries[UnitCode.SPIN_4].is_late and entries[UnitCode.SPIN_1].is_late
    assert entries[UnitCode.SPIN_1].first_submitted_at == vn(2026, 11, 30, 10, 5)


def test_ac07_ac08_cell_rules_refuse_and_save_nothing(clock) -> None:
    with pytest.raises(BusinessRuleViolation, match=r"Máy Single chạy\" \(110\) lớn hơn tổng máy \(103\)"):
        submit(clock, "KNIT_HCM", single_running=D(110))
    with pytest.raises(BusinessRuleViolation, match="Hàng loại A không được lớn hơn sản lượng"):
        submit(clock, "WEAVING", output_m=D(35185), a_grade_m=D(36000))
    assert UnitDailyEntryRepository().count() == 0


def test_ac09_ac10_dyeing_monthly_plan(clock) -> None:
    with pytest.raises(BusinessRuleViolation, match="Chưa có mục tiêu tháng 11/2026 của Nhuộm HCM"):
        submit(clock, "DYE_HCM")
    controller = DailyProductionReportController()
    message = controller.save_dyeing_plan(
        SaveDyeingPlanRequest(
            month="2026-11",
            dyeing_total_kg=D(825000),
            presetting_total_kg=D(293575),
            finishing_total_kg=D(1315326),
            inbound_total_kg=D(742500),
            working_days=D(22),
        )
    ).message
    assert message.startswith("Đã lưu mục tiêu tháng 11/2026: nhuộm 37.500 kg/ngày")
    with pytest.raises(BusinessRuleViolation, match="Số ngày làm việc"):
        controller.save_dyeing_plan(
            SaveDyeingPlanRequest(
                month="2026-11",
                dyeing_total_kg=D(1),
                presetting_total_kg=D(1),
                finishing_total_kg=D(1),
                inbound_total_kg=D(1),
                working_days=D(0),
            )
        )
    save_plan()
    assert submit(clock, "DYE_HCM").startswith("Đã gửi số của Nhuộm HCM")
    form = OpenEntryFormService(clock).handle(OpenEntryFormRequest(unit_code="DYE_HCM", report_date=DAY))
    assert form.is_dyeing_hcm and form.dyeing_plan.daily_dyeing_kg == 37500


def test_ac17_rest_day_is_saved_with_message(clock) -> None:
    message = submit(clock, "SPIN_4", day=date(2026, 11, 29))
    assert message.endswith("Ngày nghỉ - số được lưu nhưng không đưa vào báo cáo.")
    entry = UnitDailyEntryRepository().get_entry(date(2026, 11, 29), UnitCode.SPIN_4)
    assert entry.is_rest_day and not entry.is_late


def test_br04_future_date_refused(clock) -> None:
    with pytest.raises(BusinessRuleViolation, match="tương lai"):
        submit(clock, "SPIN_4", day=date(2026, 12, 1))


def test_ac18_no_production(clock) -> None:
    service = ReportNoProductionService(clock)
    with pytest.raises(BusinessRuleViolation, match="Vui lòng nhập lý do"):
        service.handle(NoProductionRequest(unit_code="SPIN_1", report_date=DAY, reason=""))
    submit(clock, "SPIN_1")
    message = service.handle(NoProductionRequest(unit_code="SPIN_1", report_date=DAY, reason="Maintenance.")).message
    assert message == "Đã báo Sợi 1 không sản xuất ngày 28/11/2026."
    entry = UnitDailyEntryRepository().get_entry(DAY, UnitCode.SPIN_1)
    assert entry.status == EntryStatus.NO_PRODUCTION and entry.values == {}


def test_ac14_sewing_file(clock) -> None:
    controller = DailyProductionReportController()
    template = controller.download_sewing_template(SewingTemplateRequest(unit_code="SEW_XM3"))
    assert template.filename == "mau-so-may-SEW_XM3.xlsx"
    with pytest.raises(NotSewingUnitError):
        controller.download_sewing_template(SewingTemplateRequest(unit_code="SPIN_1"))
    header = [
        "Xưởng",
        "Nhóm chuyền",
        "MO cả ngày ($)",
        "Giờ làm",
        "Mục tiêu MO 8h ($)",
        "Mục tiêu sản lượng (pcs)",
        "Sản lượng (pcs)",
        "Mục tiêu cắt (pcs)",
        "Số cắt (pcs)",
        "% đồng bộ mã hàng",
        "Số công nhân may",
    ]
    row = ["XM3", "Tất cả", 46.29, 8.79, 46.09, 11231, 10670, 17000, 11291, 0.83, 317]
    read = controller.read_sewing_file(
        ReadSewingFileRequest(unit_code="SEW_XM3", file=excel_file({"May": [header, row]}))
    )
    assert read.values["mo_full_day_usd"] == D("46.29") and read.values["matching_style_pct"] == D("83.00")
    assert "Gửi số" in read.message
    assert UnitDailyEntryRepository().count() == 0  # nothing saved
    with pytest.raises(ReportFileError, match="không phải May XM3"):
        controller.read_sewing_file(
            ReadSewingFileRequest(unit_code="SEW_XM3", file=excel_file({"May": [header, ["XM2", *row[1:]]]}))
        )
    with pytest.raises(ReportFileError, match="File thiếu cột: Số cắt"):
        file = excel_file({"May": [header[:8] + header[9:], row[:8] + row[9:]]})
        controller.read_sewing_file(ReadSewingFileRequest(unit_code="SEW_XM3", file=file))
    with pytest.raises(ReportFileError, match="dòng 2 không phải số"):
        bad = ["XM3", "Tất cả", "abc", *row[3:]]
        controller.read_sewing_file(ReadSewingFileRequest(unit_code="SEW_XM3", file=excel_file({"May": [header, bad]})))
    vl = [
        ["XM1 VL", "Chuyền cũ", 36, 9, 35, 5000, 5100, None, 6000, 90, 500],
        ["XM1 VL", "Chuyền mới", 25, 9, None, 500, 520, None, None, 80, 60],
    ]
    values = controller.read_sewing_file(
        ReadSewingFileRequest(unit_code="SEW_XM1VL", file=excel_file({"May": [header, *vl]}))
    ).values
    assert values["old_output_pcs"] == 5100 and values["new_output_pcs"] == 520 and values["cutting_actual_pcs"] == 6000
    with pytest.raises(ReportFileError, match="Chuyền mới"):
        controller.read_sewing_file(
            ReadSewingFileRequest(unit_code="SEW_XM1VL", file=excel_file({"May": [header, vl[0]]}))
        )
    request = SubmitEntryRequest(unit_code="SEW_XM3", report_date=DAY, values=valid_values("SEW_XM3"), from_file=True)
    SubmitEntryService(clock).handle(request)
    assert UnitDailyEntryRepository().get_entry(DAY, UnitCode.SEW_XM3).source == EntrySource.SEWING_FILE
