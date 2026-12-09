"""Fix 2026-12-03 after the DT T10 files (user choices 1a-5a): Se lines like the sales files (carbon twisted with its
main yarn, ply of spun yarns), short customer names, costing sheet found by its title, old / dyeing-job templates
(BR-86, BR-127, BR-129 changed; AC-141..AC-145)."""

from decimal import Decimal
from io import BytesIO
from typing import Any

import pytest
from openpyxl import Workbook

from backend.core.base import UploadedFileDTO
from backend.features.woven_costing.business.costsheet_import_business import CostsheetImportBusiness
from backend.features.woven_costing.business.hint_business import HintBusiness
from backend.features.woven_costing.dto.costsheet_import_dto import CostsheetFileRequest
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.costsheet_input import YarnLine
from backend.features.woven_costing.models.enums import CustomerTeam, DyePlant, PriceType, YarnDirection
from backend.features.woven_costing.models.master import Customer
from backend.features.woven_costing.repositories.master_repository import CustomerRepository
from backend.features.woven_costing.services.preview_costsheet_import_service import PreviewCostsheetImportService
from backend.features.woven_costing.tests.helpers import SALES_FS1, TODAY, as_user, seed_master
from backend.features.woven_costing.tests.test_costsheet_import_20261202 import _cells

D = Decimal
W = YarnDirection.WARP


def _yarn(seq: int, name: str, spec: str, estimate: str, twisted: bool = True) -> tuple[YarnLine, Decimal]:
    line = YarnLine(direction=W, seq=seq, yarn_name=name, source_yarn_name=spec, ratio=D("0.1"), is_twisted=twisted)
    return line, D(estimate)


def _se(yarns: list[tuple[YarnLine, Decimal]]) -> list[tuple[str, str, int | None, Decimal]]:
    lines = HintBusiness().suggest_twist_lines([y for y, _ in yarns], {(W.value, y.seq): kg for y, kg in yarns})
    return [(t.direction, t.count, t.twist, t.quantity_kg) for t in lines]


# ---- AC-141 (BR-86 changed, 1a + 2a) ---------------------------------------------------------------------------------
def test_ac141_carbon_joins_its_main_yarn_and_spun_ply_comes_from_the_fabric_yarn() -> None:
    yarns = [
        _yarn(1, "TC 45/1 (65/35)", "TC 45/2 (65/35) - 800T/M", "466"),
        _yarn(2, "TC 45/2 (65/35)", "TC 45/2 (65/35) - 800T/M", "466"),
        _yarn(3, "WHITE CACBON 20D/3F/1", "WHITE C 20D/3F/1 - 400T/M", "11"),
        _yarn(4, "DTY 75D/36F/1 HIM", "DTY 75D/36F/1 - 400T/M HIM", "44"),
        _yarn(5, "DTY 150D/48F/1 HIM", "DTY 150D/48F/1 - 400T/M HIM", "6000"),
        _yarn(6, "VFY 120D/48F/1", "VFY 120D/48F/2 - 600T/M", "12"),
    ]
    # 45/1 + 45/2 -> one "45/2" line; carbon 20D twisted with 75D (44 x 40 / 75 nearer 11 than 6000 x 40 / 150);
    # a filament keeps the count of its own name
    assert _se(yarns) == [
        ("Dọc", "45/2", 800, D(932)),
        ("Dọc", "75D + CB", 400, D(55)),
        ("Dọc", "150D", 400, D(6000)),
        ("Dọc", "120D", 600, D(12)),
    ]


def test_ac141_carbon_without_a_main_yarn_of_its_twist_stays_alone() -> None:
    yarns = [
        _yarn(1, "WHITE CACBON 20D/3F/1", "WHITE C 20D/3F/1 - 400T/M", "11"),
        _yarn(2, "TR 60/1 (65/35) COMPACT", "TR 60/2 (65/35) COMPACT - 800T/M", "15928"),
        _yarn(3, "DTY 75D/36F/1 HIM", "DTY 75D/36F/1 - 400T/M HIM", "44", twisted=False),
    ]
    assert _se(yarns) == [("Dọc", "20D + CB", 400, D(11)), ("Dọc", "60/2", 800, D(15928))]


# ---- AC-142 (BR-129 changed, 3a) ------------------------------------------------------------------------------------
def _book(sheets: dict[str, dict[str, Any]], name: str = "EF-test.xlsm") -> UploadedFileDTO:
    book = Workbook()
    book.remove(book.active)
    for title, cells in sheets.items():
        ws = book.create_sheet(title)
        for address, value in cells.items():
            ws[address] = value
    buffer = BytesIO()
    book.save(buffer)
    return UploadedFileDTO(filename=name, content=buffer.getvalue())


def _preview(file: UploadedFileDTO, sheet_name: str = "") -> Any:
    request = CostsheetFileRequest(file=file, price_type=PriceType.FOB, sheet_name=sheet_name)
    with as_user(SALES_FS1):
        return PreviewCostsheetImportService(today=TODAY).handle(request)


def test_ac142_short_customer_name_taken_from_the_list() -> None:
    seed_master()
    for code, name in (("SHIK", "SHIKIBO GROUP"), ("SUN1", "SUNWELL CO., LTD"), ("SUN2", "SUNWELL TEXTILE"),
                       ("GIAH", "CÔNG TY TNHH THƯƠNG MẠI GIA HÒA.")):  # fmt: skip
        CustomerRepository().add(Customer(customer_code=code, name=name, team=CustomerTeam.FS1))
    result = _preview(_book({"CostSheet": _cells(E4="Shikibo")}))
    assert result.errors == [] and result.customer_name == "SHIKIBO GROUP"
    note = result.anomalies[0]
    assert (note.group, note.in_file, note.app_value) == ("Khách hàng", "Shikibo", "SHIKIBO GROUP")
    result = _preview(_book({"CostSheet": _cells(E4="Sunwell")}))
    # changed 2026-12-08 (BR-161): several names -> no error, sales choose the customer on the screen
    assert result.errors == [] and result.customer_missing and not result.can_create
    # same name (case only) -> no anomaly, like before; accents written another way still match
    result = _preview(_book({"CostSheet": _cells(E4="ICHIMURA SANGYO")}))
    assert result.customer_name == "Ichimura Sangyo" and not any(a.group == "Khách hàng" for a in result.anomalies)
    business = CostsheetImportBusiness()
    assert business.customer("Gia Hoà", ["CÔNG TY TNHH THƯƠNG MẠI GIA HÒA."]) == "CÔNG TY TNHH THƯƠNG MẠI GIA HÒA."


# ---- AC-143 (BR-127 changed, 4a) ------------------------------------------------------------------------------------
def test_ac143_costing_sheet_found_by_title_and_chosen_when_several() -> None:
    seed_master()
    one = _preview(_book({"Danh mục": {"A1": "Bảng màu"}, "TAIWAN": _cells()}))
    assert one.errors == [] and one.template == DyePlant.TCDN and one.sheet_name == "TAIWAN"
    two = _book({"TAIWAN": _cells(), "THẾ KỶ": _cells(D11=20000)})
    asked = _preview(two)
    assert asked.sheet_options == ["TAIWAN", "THẾ KỶ"] and not asked.can_create and asked.template is None
    assert asked.errors == ["File có 2 trang tính giá: TAIWAN, THẾ KỶ. Chọn trang cần tải rồi bấm Kiểm tra file."]
    chosen = _preview(two, "THẾ KỶ")
    assert chosen.errors == [] and chosen.sheet_name == "THẾ KỶ" and chosen.order_meters == D(20000)
    assert chosen.sheet_options == ["TAIWAN", "THẾ KỶ"]


# ---- AC-144, AC-145 (BR-127 changed, 5a) ----------------------------------------------------------------------------
def test_ac144_ac145_dyeing_job_and_old_templates_are_named() -> None:
    seed_master()
    job = _book({"Input": {"B1": "BẢNG NHẬP THÔNG TIN ĐƠN HÀNG GIA CÔNG NHUỘM - HOÀN TẤT"}, "Output": {}})
    with pytest.raises(WovenFileError, match="mẫu tính giá gia công nhuộm"):
        _preview(job)
    with pytest.raises(WovenFileError, match=r"mẫu tính giá cũ \(cập nhật 28/09/2023\)"):
        _preview(_book({"CostSheet": _cells(B3="CẬP NHẬT: 28/09/2023")}))
    new = _preview(_book({"CostSheet": _cells(B3="CẬP NHẬT: 28/04/2026")}))
    assert new.errors == [] and new.can_create
