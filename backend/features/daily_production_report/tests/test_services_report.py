"""Service tests of Screens 2, 3, 4 (UC-07..UC-14, UC-24, UC-27)."""

from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.constants import UNITS
from backend.features.daily_production_report.controllers.daily_production_report_controller import (
    DailyProductionReportController,
)
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.entry_dto import (
    NoProductionRequest,
    SaveDyeingPlanRequest,
    SubmitEntryRequest,
)
from backend.features.daily_production_report.dto.report_dto import (
    ListReportDaysRequest,
    ReopenReportRequest,
    SaveSectionNoteRequest,
)
from backend.features.daily_production_report.dto.status_dto import ReturnEntryRequest
from backend.features.daily_production_report.exceptions import ApproverRequiredError, ReportNotAvailableError
from backend.features.daily_production_report.services.approve_report_service import ApproveReportService
from backend.features.daily_production_report.services.get_daily_report_service import GetDailyReportService
from backend.features.daily_production_report.services.get_mail_content_service import GetMailContentService
from backend.features.daily_production_report.services.get_submission_status_service import (
    GetSubmissionStatusService,
)
from backend.features.daily_production_report.services.report_no_production_service import (
    ReportNoProductionService,
)
from backend.features.daily_production_report.services.submit_entry_service import SubmitEntryService
from backend.features.daily_production_report.tests.conftest import valid_values, vn

D = Decimal
DAY = date(2026, 11, 28)
ctrl = DailyProductionReportController()


def at(hour: int, minute: int = 0):
    """Clock of Monday 30/11/2026 at hh:mm."""
    return lambda: vn(2026, 11, 30, hour, minute)


def send(unit: str, clock=None, note: str = "", **changes) -> None:
    request = SubmitEntryRequest(unit_code=unit, report_date=DAY, values=valid_values(unit) | changes, extra_note=note)
    SubmitEntryService(clock or at(9, 12)).handle(request)


def send_all(skip: tuple[str, ...] = ()) -> None:
    ctrl.save_dyeing_plan(
        SaveDyeingPlanRequest(
            month="2026-11",
            dyeing_total_kg=D(825000),
            presetting_total_kg=D(660000),
            finishing_total_kg=D(1100000),
            inbound_total_kg=D(742500),
            working_days=D(22),
        )
    )
    for unit in UNITS:
        if unit.code.value not in skip:
            send(unit.code.value)


def approve() -> str:
    return ApproveReportService(at(10, 25)).handle(ReportDateRequest(report_date=DAY)).message


def test_ac19_submission_status() -> None:
    send_all(skip=("DYE_DN", "SPIN_1", "WEAVING"))
    send("WEAVING", clock=at(10, 5))
    ReportNoProductionService(at(9, 30)).handle(
        NoProductionRequest(unit_code="SPIN_1", report_date=DAY, reason="Maintenance.")
    )
    status = GetSubmissionStatusService(at(10, 30)).handle(ReportDateRequest())
    assert status.report_date == DAY and status.report_status == "Đang nhận số"
    assert status.counts["Đã gửi"] == 8 and status.counts["Gửi trễ"] == 1
    assert status.counts["Không sản xuất"] == 1 and status.counts["Quá hạn"] == 1
    rows = {row.unit_code: row for row in status.rows}
    assert rows["DYE_DN"].status_label == "Quá hạn" and len(status.rows) == 11
    rest = GetSubmissionStatusService(at(10, 30)).handle(ReportDateRequest(report_date=date(2026, 11, 29)))
    assert rest.is_rest_day and rest.rows == [] and rest.message == "Ngày nghỉ - không có báo cáo"


def test_ac20_ac21_ac22_approve_return_reopen(as_user) -> None:
    send_all(skip=("DYE_DN",))
    with pytest.raises(BusinessRuleViolation, match="Chưa thể duyệt: .*Nhuộm ĐN."):
        approve()
    send("DYE_DN")
    message = ctrl.return_entry(ReturnEntryRequest(report_date=DAY, unit_code="WEAVING", reason="Output seems wrong."))
    assert message.message == "Đã trả lại số của Dệt thoi."
    with pytest.raises(BusinessRuleViolation, match="Dệt thoi"):
        approve()
    send("WEAVING")
    assert approve() == 'Đã duyệt báo cáo ngày 28/11/2026. Bấm "Chép nội dung mail" để gửi.'
    with pytest.raises(BusinessRuleViolation, match="Báo cáo ngày 28/11/2026 đã duyệt, không sửa được"):
        send("SPIN_4", clock=at(11))
    with pytest.raises(BusinessRuleViolation, match="Vui lòng nhập lý do"):
        ctrl.reopen_report(ReopenReportRequest(report_date=DAY, reason=""))
    assert (
        "Đã mở lại báo cáo ngày 28/11/2026"
        in ctrl.reopen_report(ReopenReportRequest(report_date=DAY, reason="Fix.")).message
    )
    as_user("director")
    assert ctrl.list_report_days(ListReportDaysRequest()).rows == []
    hidden = ctrl.get_daily_report(ReportDateRequest(report_date=DAY))
    assert not hidden.viewable and hidden.message == "Báo cáo ngày 28/11/2026 chưa được duyệt."
    with pytest.raises(ReportNotAvailableError):
        ctrl.export_report_excel(ReportDateRequest(report_date=DAY))
    with pytest.raises(ApproverRequiredError):
        ctrl.approve_report(ReportDateRequest(report_date=DAY))


def test_ac23_ac24_ac26_ac27_report_mail_excel(as_user) -> None:
    send_all()
    report = GetDailyReportService(at(10)).handle(ReportDateRequest(report_date=DAY))
    weaving = report.sections[1]
    assert weaving.note == "- The control number of Weaving is normal." and not weaving.note_edited
    assert report.subject == "[28th NOV] DAILY PRODUCTION REPORT" and report.missing_units == []
    knitting = report.sections[0]
    assert knitting.heading == "1/ Knitting (Saturday – 28th November)"
    assert knitting.tables[0].rows[3] == ["Total", "32,500", "25,075", "77.2%"]
    sewing = report.sections[3].tables[0]
    assert sewing.columns[4] == "XM1 (VL) 29 old lines" and sewing.rows[3][1] == "$42.13"
    assert ctrl.save_section_note(
        SaveSectionNoteRequest(report_date=DAY, section_number=2, text="- Edited.")
    ).message == ("Đã lưu ghi chú phần Weaving.")
    assert ctrl.get_daily_report(ReportDateRequest(report_date=DAY)).sections[1].note == "- Edited."
    ctrl.save_section_note(SaveSectionNoteRequest(report_date=DAY, section_number=2, text=None))
    assert ctrl.get_daily_report(ReportDateRequest(report_date=DAY)).sections[1].note.endswith("is normal.")
    before = GetMailContentService(at(10)).handle(ReportDateRequest(report_date=DAY))
    assert not before.can_copy and before.message == "Duyệt báo cáo trước khi chép nội dung mail."
    approve()
    mail = GetMailContentService(at(11)).handle(ReportDateRequest(report_date=DAY))
    assert mail.can_copy and mail.subject == "[28th NOV] DAILY PRODUCTION REPORT"
    assert mail.body.startswith("Dear Mr. Song,")
    assert "I would like to send you the daily report of production on 28th November 2026." in mail.body
    assert "1/ Knitting (Saturday – 28th November)" in mail.body and "*Note:" in mail.body
    assert mail.body.rstrip().endswith("Mobile: 0938 452 732")
    file = ctrl.export_report_excel(ReportDateRequest(report_date=DAY))
    assert file.filename == "bao-cao-san-xuat-2026-11-28.xlsx"
    sheet = load_workbook(BytesIO(file.content))["Report"]
    texts = [str(c.value) for row in sheet.iter_rows() for c in row if c.value is not None]
    assert texts[0] == "[28th NOV] DAILY PRODUCTION REPORT" and "6/ TCDN Dyeing (Saturday – 28th November)" in texts
    with pytest.raises(BusinessRuleViolation, match="đã duyệt, không sửa được"):
        ctrl.save_section_note(SaveSectionNoteRequest(report_date=DAY, section_number=2, text="- Late edit."))
    as_user("director")
    days = ctrl.list_report_days(ListReportDaysRequest())
    assert days.latest_viewable == DAY and [r.status for r in days.rows] == ["Đã duyệt"]
    assert GetDailyReportService(at(11)).handle(ReportDateRequest()).report_date == DAY


def test_ac04b_note_without_breach_in_report() -> None:
    send("WEAVING", note="Loom 12 stopped due to power failure at 14:00.")
    report = ctrl.get_daily_report(ReportDateRequest(report_date=DAY))
    assert report.sections[1].note == "- Loom 12 stopped due to power failure at 14:00."
    assert report.sections[0].tables[0].rows[0][2] == "Not submitted"


def test_ac17_rest_day_report_and_ac40_log() -> None:
    rest = ctrl.get_daily_report(ReportDateRequest(report_date=date(2026, 11, 29)))
    assert rest.is_rest_day and rest.message == "Ngày 29/11/2026 là ngày nghỉ, không có báo cáo."
    send("SPIN_4")
    ctrl.return_entry(ReturnEntryRequest(report_date=DAY, unit_code="SPIN_4", reason="Check inbound."))
    send("SPIN_4")
    actions = [row.action for row in ctrl.list_action_log(ReportDateRequest(report_date=DAY)).rows]
    assert sorted(actions) == sorted(["Gửi số", "Trả lại", "Sửa số"])
