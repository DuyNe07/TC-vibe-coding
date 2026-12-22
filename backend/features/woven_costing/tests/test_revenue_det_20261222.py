"""Extension 2026-12-22 (d) "báo cáo doanh thu ngành – đợt 2: Dệt HCM" (BR-212..BR-216): AC-276..AC-283."""

from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.exceptions import AppError
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.revenue_report_business import (
    NGC_SE_NO_PRICE,
    NO_JOB_PRICE,
    RevenueReportBusiness,
)
from backend.features.woven_costing.dto.revenue_dto import RevenueFileRequest, RevenueReportRequest
from backend.features.woven_costing.models.enums import DyePlant, ReportDepartment, SaleForm
from backend.features.woven_costing.models.revenue_report import RevenueLine, UnitCosts
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.export_revenue_report_service import ExportRevenueReportService
from backend.features.woven_costing.services.preview_revenue_report_service import PreviewRevenueReportService
from backend.features.woven_costing.services.save_revenue_report_service import SaveRevenueReportService
from backend.features.woven_costing.tests.helpers import seed_master, xlsx
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, _oc
from backend.features.woven_costing.tests.test_revenue_report_20261202 import WEAVER, _approved

D = Decimal
HEAD = ["OC", "Mặt hàng", "Sản lượng", "Loại hàng", "Quy trình", "Nhân công", "Khấu hao", "Điện", "Giá nhận GC"]
SE_ROW = ["", "GC se sợi OE10/2-200T/M", 7467.2, "NGC se", "SE", 6000, 2000, 2611.8, 11200]


def _request(rows: list[list[object]], department: ReportDepartment = ReportDepartment.WEAVING_HCM,
             head: list[str] = HEAD) -> RevenueFileRequest:  # fmt: skip
    return RevenueFileRequest(department=department, month=11, year=2026, file=xlsx([head, *rows], "SL-DET.xlsx"))


def _save(rows: list[list[object]], department: ReportDepartment = ReportDepartment.WEAVING_HCM):  # type: ignore[no-untyped-def]
    with as_weaver(department):
        return SaveRevenueReportService().handle(_request(rows, department))


def as_weaver(department: ReportDepartment):  # type: ignore[no-untyped-def]
    from backend.features.woven_costing.tests.helpers import as_user

    return as_user(WEAVER if department == ReportDepartment.WEAVING_HCM else TCDN)


def test_ac276_kind_of_goods_on_the_weaving_report() -> None:
    """AC-276 (BR-212): Gia công dệt -> "Hàng NGC", Mộc -> "Hàng CTY"."""
    seed_master()
    _approved(_oc(301), plant=DyePlant.HCM, sale_form=SaleForm.WEAVING_JOB)
    _approved(_oc(302), plant=DyePlant.HCM, sale_form=SaleForm.GREIGE)
    saved = _save([[_oc(301), "", 100], [_oc(302), "", 200]])
    job, company = saved.lines
    assert (job.kind, job.is_job) == ("Hàng NGC", True)
    assert (company.kind, company.is_job) == ("Hàng CTY", False)


def test_ac277_ngc_se_row_in_kg_with_price_received() -> None:
    """AC-277 (BR-213): no OC, kg, đ/kg, job goods; GP = kg x (price received - total)."""
    seed_master()
    saved = _save([SE_ROW])
    (se,) = saved.lines
    total = D("10611.8")
    assert (se.kind, se.unit_name, se.source, se.is_job, se.oc_no) == ("NGC se", "kg", "File ngành", True, "")
    assert se.unit.total == total and se.job_price == D(11200)
    assert se.amount.total == D("7467.2") * total
    assert se.gp == D("7467.2") * (D(11200) - total)
    assert saved.totals.job_revenue == se.amount.total and saved.totals.company_revenue == 0
    assert saved.totals.kg_volume == D("7467.2") and saved.totals.meters == 0


def test_ac278_ngc_se_errors_and_missing_prices() -> None:
    """AC-278 (BR-213)."""
    seed_master()
    with as_weaver(ReportDepartment.WEAVING_HCM), pytest.raises(AppError, match="Dòng 2: hàng NGC se cần ghi tên sợi"):
        PreviewRevenueReportService().handle(_request([["", "", 50, "NGC se", "", 1, 1, 1, 2]]))
    saved = _save([
        ["", "RAYON 30/1", 54.2, "ngc  SE", "", None, None, None, 30000],
        ["", "OE 20/1", 100, "NGC se", "", 5000, None, None, None],
    ])  # fmt: skip
    empty, no_price = saved.lines
    assert empty.source == "Chưa có đơn giá" and empty.note == NGC_SE_NO_PRICE and empty.ht_blocked
    assert empty.suggest_sales_username == ""
    assert no_price.note == NO_JOB_PRICE and no_price.gp == 0 and no_price.amount.total == D(500_000)


def test_ac279_dyeing_reports_skip_ngc_se_rows() -> None:
    """AC-279 (BR-213, regression BR-120): the same file on the Nhuộm TCDN report."""
    seed_master()
    _approved(_oc(311))
    saved = _save([[_oc(311), "", 300], SE_ROW], ReportDepartment.TCDN)
    assert [x.oc_no for x in saved.lines] == [_oc(311)]
    assert saved.lines[0].unit_name == "mét" and saved.totals.kg_volume == 0 and saved.totals.meters == 300


def test_ac280_volumes_split_by_unit() -> None:
    """AC-280 (BR-214): 2 rows in metres + 1 NGC se row in kg; NGC se rows come last; total revenue adds the GP."""
    seed_master()
    saved = _save([
        ["", "OE 10/1", 500, "NGC se", "", 1000, None, None, 1500],
        ["KDV20-SX-LO-1226-321.1", "", 1000, "", "", 1, 1, 1],
        ["KDV20-SX-LO-1226-322.1", "", 2000, "", "", 1, 1, 1],
    ])  # fmt: skip
    assert [x.unit_name for x in saved.lines] == ["mét", "mét", "kg"]
    t = saved.totals
    assert (t.meters, t.kg_volume) == (D(3000), D(500))
    assert t.job_gp == D(500) * D(500)
    assert t.grand_total == t.company_revenue + t.job_revenue + t.job_gp


def test_ac281_weaving_gaps_and_short_process() -> None:
    """AC-281 (BR-215): steps of the file compared like BR-126; empty process -> short process "(theo phiếu)"."""
    seed_master()
    sheet_id = _approved(_oc(331), plant=DyePlant.HCM, sale_form=SaleForm.GREIGE)
    _approved(_oc(332), plant=DyePlant.HCM, sale_form=SaleForm.GREIGE)
    stored = CostsheetRepository().get(sheet_id)
    assert stored is not None
    steps = DepartmentReviewBusiness.weaving_steps(stored)
    saved = _save([[_oc(331), "", 100, "", "Mắc - Dệt - Kiểm"], [_oc(332), "", 100, "", ""]])
    written, empty = saved.lines
    extra = [s for s in ("Se", "Hồ", "Cone", "Gia công") if s in steps]
    assert (f"Dư: {', '.join(extra)}" in written.gaps) == bool(extra)
    expected = RevenueReportBusiness.short_process(stored)
    assert empty.process == expected and expected.endswith(" (theo phiếu)")
    assert not any(g.startswith(("Thiếu:", "Dư:")) for g in empty.gaps)  # no step comparison without a file process


def test_ac281_short_process_wording(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-281 (BR-215): "Se - Mắc - Cone - Dệt - Kiểm" when the costsheet has Se and cone but no sizing."""
    seed_master()
    sheet_id = _approved(_oc(333), plant=DyePlant.HCM, sale_form=SaleForm.GREIGE)
    stored = CostsheetRepository().get(sheet_id)
    assert stored is not None
    monkeypatch.setattr(DepartmentReviewBusiness, "weaving_steps", staticmethod(lambda sheet: ["Se", "Cone"]))
    assert RevenueReportBusiness.short_process(stored) == "Se - Mắc - Cone - Dệt - Kiểm (theo phiếu)"
    monkeypatch.setattr(DepartmentReviewBusiness, "weaving_steps", staticmethod(lambda sheet: ["Hồ", "Gia công"]))
    assert RevenueReportBusiness.short_process(stored) == "Hồ - Dệt - Kiểm - Gia công (theo phiếu)"


def test_ac282_weaving_excel_layout() -> None:
    """AC-282 (BR-216)."""
    seed_master()
    _approved(_oc(341), plant=DyePlant.HCM, sale_form=SaleForm.GREIGE)
    _save([[_oc(341), "", 1000], SE_ROW])
    with as_weaver(ReportDepartment.WEAVING_HCM):
        file = ExportRevenueReportService().handle(
            RevenueReportRequest(department=ReportDepartment.WEAVING_HCM, month=11, year=2026)
        )
    book = load_workbook(BytesIO(file.content))
    details = book.worksheets[0]
    assert details["A1"].value == "BÁO CÁO DOANH THU NGÀNH DỆT HCM"
    heads = [details.cell(row=4, column=n).value for n in range(1, details.max_column + 1)]
    assert "ĐVT" in heads and "Giá nhận GC" in heads
    assert not {"Nhuộm?", "Nguyên liệu", "Cấp màu", "GC?"} & set(heads)
    gp_col = heads.index("Chênh lệch nhận gia công (GP amount)") + 1
    assert str(details.cell(row=7, column=gp_col).value).startswith("=(")  # the NGC se row (last)
    assert details.cell(row=7, column=heads.index("ĐVT") + 1).value == "kg"
    labels = [book["BCDT_SO"].cell(row=n, column=1).value for n in range(4, 8)]
    assert labels[:2] == ["Sản lượng dệt", "Sản lượng GC công đoạn"]


def test_ac283_dyeing_report_unchanged() -> None:
    """AC-283 (regression BR-199, BR-201, BR-214): Nhuộm TCDN keeps one volume, Nhuộm? / GC? and the old layout."""
    seed_master()
    _approved(_oc(351))
    saved = _save([[_oc(351), "", 300]], ReportDepartment.TCDN)
    assert saved.lines[0].unit_name == "mét" and saved.lines[0].dyed != ""
    with as_weaver(ReportDepartment.TCDN):
        file = ExportRevenueReportService().handle(RevenueReportRequest(department=ReportDepartment.TCDN, month=11,
                                                                        year=2026))  # fmt: skip
    book = load_workbook(BytesIO(file.content))
    sheet = book.worksheets[0]
    heads = [sheet.cell(row=4, column=n).value for n in range(1, sheet.max_column + 1)]
    assert "Nhuộm?" in heads and "GC?" in heads and "ĐVT" not in heads
    assert book["BCDT_SO"]["A4"].value == "Sản lượng"


def test_totals_and_compare_keep_ngc_se_apart() -> None:
    """BR-214 / BR-204: NGC se lines are compared by item (no OC); the kg volume has its own total row."""
    business = RevenueReportBusiness()
    se = business._amounts(RevenueLine(no=1, oc_no="", item_code="OE 10/1", kind="NGC se", unit_name="kg",
                                       meters=D(10), is_job=True, job_price=D(3), unit=UnitCosts(labor=D(2))))  # fmt: skip
    se2 = se.model_copy(update={"no": 2, "item_code": "OE 20/1"})
    rows = business.compare_lines([se, se2], [se])
    assert [r.item_code for r in rows] == ["OE 10/1", "OE 20/1"] and rows[1].notes == ["Chỉ có ở bản A"]
    a, b = business.totals([se, se2]), business.totals([se])
    assert any(r.label == "Sản lượng GC công đoạn (kg)" for r in business.compare_totals(a, b))
