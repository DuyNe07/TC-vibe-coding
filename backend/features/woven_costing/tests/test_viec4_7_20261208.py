"""Extension 2026-12-08 (b) "việc 4–7": customer chosen on the import screen (BR-161), department box on the document
(BR-163, UC-100), dyeing job order from the NGC Excel file F-20 (BR-165..BR-168, UC-97..UC-99): AC-189..AC-199."""

from decimal import Decimal
from io import BytesIO
from typing import Any

import pytest
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from backend.core.base import UploadedFileDTO
from backend.core.exceptions import AppError
from backend.features.woven_costing.dto.costsheet_import_dto import CostsheetFileRequest
from backend.features.woven_costing.dto.department_dto import DocReviewRequest, ReviewDocType
from backend.features.woven_costing.dto.dyeing_job_import_dto import DyeingJobFileRequest, DyeingJobImportRequest
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.enums import CustomerTeam, PriceType
from backend.features.woven_costing.models.master import Customer
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.master_repository import CustomerRepository
from backend.features.woven_costing.services.create_costsheet_from_excel_service import (
    CreateCostsheetFromExcelService,
)
from backend.features.woven_costing.services.create_dyeing_job_from_excel_service import (
    CreateDyeingJobFromExcelService,
)
from backend.features.woven_costing.services.get_doc_pending_reviews_service import GetDocPendingReviewsService
from backend.features.woven_costing.services.get_dyeing_job_import_service import GetDyeingJobImportService
from backend.features.woven_costing.services.preview_costsheet_import_service import PreviewCostsheetImportService
from backend.features.woven_costing.services.preview_dyeing_job_import_service import PreviewDyeingJobImportService
from backend.features.woven_costing.tests.helpers import SALES_FS1, TODAY, as_user, seed_master
from backend.features.woven_costing.tests.test_costsheet_import_20261202 import _cells
from backend.features.woven_costing.tests.test_costsheet_import_20261203 import _book
from backend.features.woven_costing.tests.test_department_review_20261202 import HCM, TCDN, _review, _sheet

D = Decimal
TOLERANCE = D("0.01")
SONE_COST = D("4860.518358794666")  # AC-76: one S-ONE line of the NGC file (Output K)
STAGES = ["Chuẩn Bị", "CPB", "Singeing", "Enzyming", "L-Box", "Vắt khô", "Xếp vải", "Setting", "In Truyền Nhiệt",
          "Santa", "Bonding", "Coating", "Soaping", "Raising", "Brush", "Buffing", "Shearing", "Cire", "Tenter",
          "Curing", "Peach", "Heavy Cire", "Kiểm Trung Gian", "Mercerzing", "Suse 2", "Ageing room 2",
          "Kiểm Hàng-Đóng Gói"]  # fmt: skip
TITLE = "BẢNG NHẬP THÔNG TIN ĐƠN HÀNG GIA CÔNG NHUỘM - HOÀN TẤT"


def _stage(name: str, repeat: bool = False) -> str:
    """Column of a stage tick (R..AR) or of its repeat count (AS..BS) in the NGC template."""
    return get_column_letter(18 + STAGES.index(name) + (len(STAGES) if repeat else 0))


def _sone_row(row: int, oc: str, qty: int) -> dict[str, Any]:
    ticks = {f"{_stage(n)}{row}": True for n in ("Chuẩn Bị", "Cire", "Kiểm Trung Gian", "Kiểm Hàng-Đóng Gói")}
    return {f"C{row}": "DVDP-SAFM001-PA", f"E{row}": oc, f"G{row}": 245, f"H{row}": 167, f"I{row}": 0.01,
            f"J{row}": "Poly", f"P{row}": qty, f"Q{row}": 7905.403, f"{_stage('Coating')}{row}": 1861,
            f"BT{row}": "UPF50+", f"BU{row}": 868, **ticks}  # fmt: skip


def _ngc(rows: dict[str, Any], output: dict[str, Any] | None = None, **header: Any) -> UploadedFileDTO:
    book = Workbook()
    book.remove(book.active)
    sheet = book.create_sheet("Input")
    cells = {"B1": TITLE, "C3": "HĐ-01/2026", "C4": "S-ONE", "C5": "TCDN", "C6": 26000, "C7": "NHẬN GIA CÔNG"}
    for i, name in enumerate(STAGES):
        cells[f"{get_column_letter(18 + i)}10"] = name
        cells[f"{get_column_letter(18 + len(STAGES) + i)}10"] = f"{name}_2"
    for address, value in (cells | header | rows).items():
        sheet[address] = value
    out = book.create_sheet("Output")
    for address, value in (output or {}).items():
        out[address] = value
    buffer = BytesIO()
    book.save(buffer)
    return UploadedFileDTO(filename="NGC SONE 12-2026.xlsm", content=buffer.getvalue())


def _two_lines(**output: Any) -> UploadedFileDTO:
    second = _sone_row(12, "KDV20-GC-EX-0926-8644", 6707)
    second |= {f"{_stage('Coating', repeat=True)}12": 1, "CA12": 2000, "CB12": 500, "CG12": 100}
    return _ngc(_sone_row(11, "KDV20-GC-EX-0926-8643", 7404) | second,
                {"K10": 4860.52, "L10": 4860.52, "Q10": 0.38, "K11": 2600} | output)  # fmt: skip


def _seed() -> None:
    seed_master()
    CustomerRepository().add(Customer(customer_code="SONE", name="S-ONE", team=CustomerTeam.FS1))


def _preview(file: UploadedFileDTO, customer: str = "") -> Any:
    with as_user(SALES_FS1):
        return PreviewDyeingJobImportService(today=TODAY).handle(
            DyeingJobFileRequest(file=file, customer_name=customer)
        )


def _create(file: UploadedFileDTO, customer: str = "") -> Any:
    with as_user(SALES_FS1):
        return CreateDyeingJobFromExcelService(today=TODAY).handle(
            DyeingJobFileRequest(file=file, customer_name=customer)
        )


# ---- AC-189, AC-190 (BR-161) ----------------------------------------------------------------------------------------
def test_ac190_unknown_customer_is_chosen_on_the_screen() -> None:
    seed_master()
    file = _book({"CostSheet": _cells(E4="ABC Co")})
    with as_user(SALES_FS1):
        asked = PreviewCostsheetImportService(today=TODAY).handle(CostsheetFileRequest(file=file))
        assert (
            asked.errors == [] and asked.customer_missing and not asked.can_create and asked.file_customer == "ABC Co"
        )
        request = CostsheetFileRequest(file=file, price_type=PriceType.FOB, customer_name="Ichimura Sangyo")
        chosen = PreviewCostsheetImportService(today=TODAY).handle(request)
        assert chosen.can_create and chosen.customer_name == "Ichimura Sangyo"
        note = next(a for a in chosen.anomalies if a.group == "Khách hàng")
        assert (note.content, note.in_file, note.app_value) == (
            "Tên khách hàng trong file chưa có trong danh mục", "ABC Co", "Ichimura Sangyo")  # fmt: skip
        created = CreateCostsheetFromExcelService(today=TODAY).handle(request)
    assert created.costsheet_no and created.customer_name == "Ichimura Sangyo"


# ---- AC-193, AC-194 (BR-163, UC-100) --------------------------------------------------------------------------------
def test_ac193_ac194_department_box_only_for_the_waiting_department() -> None:
    seed_master()
    sheet = _sheet()
    request = DocReviewRequest(doc_type=ReviewDocType.COSTSHEET, doc_id=sheet.id)
    with as_user(TCDN):
        items = GetDocPendingReviewsService().handle(request).items
    assert [(i.department.value, i.doc_no) for i in items] == [("Nhuộm TCDN", sheet.costsheet_no)]
    for who in (SALES_FS1, HCM):
        with as_user(who):
            assert GetDocPendingReviewsService().handle(request).items == []
    _review(TCDN, sheet.id)
    with as_user(TCDN):
        assert GetDocPendingReviewsService().handle(request).items == []


# ---- AC-196 (BR-165) ------------------------------------------------------------------------------------------------
def test_ac196_template_plant_and_empty_file() -> None:
    _seed()
    with pytest.raises(WovenFileError, match="không đúng mẫu phiếu gia công nhuộm"):
        _preview(_book({"CostSheet": _cells()}))
    with pytest.raises(WovenFileError, match="đơn vị HCM, app chưa nhận mẫu này"):
        _preview(_ngc(_sone_row(11, "OC1", 100), C5="HCM"))
    with pytest.raises(WovenFileError, match=r"File chưa có dòng mã hàng nào \(dòng 11–25, cột Mã vải\)\."):
        _preview(_ngc({}))


# ---- AC-197 (BR-166, UC-97, UC-98) ----------------------------------------------------------------------------------
def test_ac197_two_lines_checked_then_created() -> None:
    _seed()
    file = _two_lines()
    preview = _preview(file)
    assert preview.errors == [] and preview.can_create and preview.customer_name == "S-ONE"
    assert [(r.line_no, r.oc_no, r.quantity_m, r.quoted) for r in preview.lines] == [
        (1, "KDV20-GC-EX-0926-8643", D(7404), False), (2, "KDV20-GC-EX-0926-8644", D(6707), True)]  # fmt: skip
    assert preview.lines[0].stages == "Chuẩn Bị, Coating, Cire, Kiểm Trung Gian, Kiểm Hàng-Đóng Gói"
    assert preview.job_id == "" and preview.contract_no == "HĐ-01/2026"
    created = _create(file)
    assert created.message == f"Đã tạo phiếu gia công {created.job_no} (Nháp) từ file NGC SONE 12-2026.xlsm."
    job = DyeingJobRepository().get(created.job_id)
    assert job is not None and job.status.value == "Nháp" and job.customer_name == "S-ONE"
    assert job.contract_no == "HĐ-01/2026" and job.costing_date == TODAY and job.sales_username == "sales1"
    assert [ln.oc_no for ln in job.lines] == ["KDV20-GC-EX-0926-8643", "KDV20-GC-EX-0926-8644"]
    first, second = job.lines
    coating = next(s for s in first.tcdn_dyeing.extra_stages if s.name == "Coating")
    assert coating.chemical_price == D(1861) and first.tcdn_dyeing.special_features[0].amount == D(868)
    assert next(s for s in second.tcdn_dyeing.extra_stages if s.name == "Coating").repeat_count == 1
    assert second.quoted_items.chemical == D(2000) and second.quoted_items.overhead == D(100)
    assert abs(job.result.lines[0].cost_per_m - SONE_COST) <= TOLERANCE  # same as the job order typed by hand
    assert job.result.lines[1].quoted


# ---- AC-198 (BR-167) ------------------------------------------------------------------------------------------------
def test_ac198_every_error_names_its_cell() -> None:
    _seed()
    rows = _sone_row(11, "OC1", 100) | {
        "J11": "Xyz",
        f"{_stage('Coating', repeat=True)}11": 12,
        "I11": 1.2,
        "G11": None,
    }
    result = _preview(_ngc(rows))
    assert not result.can_create
    assert 'Ô J11: "Xyz" không có trong danh sách nguyên liệu nhuộm.' in result.errors
    assert f"Ô {_stage('Coating', repeat=True)}11: số lần xử lý thêm phải từ 0 đến 9." in result.errors
    assert "Ô I11: độ co phải từ 0 đến dưới 100%." in result.errors
    assert "Ô G11 (dòng 1): vui lòng nhập g/m." in result.errors
    with pytest.raises(AppError, match="File chưa tạo được phiếu"):
        _create(_ngc(rows))


# ---- AC-199 (BR-168, UC-99) + BR-161 for the NGC file ---------------------------------------------------------------
def test_ac199_compare_with_the_file_is_kept() -> None:
    _seed()
    file = _two_lines(K10=float(SONE_COST / D("1.03")))
    preview = _preview(file)
    first = preview.compare_rows[0]
    assert first.flagged and abs(first.difference_pct - D(3)) <= D("0.01")
    assert first.gp_pct_excel == D("0.38") and first.finished_excel == D("4860.52")
    created = _create(file)
    with as_user(SALES_FS1):
        view = GetDyeingJobImportService().handle(DyeingJobImportRequest(job_id=created.job_id))
    assert view.found and view.file_name == "NGC SONE 12-2026.xlsm" and view.uploaded_by_name == "Sales1"
    assert view.job_form == "NHẬN GIA CÔNG" and view.compare_rows[0].flagged and len(view.compare_rows) == 2


def test_ac197_unknown_customer_of_the_ngc_file() -> None:
    _seed()
    file = _ngc(_sone_row(11, "OC1", 100), C4="Khách lạ")
    asked = _preview(file)
    assert asked.errors == [] and asked.customer_missing and not asked.can_create
    with pytest.raises(AppError, match="Vui lòng chọn khách hàng trước khi tạo phiếu."):
        _create(file)
    created = _create(file, "S-ONE")
    assert created.job_no.startswith("GC-SONE-2026-")
    assert any(a.in_file == "Khách lạ" and a.app_value == "S-ONE" for a in created.anomalies)
