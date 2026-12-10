"""Extension 2026-12-10: several costsheet files F-15 in one upload (UC-103, UC-104, BR-183..BR-187, F-21,
AC-227..AC-234)."""

from datetime import date
from io import BytesIO
from typing import Any

import pytest
from openpyxl import Workbook, load_workbook

from backend.core.base import UploadedFileDTO
from backend.core.exceptions import BusinessRuleViolation
from backend.features.woven_costing.dto.costsheet_import_dto import (
    CostsheetBatchCheckResponse,
    CostsheetBatchCreateRequest,
    CostsheetBatchExportRequest,
    CostsheetBatchItemDTO,
    CostsheetFileRequest,
    CostsheetFilesRequest,
)
from backend.features.woven_costing.models.enums import BatchFileStatus, CostsheetStatus, PriceType
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.check_costsheet_files_service import CheckCostsheetFilesService
from backend.features.woven_costing.services.create_costsheets_from_files_service import (
    CreateCostsheetsFromFilesService,
)
from backend.features.woven_costing.services.export_costsheet_batch_service import ExportCostsheetBatchService
from backend.features.woven_costing.services.preview_costsheet_import_service import PreviewCostsheetImportService
from backend.features.woven_costing.tests.helpers import SALES_FS1, TODAY, as_user, seed_master
from backend.features.woven_costing.tests.test_costsheet_import_20261202 import _cells, _file


def _two_sheets(name: str = "two.xlsm") -> UploadedFileDTO:
    book = Workbook()
    book.remove(book.active)
    for title in ("TAIWAN", "THẾ KỶ"):
        ws = book.create_sheet(title)
        for address, value in _cells().items():
            ws[address] = value
    buffer = BytesIO()
    book.save(buffer)
    return UploadedFileDTO(filename=name, content=buffer.getvalue())


def _not_a_costing_file(name: str = "khac.xlsx") -> UploadedFileDTO:
    book = Workbook()
    book.active["A1"] = "Danh sách gì đó"
    buffer = BytesIO()
    book.save(buffer)
    return UploadedFileDTO(filename=name, content=buffer.getvalue())


def _check(*files: UploadedFileDTO) -> CostsheetBatchCheckResponse:
    with as_user(SALES_FS1):
        return CheckCostsheetFilesService(today=TODAY).handle(CostsheetFilesRequest(files=list(files)))


def _items(checked: CostsheetBatchCheckResponse, files: list[UploadedFileDTO], **changes: Any) -> list[Any]:
    """The table as sales leave it: ``changes`` = {row_no: {"create":..., "customer_name":..., "price_type":...}}."""
    items = []
    for row, file in zip(checked.rows, files, strict=True):
        change = changes.get(f"r{row.row_no}", {})
        request = CostsheetFileRequest(
            file=file, price_type=change.get("price_type", row.result.price_type or PriceType.FOB),
            customer_name=change.get("customer_name", ""), sheet_name=row.result.sheet_name,
        )  # fmt: skip
        items.append(CostsheetBatchItemDTO(row_no=row.row_no, create=change.get("create", row.ticked),
                                           request=request, reason=row.error_text or row.status.value))  # fmt: skip
    return items


def _create(items: list[Any]) -> Any:
    with as_user(SALES_FS1):
        return CreateCostsheetsFromFilesService(today=TODAY).handle(CostsheetBatchCreateRequest(items=items))


# ---- AC-227, AC-229: check every file alone, create the good ones ---------------------------------------------------
def test_ac227_ac229_three_files_two_created_one_error() -> None:
    seed_master()
    files = [_file(_cells(), "ok.xlsm"), _file(_cells(E4=None), "no-customer.xlsm"), _not_a_costing_file()]
    checked = _check(*files)
    assert [r.status for r in checked.rows] == [
        BatchFileStatus.READY, BatchFileStatus.NEED_CUSTOMER, BatchFileStatus.ERROR,
    ]  # fmt: skip
    assert [r.ticked for r in checked.rows] == [True, False, False]  # AC-229
    assert checked.rows[2].error_text.startswith("File không đúng mẫu tính giá vải dệt")
    assert checked.rows[0].sell is not None and checked.rows[0].gp is not None  # Giá bán / GP % App – Excel
    assert checked.message == "Đã kiểm tra 3 file: 1 sẵn sàng, 1 cần chọn, 1 lỗi."
    assert CostsheetRepository().list_all() == []  # UC-103 saves nothing

    made = _create(_items(checked, files, r2={"create": True, "customer_name": "Ichimura Sangyo"}))
    assert made.message == "Đã tạo 2 costsheet nháp từ 2 file." and made.created == 2 and made.failed == 0
    sheets = CostsheetRepository().list_all()
    assert len(sheets) == 2 and all(s.status == CostsheetStatus.NHAP and s.version == 1 for s in sheets)
    assert [r.created for r in made.rows] == [True, True, False]
    assert made.rows[2].reason.startswith("File không đúng mẫu tính giá vải dệt")


def test_ac229_a_failing_file_does_not_stop_the_others() -> None:
    seed_master()
    files = [_file(_cells(), "a.xlsm"), _file(_cells(E4=None), "b.xlsm")]
    checked = _check(*files)
    made = _create(_items(checked, files, r2={"create": True}))  # ticked without a customer
    assert [r.created for r in made.rows] == [True, False]
    assert made.rows[1].reason == "Vui lòng chọn khách hàng trước khi tạo phiếu."
    assert made.message == "Đã tạo 1 costsheet nháp từ 1 file. 1 file không tạo được: xem cột Lý do."


# ---- AC-228 (BR-183) ------------------------------------------------------------------------------------------------
def test_ac228_more_than_30_files_are_refused() -> None:
    seed_master()
    files = [UploadedFileDTO(filename=f"f{i}.xlsm", content=b"x") for i in range(31)]
    with pytest.raises(BusinessRuleViolation) as caught:
        _check(*files)
    assert caught.value.violations[0].message == (
        "Chọn tối đa 30 file mỗi lần (đang chọn 31 file). Bỏ bớt file rồi kiểm tra lại."
    )


# ---- AC-230 (BR-185) ------------------------------------------------------------------------------------------------
def test_ac230_price_type_from_the_freight_cell_and_changed_per_row() -> None:
    seed_master()
    files = [_file(_cells(), "fob.xlsm"), _file(_cells(F125=500), "cif.xlsm")]
    checked = _check(*files)
    assert [r.result.price_type for r in checked.rows] == [PriceType.FOB, PriceType.CIF]
    made = _create(_items(checked, files, r1={"price_type": PriceType.EXW}))
    types = {r.file_name: CostsheetRepository().get(r.costsheet_id).price_type for r in made.rows}
    assert types == {"fob.xlsm": PriceType.EXW, "cif.xlsm": PriceType.CIF}
    # one file (UC-69): the price type box is filled from the file the same way
    with as_user(SALES_FS1):
        one = PreviewCostsheetImportService(today=TODAY).handle(
            CostsheetFileRequest(file=files[1], price_type=PriceType.FOB, auto_price_type=True)
        )
    assert one.price_type == PriceType.CIF


# ---- AC-231 (BR-186) ------------------------------------------------------------------------------------------------
def test_ac231_files_that_already_made_a_costsheet_and_same_names() -> None:
    seed_master()
    first = [_file(_cells(), "EM2204.xlsm")]
    made = _create(_items(_check(*first), first))
    number = made.rows[0].costsheet_no
    again = [_file(_cells(), "EM2204.xlsm"), _file(_cells(), "EM2204.xlsm")]
    checked = _check(*again)
    day = f"{date.today():%d/%m/%Y}"  # the upload day (local clock), not the costing day
    assert checked.rows[0].note == f"File này đã tạo costsheet {number} ngày {day}."
    assert checked.rows[1].note.endswith("Trùng tên file với dòng 1.")
    assert [r.ticked for r in checked.rows] == [False, False]
    assert checked.rows[0].status == BatchFileStatus.READY
    remade = _create(_items(checked, again, r1={"create": True}))
    assert remade.created == 1 and len(CostsheetRepository().list_all()) == 2


def test_ac231_a_cancelled_costsheet_does_not_count() -> None:
    seed_master()
    first = [_file(_cells(), "X.xlsm")]
    made = _create(_items(_check(*first), first))
    repo = CostsheetRepository()
    sheet = repo.get(made.rows[0].costsheet_id)
    repo.update(sheet.model_copy(update={"status": CostsheetStatus.HUY}))
    assert _check(*first).rows[0].note == ""


# ---- AC-232 (F-21) --------------------------------------------------------------------------------------------------
def test_ac232_result_file() -> None:
    seed_master()
    files = [_file(_cells(), "ok.xlsm"), _not_a_costing_file()]
    made = _create(_items(_check(*files), files))
    with as_user(SALES_FS1):
        out = ExportCostsheetBatchService(today=TODAY).handle(CostsheetBatchExportRequest(rows=made.rows))
    ws = load_workbook(BytesIO(out.content)).active
    rows = list(ws.iter_rows(values_only=True))
    assert ws.title == "Ket qua"
    assert rows[0] == ("STT", "Tên file", "Mã vải", "Khách hàng", "Nhà máy", "Loại giá", "Kết quả", "Số costsheet",
                       "Lý do")  # fmt: skip
    assert rows[1][6] == "Đã tạo" and rows[1][7] == made.rows[0].costsheet_no
    assert rows[2][1] == "khac.xlsx" and rows[2][6] == "Không tạo" and rows[2][8].startswith("File không đúng mẫu")


# ---- AC-234 (BR-184, BR-127) ----------------------------------------------------------------------------------------
def test_ac234_file_with_two_costing_sheets_asks_for_the_sheet() -> None:
    seed_master()
    checked = _check(_two_sheets(), _file(_cells(), "ok.xlsm"))
    row = checked.rows[0]
    assert row.status == BatchFileStatus.NEED_SHEET and not row.ticked
    assert row.result.sheet_options == ["TAIWAN", "THẾ KỶ"]
    with as_user(SALES_FS1):  # the row is checked again alone with the chosen sheet
        again = CheckCostsheetFilesService(today=TODAY).handle(
            CostsheetFilesRequest(files=[_two_sheets()], sheet_names=["THẾ KỶ"])
        )
    assert again.rows[0].status == BatchFileStatus.READY and again.rows[0].result.sheet_name == "THẾ KỶ"


# ---- AC-233 (regression): one file still works as before -------------------------------------------------------------
def test_ac233_one_file_request_keeps_the_chosen_price_type() -> None:
    seed_master()
    with as_user(SALES_FS1):
        one = PreviewCostsheetImportService(today=TODAY).handle(
            CostsheetFileRequest(file=_file(_cells(F125=500)), price_type=PriceType.EXW)
        )
    assert one.price_type == PriceType.EXW and one.errors == []
