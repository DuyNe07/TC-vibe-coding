"""Service tests of Screen 6 (UC-21..UC-23) with in-memory files that mimic the legacy layouts (5.2 - 5.5)."""

from datetime import date, datetime
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.base import EmptyRequest, UploadedFileDTO
from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.controllers.daily_production_report_controller import (
    DailyProductionReportController,
)
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.entry_dto import SubmitEntryRequest
from backend.features.daily_production_report.dto.history_dto import HistoryFileKind, HistoryFileRequest
from backend.features.daily_production_report.exceptions import ReportFileError
from backend.features.daily_production_report.models.daily_report import DailyReport
from backend.features.daily_production_report.models.enums import EntrySource, ReportStatus, UnitCode
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.repositories.unit_daily_entry_repository import (
    UnitDailyEntryRepository,
)
from backend.features.daily_production_report.services.commit_history_service import CommitHistoryService
from backend.features.daily_production_report.services.preview_history_service import PreviewHistoryService
from backend.features.daily_production_report.services.submit_entry_service import SubmitEntryService
from backend.features.daily_production_report.tests.conftest import excel_file, valid_values

D = Decimal
ctrl = DailyProductionReportController()


def spinning_file() -> UploadedFileDTO:
    block = [None] * 16
    top = [None, "SỢI 1", *block[:15], "SỢI 4", *block[:15]]
    groups = [
        None,
        "MÁY SỢI CON",
        None,
        None,
        "SẢN LƯỢNG MÁY SỢI CON",
        "GHI CHÚ LÝ DO ĐÓNG MÁY",
        "MÁY VORTEX",
        None,
        None,
    ]
    groups += [
        "SẢN LƯỢNG MÁY MVS",
        "GHI CHÚ LÝ DO ĐÓNG MÁY",
        "SẢN LƯỢNG MÁY CON + MVS",
        "SẢN LƯỢNG NHẬP KHO",
        None,
        None,
        "NE.BQ",
        "COST",
    ]
    groups += ["MÁY SỢI CON", None, None, "SẢN LƯỢNG MÁY SỢI CON", "GHI CHÚ LÝ DO ĐÓNG MÁY", "MÁY MVS", None, None]
    groups += [
        "SẢN LƯỢNG MÁY MVS",
        "GHI CHÚ LÝ DO ĐÓNG MÁY",
        "SẢN LƯỢNG MÁY CON + MVS",
        "SẢN LƯỢNG NHẬP KHO",
        None,
        None,
        "NE.BQ",
        "COST",
    ]
    machine = ["Tổng máy", "Tổng số máy đóng", "Tổng số máy được huy động", "Tổng (kg)", None]
    sub_block = [*machine, *machine, "Tổng (kg)", "Mục tiêu (kg)", "SLNK (kg)", "% đạt", None, None]
    subs = ["NGÀY", *sub_block, *sub_block]

    def day(d: datetime, s1: list, s4: list) -> list:
        return [d, *s1, *s4]

    s1 = [4, 0, 4, 250, None, 1, 0, 1, 11, None, 261, 500, 302.4, 0.6048, 30, None]
    s4 = [103, 0, 103, 20202.6, None, 4, 1, 3, 2894.6, None, 23097.2, 22000, 36752.56, 1.67, 26, None]
    holiday = ["NGHỈ LỄ", *[None] * 15]
    rows = [
        top,
        groups,
        subs,
        day(datetime(2026, 11, 27), holiday, holiday),
        day(datetime(2026, 11, 28), s1, s4),
        ["Tổng 11.2026", *s1, *s4],
    ]
    return excel_file({"bao cao sl ngay": rows}, "SP DAYLY REPORT.xlsx")


def knitting_file() -> UploadedFileDTO:
    rows = [
        ["Item", None, None, None, "Nov.01", "Nov.02"],
        ["Knitting Production", "INSIDE", "Target", "Fabric(Kg)", None, 29250],
        [None, None, "Actual", "Sale", None, 20214],
        [None, None, None, "Processing", None, 2177],
        [None, None, None, "Yoko(Kg)", None, 401],
        [None, None, "M/C active", "Single (Set)", None, 71],
        [None, None, None, "Double (Set)", None, 66],
        [None, None, None, "Yoko (Set)", None, 67],
        [None, "OUTSIDE", "Actual", "Sale", None, 1101],
        [None, None, None, "Processing", None, 0],
        ["INBOUND", None, "Inside", "Fabric(Kg)", None, 9352],
    ]
    return excel_file({"NOVEMBER": rows}, "KNITTING - MONTHLY REPORT PRODUCTION- NOVEMBER 2026.xlsx")


def dyeing_file() -> UploadedFileDTO:
    rows = [
        [
            None,
            "Index",
            None,
            None,
            None,
            "T09/2026",
            None,
            None,
            datetime(2026, 9, 2),
            None,
            datetime(2026, 9, 3),
            None,
        ],
        [None, "Dyeing production (greige fb)", None, "Plan", "kg", 825000, None, None, 37500, 0, 37500, 0],
        [None, None, None, "Actual", "kg", 1, None, None, None, None, 40128.7, None],
        [None, "Tenter production", "Pre-setting tenter", "Plan", "kg", 1, None, None, 1, 0, 1, 0],
        [None, None, None, "Actual", "kg", 1, None, None, None, None, 2607, None],
        [None, None, "Finishing tenter", "Plan", "kg", 1, None, None, 1, 0, 1, 0],
        [None, None, None, "Actual", "kg", 1, None, None, None, None, 36679, None],
        [None, "Inbound warehouse (finishied fb)", "Plan", "Plan", "kg", 1, None, None, 1, None, 1, None],
        [None, None, "Actual", "Total", "kg", 1, None, None, None, None, 24114, None],
        [None, None, None, "TC", "kg", 1, None, None, 0, None, 21638, None],
        [None, None, None, "GC", "kg", 1, None, None, None, None, 2476, None],
        [None, "Operation %", None, "Act operating (by time)", "%", 1, None, None, None, None, 0.892276, None],
        [None, "Redye", None, "Plan %", "%", 0.07, None, None, 0.07, None, 0.07, None],
        [None, None, None, "Act %", "%", 0.085, None, None, None, None, 0.075517, None],
        [None, None, None, "Act (kg)", "kg", 1, None, None, None, None, 3030.4, None],
    ]
    return excel_file({"Daily report": rows}, "DYEING - DAILY PRODUCTION REPORT 2026 - T09.xlsx")


def request(kind: HistoryFileKind, file: UploadedFileDTO, year: int = 2026) -> HistoryFileRequest:
    return HistoryFileRequest(file_kind=kind, year=year, file=file)


def test_ac34_ac37_ac38_spinning_history(clock) -> None:
    preview = PreviewHistoryService(clock).handle(request(HistoryFileKind.SPINNING, spinning_file()))
    assert (preview.total, preview.new, preview.errors) == (2, 2, 0)  # holiday and total rows ignored
    assert preview.date_from == preview.date_to == date(2026, 11, 28)
    result = CommitHistoryService(clock).handle(request(HistoryFileKind.SPINNING, spinning_file()))
    assert result.message == "Đã lưu 2 dòng mới, ghi đè 0 dòng, bỏ qua 0 dòng lỗi."
    entry = UnitDailyEntryRepository().get_entry(date(2026, 11, 28), UnitCode.SPIN_4)
    assert entry.source == EntrySource.HISTORY and not entry.is_late
    assert entry.values == {
        "spinning_closed": 0,
        "mvs_closed": 1,
        "spinning_output_kg": D("20202.6"),
        "mvs_output_kg": D("2894.6"),
        "inbound_kg": D("36752.6"),
    }
    assert DailyReportRepository().by_date(date(2026, 11, 28)).status == ReportStatus.HISTORY
    again = PreviewHistoryService(clock).handle(request(HistoryFileKind.SPINNING, spinning_file()))
    assert again.overwrite == 2 and again.new == 0
    report = ctrl.get_daily_report(ReportDateRequest(report_date=date(2026, 11, 28)))
    assert report.status == "Lịch sử" and report.sections[0].tables[0].rows[0][2] == "No data"
    assert report.sections[4].tables[0].rows[2][7] == "36,753"
    log = ctrl.list_action_log(ReportDateRequest(report_date=date(2026, 11, 28))).rows
    assert [(row.action, row.detail) for row in log] == [("Đưa lịch sử", "2 dòng")]


def test_ac37_history_does_not_overwrite_units_or_approved_days(clock) -> None:
    values = valid_values("SPIN_4")
    SubmitEntryService(clock).handle(
        SubmitEntryRequest(unit_code="SPIN_4", report_date=date(2026, 11, 28), values=values)
    )
    preview = PreviewHistoryService(clock).handle(request(HistoryFileKind.SPINNING, spinning_file()))
    reasons = {row.unit_name: row.reason for row in preview.rows}
    assert reasons["Sợi 4"] == "Đã có số do ngành gửi, không ghi đè" and reasons["Sợi 1"] == ""
    DailyReportRepository().save(DailyReport(report_date=date(2026, 11, 28), status=ReportStatus.APPROVED))
    preview = PreviewHistoryService(clock).handle(request(HistoryFileKind.SPINNING, spinning_file()))
    assert {row.reason for row in preview.rows} == {"Ngày đã duyệt, mở lại báo cáo trước khi ghi đè"}


def test_ac35_knitting_legacy(clock) -> None:
    preview = PreviewHistoryService(clock).handle(request(HistoryFileKind.KNITTING, knitting_file()))
    assert [(row.report_date, row.result) for row in preview.rows] == [(date(2026, 11, 2), "Thêm mới")]
    CommitHistoryService(clock).handle(request(HistoryFileKind.KNITTING, knitting_file()))
    entry = UnitDailyEntryRepository().get_entry(date(2026, 11, 2), UnitCode.KNIT_HCM)
    assert entry.values == {
        "inside_sale_kg": 20214,
        "inside_processing_kg": 2177,
        "outside_kg": 1101,
        "single_running": 71,
        "double_running": 66,
        "yoko_running": 67,
    }


def test_ac36_dyeing_legacy(clock) -> None:
    preview = PreviewHistoryService(clock).handle(request(HistoryFileKind.DYEING, dyeing_file()))
    assert [row.report_date for row in preview.rows] == [date(2026, 9, 3)]  # 02/09 has no actual: skipped
    CommitHistoryService(clock).handle(request(HistoryFileKind.DYEING, dyeing_file()))
    entry = UnitDailyEntryRepository().get_entry(date(2026, 9, 3), UnitCode.DYE_HCM)
    assert entry.values["dyeing_kg"] == D("40128.7") and entry.values["redye_pct"] == D("7.6")
    assert (entry.values["inbound_sales_kg"], entry.values["inbound_processing_kg"]) == (21638, 2476)
    assert entry.values["workshop_time_pct"] == D("89.2")
    report = ctrl.get_daily_report(ReportDateRequest(report_date=date(2026, 9, 3)))
    assert report.sections[2].tables[0].rows[0][2] == "40,129"


def test_history_template_round_trip(clock) -> None:
    template = ctrl.download_history_template(EmptyRequest())
    workbook = load_workbook(BytesIO(template.content))
    assert len(workbook.sheetnames) == 11 and "May XM1 VL" in workbook.sheetnames
    sheet = workbook["Soi 4"]
    assert [c.value for c in sheet[1]][:2] == ["Ngày", "Máy sợi con đóng"]
    sheet.append(["28/11/2026", 0, 1, 20202.6, 2894.6, 36752.6, "The control number of Spinning is normal."])
    sheet.append(["27/11/2026", 0, None, 20202.6, 2894.6, 36752.6, None])
    buffer = BytesIO()
    workbook.save(buffer)
    file = UploadedFileDTO(filename="history.xlsx", content=buffer.getvalue())
    preview = PreviewHistoryService(clock).handle(request(HistoryFileKind.TEMPLATE, file))
    assert [(row.result, row.reason) for row in preview.rows] == [
        ("Thêm mới", ""),
        ("Bỏ qua", "Thiếu ô Máy MVS đóng"),
    ]
    result = CommitHistoryService(clock).handle(request(HistoryFileKind.TEMPLATE, file))
    assert (result.created, result.skipped) == (1, 1)
    note = UnitDailyEntryRepository().get_entry(date(2026, 11, 28), UnitCode.SPIN_4).note
    assert note == "The control number of Spinning is normal."


def test_ac39_wrong_files(clock) -> None:
    with pytest.raises(BusinessRuleViolation, match="File phải là Excel"):
        PreviewHistoryService(clock).handle(
            request(HistoryFileKind.SPINNING, UploadedFileDTO(filename="a.pdf", content=b"x"))
        )
    with pytest.raises(ReportFileError, match="File không đúng mẫu File cũ Sợi"):
        PreviewHistoryService(clock).handle(request(HistoryFileKind.SPINNING, knitting_file()))
    with pytest.raises(ReportFileError, match="File không đúng mẫu File cũ Dệt kim HCM"):
        PreviewHistoryService(clock).handle(request(HistoryFileKind.KNITTING, spinning_file()))
    with pytest.raises(ReportFileError, match="File không đúng mẫu File mẫu lịch sử"):
        PreviewHistoryService(clock).handle(request(HistoryFileKind.TEMPLATE, spinning_file()))
