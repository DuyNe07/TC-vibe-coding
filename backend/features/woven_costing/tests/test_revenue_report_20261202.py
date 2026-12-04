"""Extension 2026-12-02 "báo cáo doanh thu ngành" (UC-65..UC-68, BR-119..BR-124): AC-124..AC-130."""

from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.exceptions import AppError
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest
from backend.features.woven_costing.dto.dyeing_job_dto import CreateDyeingJobRequest, DyeingJobActionRequest
from backend.features.woven_costing.dto.revenue_dto import RevenueFileRequest, RevenueReportRequest
from backend.features.woven_costing.models.enums import DyePlant, ReportDepartment, ReportStatus, SaleForm
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.approve_dyeing_job_service import ApproveDyeingJobService
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.download_volume_template_service import DownloadVolumeTemplateService
from backend.features.woven_costing.services.export_revenue_report_service import ExportRevenueReportService
from backend.features.woven_costing.services.get_revenue_report_service import GetRevenueReportService
from backend.features.woven_costing.services.lock_revenue_report_service import LockRevenueReportService
from backend.features.woven_costing.services.preview_revenue_report_service import PreviewRevenueReportService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.save_revenue_report_service import SaveRevenueReportService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.tests.helpers import (
    LEAD_FS1,
    SALES_FS1,
    SO,
    TODAY,
    as_user,
    seed_master,
    user,
    xlsx,
)
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, _oc, _sheet
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed

D = Decimal
WEAVER = user("det1", "NGANH_DET_HCM")
HEAD = ["OC", "Mã hàng", "Sản lượng", "Loại hàng", "Nhân công", "CPQL", "GC ngoài"]


def _approved(oc: str, plant: DyePlant = DyePlant.TCDN, **changes) -> str:  # type: ignore[no-untyped-def]
    sheet = _sheet(oc, plant=plant)
    if changes:
        repo = CostsheetRepository()
        stored = repo.get(sheet.id)
        assert stored is not None
        repo.update(stored.model_copy(update=changes))
    with as_user(LEAD_FS1):
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=sheet.id))
    return sheet.id


def _file(rows: list[list[object]], head: list[str] = HEAD) -> RevenueFileRequest:
    return RevenueFileRequest(department=ReportDepartment.TCDN, month=11, year=2026,
                              file=xlsx([head, *rows], "SL-T11.xlsx"))  # fmt: skip


def test_ac124_lines_take_unit_costs_from_the_approved_costsheet_or_the_file() -> None:
    """AC-124 (UC-65, BR-120, BR-122)."""
    seed_master()
    sheet_id = _approved(_oc(51))
    stored = CostsheetRepository().get(sheet_id)
    assert stored is not None
    dyeing = next(r.items for r in stored.result.cost_items if r.stage == "Nhuộm")
    with as_user(TCDN):
        saved = SaveRevenueReportService().handle(_file([[_oc(51), "", 1000], ["SHT10-GC-EX-0926-8672.2", "SQ1", 531, "HT",
                                                                               None, 246, 12061]]))  # fmt: skip
    first, second = saved.lines
    assert first.source.startswith("Phiếu ")
    assert first.unit.labor == dyeing.labor and first.unit.chemical == dyeing.chemical
    assert first.amount.total == first.unit.total * 1000 and first.kind == "FS1"
    assert (second.source, second.kind) == ("File ngành", "HT")
    assert (second.unit.overhead, second.unit.outsourcing) == (246, 12061)
    assert saved.totals.total_revenue == first.amount.total + second.amount.total and saved.totals.meters == 1531
    assert saved.message.startswith("Đã lưu báo cáo doanh thu Nhuộm TCDN tháng 11/2026: 2 OC, ghép được 2, 0 OC")


def test_ac125_missing_price_and_bad_file() -> None:
    """AC-125 (BR-120)."""
    seed_master()
    with as_user(TCDN):
        checked = PreviewRevenueReportService().handle(_file([["KDV20-SX-LO-1226-77.1", "", 10]]))
        assert checked.lines[0].source == "Chưa có đơn giá" and not checked.lines[0].priced
        assert checked.lines[0].note == "Chưa có phiếu nào mang OC này" and checked.lines[0].amount.total == 0
        with pytest.raises(AppError, match="File sản lượng thiếu cột OC hoặc Sản lượng."):
            PreviewRevenueReportService().handle(_file([["X", 1]], ["OC", "Mã hàng"]))
        with pytest.raises(AppError, match="Dòng 2: sản lượng phải là số lớn hơn 0."):
            PreviewRevenueReportService().handle(_file([["X", "", "abc"]]))
        empty = GetRevenueReportService().handle(RevenueReportRequest(department=ReportDepartment.TCDN, month=11,
                                                                      year=2026))  # fmt: skip
    assert not empty.exists  # checking saves nothing


def test_ac126_kind_and_gp_of_received_jobs() -> None:
    """AC-126 (BR-121, BR-122): dyeing job line -> FS1-GC, GP from the price received; totals add up."""
    seed_master()
    with as_user(SALES_FS1):
        job = CreateDyeingJobService(today=TODAY).handle(CreateDyeingJobRequest(customer_name="Ichimura Sangyo"))
        SaveDyeingJobService().handle(_typed(job, oc_no=_oc(61)))
        SubmitDyeingJobService().handle(DyeingJobActionRequest(job_id=job.id))
    with as_user(LEAD_FS1):
        ApproveDyeingJobService().handle(DyeingJobActionRequest(job_id=job.id))
    _approved(_oc(62))
    with as_user(TCDN):
        saved = SaveRevenueReportService().handle(_file([[_oc(61), "", 100], [_oc(62), "", 200]]))
    job_line, sheet_line = saved.lines
    assert job_line.kind == "FS1-GC" and job_line.is_job and job_line.job_price == D("7905.403")
    assert job_line.gp == 100 * (D("7905.403") - job_line.unit.total)
    assert sheet_line.kind == "FS1" and not sheet_line.is_job
    t = saved.totals
    assert t.job_revenue == job_line.amount.total and t.company_revenue == sheet_line.amount.total
    assert t.job_gp == job_line.gp and t.total_revenue == t.job_revenue + t.company_revenue


def test_ac127_weaving_report_uses_twist_and_weaving_costs() -> None:
    """AC-127 (BR-120, Dệt HCM): Se + Dệt; a "Vải Nhuộm" costsheet is not in the weaving report."""
    seed_master()
    woven = _approved(_oc(71), plant=DyePlant.HCM)
    _approved(_oc(72), plant=DyePlant.HCM, sale_form=SaleForm.DYED)
    stored = CostsheetRepository().get(woven)
    assert stored is not None
    rows = {r.stage: r.items for r in stored.result.cost_items}
    request = RevenueFileRequest(department=ReportDepartment.WEAVING_HCM, month=11, year=2026,
                                 file=xlsx([HEAD, [_oc(71), "", 500], [_oc(72), "", 50]], "SL.xlsx"))  # fmt: skip
    with as_user(WEAVER):
        saved = SaveRevenueReportService().handle(request)
        assert saved.departments == [ReportDepartment.WEAVING_HCM]
    first, second = saved.lines
    assert first.unit.labor == rows["Se"].labor + rows["Dệt"].labor and first.kind == "Hàng CTY"
    assert second.source == "Chưa có đơn giá"


def test_ac128_usd_uses_the_rate_of_the_month() -> None:
    """AC-128 (BR-123): rate of 11/2026 seeded; 12/2026 has none."""
    seed_master()
    with as_user(TCDN):
        nov = GetRevenueReportService().handle(RevenueReportRequest(department=ReportDepartment.TCDN, month=11,
                                                                    year=2026))  # fmt: skip
        dec = GetRevenueReportService().handle(RevenueReportRequest(department=ReportDepartment.TCDN, month=12,
                                                                    year=2026))  # fmt: skip
    assert nov.exchange_rate == D(26000) and nov.message == ""
    assert dec.exchange_rate is None and dec.message == "Chưa có tỷ giá tháng 12/2026."


def test_ac129_locked_month_keeps_its_numbers_and_exports() -> None:
    """AC-129 (BR-124, UC-67, UC-68)."""
    seed_master()
    _approved(_oc(81))
    month = RevenueReportRequest(department=ReportDepartment.TCDN, month=11, year=2026)
    with as_user(TCDN):
        saved = SaveRevenueReportService().handle(_file([[_oc(81), "", 300]]))
        assert LockRevenueReportService().handle(month).message == (
            "Đã chốt báo cáo doanh thu Nhuộm TCDN tháng 11/2026."
        )
        with pytest.raises(AppError, match="Báo cáo tháng 11/2026 đã chốt, không tính lại được."):
            SaveRevenueReportService().handle(_file([[_oc(81), "", 999]]))
        again = GetRevenueReportService().handle(month)
        out = ExportRevenueReportService().handle(month)
    assert again.status == ReportStatus.LOCKED and again.totals.total_revenue == saved.totals.total_revenue
    assert [m.status for m in again.months] == [ReportStatus.LOCKED]
    workbook = load_workbook(BytesIO(out.content))
    assert workbook.sheetnames == ["Details_T11.26", "BCDT_SO"]
    summary = {row[0]: row[1] for row in workbook["BCDT_SO"].iter_rows(min_row=2, values_only=True)}
    assert summary["Tổng doanh thu"] == round(float(saved.totals.total_revenue))
    with as_user(TCDN):
        sample = DownloadVolumeTemplateService().handle(None)
    assert load_workbook(BytesIO(sample.content)).sheetnames == ["Sản lượng", "Hướng dẫn"]


def test_ac130_each_department_sees_only_its_report() -> None:
    """AC-130 (BR-119)."""
    seed_master()
    with as_user(TCDN):
        own = GetRevenueReportService().handle(RevenueReportRequest(month=11, year=2026))
        assert own.department == ReportDepartment.TCDN and own.departments == [ReportDepartment.TCDN]
        with pytest.raises(AppError, match="Bạn không có quyền xem báo cáo của ngành Dệt HCM."):
            GetRevenueReportService().handle(RevenueReportRequest(department=ReportDepartment.WEAVING_HCM, month=11,
                                                                  year=2026))  # fmt: skip
    with as_user(SO):
        assert len(GetRevenueReportService().handle(RevenueReportRequest(month=11, year=2026)).departments) == 3
    with as_user(SALES_FS1), pytest.raises(AppError):
        GetRevenueReportService().handle(RevenueReportRequest(month=11, year=2026))
