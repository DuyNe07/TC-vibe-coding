"""Extension 2026-12-21 "báo cáo doanh thu ngành – đợt 1: Nhuộm TCDN" (UC-105..UC-108, BR-195..BR-204): AC-252..AC-264."""

from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.exceptions import AppError
from backend.features.woven_costing.business.revenue_report_business import (
    FILE_PRICE_UNUSED,
    HT_NO_PRICE,
    RevenueReportBusiness,
)
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest
from backend.features.woven_costing.dto.department_dto import CreateRequestItemDTO, CreateRequestsRequest
from backend.features.woven_costing.dto.master_dto import SaveReportRateRequest
from backend.features.woven_costing.dto.revenue_dto import (
    RevenueCompareRequest,
    RevenueFileRequest,
    RevenueReportRequest,
    RevenueReviewRequest,
    RevenueReviewRowDTO,
)
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    ReportDepartment,
    ReportType,
    RequestKind,
)
from backend.features.woven_costing.models.revenue_report import RevenueLine, UnitCosts
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.compare_revenue_reports_service import CompareRevenueReportsService
from backend.features.woven_costing.services.create_sales_requests_service import CreateSalesRequestsService
from backend.features.woven_costing.services.export_revenue_compare_service import ExportRevenueCompareService
from backend.features.woven_costing.services.export_revenue_report_service import ExportRevenueReportService
from backend.features.woven_costing.services.get_revenue_report_service import GetRevenueReportService
from backend.features.woven_costing.services.list_report_rates_service import ListReportRatesService
from backend.features.woven_costing.services.review_revenue_lines_service import ReviewRevenueLinesService
from backend.features.woven_costing.services.save_report_rate_service import SaveReportRateService
from backend.features.woven_costing.services.save_revenue_plan_service import SaveRevenuePlanService
from backend.features.woven_costing.services.save_revenue_report_service import SaveRevenueReportService
from backend.features.woven_costing.tests.helpers import LEAD_FS1, SO, TODAY, as_user, seed_master, xlsx
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, _oc, _sheet
from backend.features.woven_costing.tests.test_revenue_report_20261202 import HEAD, _approved, _file

D = Decimal
MONTH = RevenueReportRequest(department=ReportDepartment.TCDN, month=11, year=2026)
WIDE = ["OC", "Mã hàng", "Sản lượng", "Loại hàng", "Khách hàng", "Quy trình", "Nguyên liệu", "Cấp màu"]


def _wide(rows: list[list[object]], name: str = "SL.xlsx") -> RevenueFileRequest:
    return RevenueFileRequest(department=ReportDepartment.TCDN, month=11, year=2026, file=xlsx([WIDE, *rows], name))


def _get(**changes: object):  # type: ignore[no-untyped-def]
    with as_user(TCDN):
        return GetRevenueReportService().handle(MONTH.model_copy(update=changes))


def test_ac252_prices_only_from_documents_or_ht_rows() -> None:
    """AC-252 (BR-195, BR-196)."""
    seed_master()
    _approved(_oc(1))
    rows = [
        [_oc(1), "", 100, "FS1", 1, 1, 1],  # file prices of an OC with a document are not used
        ["KDV20-GC-LO-1226-2.1", "", 200, "FS2-GC", 500, 100, 9000],
        ["SHT10-GC-EX-0926-3.1", "", 300, "HT", None, 246, 12061],
        ["SHT10-GC-EX-0926-4.1", "", 400, " ht ", None, None, None],
    ]
    with as_user(TCDN):
        saved = SaveRevenueReportService().handle(_file(rows, HEAD))
    sheet, job_row, ht, ht_empty = saved.lines
    assert sheet.source.startswith("Phiếu ") and sheet.unit.labor != 1
    assert job_row.source == "Chưa có đơn giá" and not job_row.is_job and job_row.amount.total == 0
    assert job_row.note.endswith(FILE_PRICE_UNUSED)
    assert (ht.source, ht.is_job, ht.unit.outsourcing) == ("File ngành", False, 12061)
    assert ht_empty.source == "Chưa có đơn giá" and ht_empty.note == HT_NO_PRICE and ht_empty.ht_blocked
    assert ht_empty.suggest_sales_username == "" and not job_row.ht_blocked


def test_ac253_total_revenue_includes_the_job_gap() -> None:
    """AC-253 (BR-196, BR-122): 1.000 m priced 18.000 đ/m, department cost 16.000 đ/m."""
    business = RevenueReportBusiness()
    job = RevenueLine(no=1, oc_no="A", meters=D(1000), is_job=True, job_price=D(18000), unit=UnitCosts(labor=D(16000)))
    company = RevenueLine(no=2, oc_no="B", meters=D(10), unit=UnitCosts(labor=D(100)))
    lines = [business._amounts(job), business._amounts(company)]
    totals = business.totals(lines)
    assert (totals.job_revenue, totals.job_gp, totals.company_revenue) == (D(16_000_000), D(2_000_000), D(1000))
    assert totals.grand_total == D(16_000_000) + D(2_000_000) + D(1000)
    assert totals.total_revenue == D(16_001_000)  # without the gap, as before (kept for the stored reports)


def test_ac254_department_reviews_on_the_report() -> None:
    """AC-254 (BR-197, UC-105)."""
    seed_master()
    first, second = _sheet(_oc(11)), _sheet(_oc(12))
    with as_user(TCDN):
        saved = SaveRevenueReportService().handle(_file([[_oc(11), "", 100], [_oc(12), "", 200]]))
    before = _get()
    assert [(x.doc_status, x.review_status, x.can_review) for x in before.lines] == [
        ("Chờ duyệt", "Chờ kiểm", True), ("Chờ duyệt", "Chờ kiểm", True)
    ]  # fmt: skip
    one, two = before.lines
    with as_user(TCDN), pytest.raises(AppError, match=rf"Dòng {_oc(12)}: vui lòng nhập lý do từ chối"):
        ReviewRevenueLinesService().handle(RevenueReviewRequest(**MONTH.model_dump(), rows=[
            RevenueReviewRowDTO(oc_no=two.oc_no, doc_id=two.doc_id, reject=True)]))  # fmt: skip
    with as_user(TCDN), pytest.raises(AppError, match="không chọn cả hai"):
        ReviewRevenueLinesService().handle(RevenueReviewRequest(**MONTH.model_dump(), rows=[
            RevenueReviewRowDTO(oc_no=one.oc_no, doc_id=one.doc_id, approve=True, reject=True, reason="abcdef")]))  # fmt: skip
    rows = [RevenueReviewRowDTO(oc_no=one.oc_no, doc_id=one.doc_id, approve=True),
            RevenueReviewRowDTO(oc_no=two.oc_no, doc_id=two.doc_id, reject=True, reason="sai cấp màu")]  # fmt: skip
    with as_user(TCDN):
        done = ReviewRevenueLinesService().handle(RevenueReviewRequest(**MONTH.model_dump(), rows=rows))
    assert done.message == "Đã lưu kết quả kiểm: 1 duyệt, 1 từ chối."
    after = _get()
    assert [x.review_status for x in after.lines] == ["Đã duyệt", "Từ chối"]
    assert after.totals.grand_total == saved.totals.grand_total  # amounts unchanged
    returned = CostsheetRepository().get(second.id)
    assert returned is not None and returned.status == CostsheetStatus.TRA_LAI
    assert first.id != second.id


def test_ac255_gaps_between_file_and_document() -> None:
    """AC-255 (BR-198): colour level written by the department differs from the costsheet (Dark)."""
    seed_master()
    _sheet(_oc(21))
    _sheet(_oc(22))
    with as_user(TCDN):
        saved = SaveRevenueReportService().handle(_wide([[_oc(21), "", 100, "", "", "", "", "MEDIUM"],
                                                         [_oc(22), "", 100, "", "", "", "", ""]]))  # fmt: skip
    gap, same = saved.lines
    assert gap.gaps == ["Cấp màu: ngành MEDIUM, Sales Dark"]
    assert same.gaps == []


def test_ac256_dyed_and_outsourcing_columns() -> None:
    """AC-256 (BR-199)."""
    business = RevenueReportBusiness()
    plain = UnitCosts(labor=D(100), outsourcing=D(0))
    assert business.dyed_flag("Pretreatment - High Pressure Dyeing - Tenter", [], plain) == "X"
    assert business.dyed_flag("Pretreatment - Kuster 2 - Tenter", [], plain) == "X"
    assert business.dyed_flag("Pretreatment - Coating - Curring", [], plain) == "0"
    assert business.dyed_flag("", ["Rapid"], plain) == "X"  # empty file process: the stages of the document
    outside = UnitCosts(overhead=D(246), outsourcing=D(12061))
    mixed = UnitCosts(labor=D(10), outsourcing=D(500))
    assert business.dyed_flag("Inspection, Packing", [], outside) == "GC NGOÀI"
    assert (business.outsource_scope(outside), business.outsource_scope(mixed), business.outsource_scope(plain)) == (
        "full", "công đoạn", ""
    )  # fmt: skip
    lines = [
        business._amounts(RevenueLine(no=1, oc_no="A", meters=D(2), unit=outside, outsource_scope="full")),
        business._amounts(RevenueLine(no=2, oc_no="B", meters=D(3), unit=mixed, outsource_scope="công đoạn")),
    ]
    totals = business.totals(lines)
    assert totals.outsourcing_full == D(24122) and totals.items.outsourcing - totals.outsourcing_full == D(1500)


def test_ac257_report_rate_of_the_year() -> None:
    """AC-257 (BR-200, UC-106)."""
    seed_master()
    with as_user(SO):
        rows = ListReportRatesService().handle(None).rows
        assert [(r.year, r.rate) for r in rows] == [(2026, D(24200))]
        saved = SaveReportRateService().handle(SaveReportRateRequest(year=2027, rate=D(25000)))
        assert saved.message == "Đã lưu tỷ giá báo cáo ngành năm 2027: 25.000."
        with pytest.raises(AppError, match="Tỷ giá phải lớn hơn 0."):
            SaveReportRateService().handle(SaveReportRateRequest(year=2027, rate=D(0)))
    with as_user(TCDN), pytest.raises(AppError):
        SaveReportRateService().handle(SaveReportRateRequest(year=2028, rate=D(1)))  # only SO
    now = _get()
    assert now.report_rate == D(24200) and now.exchange_rate == D(26000)  # the month rate stays for costing
    later = _get(year=2028)
    assert later.report_rate is None
    assert later.rate_message == "Chưa có tỷ giá báo cáo ngành năm 2028. Phòng SO nhập ở màn hình Tỷ giá."


def test_ac258_excel_like_the_department_sample() -> None:
    """AC-258 (BR-201)."""
    seed_master()
    _approved(_oc(31))
    with as_user(TCDN):
        SaveRevenueReportService().handle(_file([[_oc(31), "", 1000], ["SHT10-GC-EX-0926-9.1", "", 10, "HT", None,
                                                                          246, 12061]]))  # fmt: skip
        out = ExportRevenueReportService().handle(MONTH)
    book = load_workbook(BytesIO(out.content))
    details = book["Details_T11.26"]
    assert details["A1"].value == "BÁO CÁO DOANH THU NGÀNH NHUỘM DN" and details["A2"].value == "THÁNG 11 NĂM 2026"
    assert (details["F4"].value, details["K4"].value, details["T4"].value) == (
        "Nhuộm?", "Chi phí sản xuất (đ/m)", "Tổng doanh thu (đồng)"
    )  # fmt: skip
    assert details["K5"].value == "Nhân công" and details["AD4"].value == "GC?"
    assert details["S6"].value == "=SUM(K6:R6)" and details["T6"].value == "=$J6*K6"
    assert details["C7"].value == "SHT10-GC-EX-0926-9.1" and details["F7"].value == "GC NGOÀI"
    assert details["AD7"].value == "full" and details["AG6"].value == "Đã chốt đơn"
    summary = {row[0]: row for row in book["BCDT_SO"].iter_rows(min_row=2, values_only=True)}
    assert summary["GC ngoài _ toàn quy trình"][1] == round(10 * 12061)
    assert summary["Tổng doanh thu"][2] == round(summary["Tổng doanh thu"][1] / 24200, 2)


def test_ac260_sales_requests_for_slips_without_oc() -> None:
    """AC-260 (BR-202)."""
    seed_master()
    open_sheet = _sheet("")  # Chờ duyệt, no OC
    with as_user(LEAD_FS1):
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=open_sheet.id))
    stored = CostsheetRepository().get(open_sheet.id)
    assert stored is not None and stored.status == CostsheetStatus.DA_DUYET and not stored.oc_no
    with as_user(TCDN):
        SaveRevenueReportService().handle(_wide([
            ["KDV20-SX-LO-1226-41.1", "ZZZZZZZZZZ", 100, "", "", "", "", ""],
            ["KDV20-SX-LO-1226-42.1", stored.tcfno, 200, "", stored.customer_name, "", "", ""],
            ["SHT10-GC-EX-0926-43.1", "", 300, "HT", "", "", "", ""],
        ]))  # fmt: skip
    a, b, ht = _get().lines
    assert a.suggest_kind == RequestKind.PRICE_OC and a.suggest_docs == []
    assert b.suggest_kind == RequestKind.ENTER_OC and b.suggest_doc_id == stored.id
    assert b.suggest_reason == f"Có thể là phiếu {stored.label} (chưa ghi OC)"
    assert b.suggest_sales_username == stored.sales_username and ht.ht_blocked
    note = "Báo cáo doanh thu tháng 11/2026"
    with as_user(TCDN):
        bad = CreateSalesRequestsService(today=TODAY).handle(CreateRequestsRequest(
            department=Department.TCDN, from_report=True,
            items=[CreateRequestItemDTO(kind=RequestKind.ENTER_OC, oc_no=b.oc_no, sales_username="sales1", note=note)],
        ))  # fmt: skip
        assert bad.failed == [f'Dòng {b.oc_no}: loại "Nhập OC cho phiếu" cần chọn phiếu.']
        items = [
            CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=a.oc_no, sales_username="sales1", note=note),
            CreateRequestItemDTO(kind=RequestKind.ENTER_OC, oc_no=b.oc_no, doc_id=b.suggest_doc_id,
                                 sales_username=b.suggest_sales_username, note=note),
        ]  # fmt: skip
        sent = CreateSalesRequestsService(today=TODAY).handle(
            CreateRequestsRequest(department=Department.TCDN, items=items, from_report=True)
        )
        assert len(sent.created) == 2 and sent.failed == []
        again = CreateSalesRequestsService(today=TODAY).handle(
            CreateRequestsRequest(department=Department.TCDN, items=items[1:], from_report=True)
        )
    assert again.failed == [f"OC {b.oc_no} đã có yêu cầu {sent.created[1]} đang chờ Sales."]


def _plan(rows: list[list[object]]) -> RevenueFileRequest:
    return RevenueFileRequest(department=ReportDepartment.TCDN, month=11, year=2026, report_type=ReportType.PLAN,
                              file=xlsx([HEAD, *rows], "KH-T11.xlsx"))  # fmt: skip


def test_ac261_plan_versions_are_kept() -> None:
    """AC-261 (BR-203, UC-107)."""
    seed_master()
    _approved(_oc(51))
    with as_user(TCDN):
        first = SaveRevenuePlanService().handle(_plan([[_oc(51), "", 1000]]))
        second = SaveRevenuePlanService().handle(_plan([[_oc(51), "", 3000]]))
        actual = SaveRevenueReportService().handle(_file([[_oc(51), "", 2000]]))
    assert first.message.startswith("Đã lưu kế hoạch lần 1 – Nhuộm TCDN tháng 11/2026: 1 OC, ghép được 1")
    assert (second.label, second.plan_no, second.email_note) == ("Kế hoạch lần 2", 2, "")
    one = _get(report_type=ReportType.PLAN, plan_no=1)
    assert one.label == "Kế hoạch lần 1" and one.totals.meters == 1000
    assert _get().totals.meters == 2000 and actual.label == "Thực tế"
    assert [v.label for v in _get().versions] == ["Thực tế", "Kế hoạch lần 1", "Kế hoạch lần 2"]
    assert [m.month for m in _get().months] == [11]  # plans are not months of the actual report


def test_ac262_ac263_compare_two_versions() -> None:
    """AC-262, AC-263 (BR-204, UC-108, F-22)."""
    seed_master()
    x, y, z = _oc(61), _oc(62), _oc(63)
    with as_user(TCDN):
        SaveRevenuePlanService().handle(_plan([[x, "", 10000], [y, "", 5000]]))
        SaveRevenueReportService().handle(_file([[x, "", 9000], [z, "", 2000]]))
        result = CompareRevenueReportsService().handle(RevenueCompareRequest(**MONTH.model_dump()))
        out = ExportRevenueCompareService().handle(RevenueCompareRequest(**MONTH.model_dump(), a=result.a, b=result.b))
        with pytest.raises(AppError, match="Chọn 2 bản khác nhau để so sánh."):
            CompareRevenueReportsService().handle(RevenueCompareRequest(**MONTH.model_dump(), a="Thực tế",
                                                                        b="Thực tế"))  # fmt: skip
    assert (result.a, result.b) == ("Kế hoạch lần 1", "Thực tế")
    meters = result.totals[0]
    assert (meters.label, meters.a, meters.b, meters.diff) == ("Sản lượng", 15000, 11000, -4000)
    assert meters.pct is not None and round(meters.pct, 1) == D("-26.7")
    rows = {r.oc_no: r for r in result.rows}
    assert rows[y].note == "Chỉ có ở bản A" and rows[z].note == "Chỉ có ở bản B"
    assert rows[x].meters_pct == D(-10)
    assert load_workbook(BytesIO(out.content)).sheetnames == ["Tong hop", "Chi tiet OC"]
    assert out.filename == "SoSanh-BCDT-Nhuộm-TCDN-T11-2026.xlsx"


def test_ac262_price_change_between_versions() -> None:
    """AC-262 (BR-204 "Đổi đơn giá")."""
    business = RevenueReportBusiness()
    a = [RevenueLine(no=1, oc_no="X", meters=D(10), unit=UnitCosts(labor=D(100)), source="Phiếu A v1")]
    b = [RevenueLine(no=1, oc_no="x ", meters=D(10), unit=UnitCosts(labor=D(101)), source="Phiếu A v2")]
    same = [RevenueLine(no=1, oc_no="X", meters=D(10), unit=UnitCosts(labor=D("100.4")), source="Phiếu A v1")]
    assert business.compare_lines(a, b)[0].notes == ["Đổi đơn giá", "Đổi phiếu"]
    assert business.compare_lines(a, same)[0].notes == []


def test_ac264_one_version_only_and_old_reports_are_actual() -> None:
    """AC-264 (BR-203, BR-204)."""
    seed_master()
    with as_user(TCDN):
        SaveRevenueReportService().handle(_file([[_oc(71), "", 100]]))
        with pytest.raises(AppError, match="Tháng 11/2026 chỉ có 1 bản báo cáo, chưa có gì để so sánh."):
            CompareRevenueReportsService().handle(RevenueCompareRequest(**MONTH.model_dump()))
    report = _get()
    assert report.report_type == ReportType.ACTUAL and report.label == "Thực tế"
