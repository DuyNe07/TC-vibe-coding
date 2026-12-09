"""Extension 2026-12-02: costsheet from the sales Excel costing file F-15 (UC-69..UC-71, BR-127..BR-131,
AC-134..AC-140)."""

from datetime import datetime
from decimal import Decimal
from io import BytesIO
from typing import Any

import pytest
from openpyxl import Workbook

from backend.core.base import UploadedFileDTO
from backend.features.woven_costing.dto.costsheet_import_dto import CostsheetFileRequest, CostsheetImportRequest
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Currency,
    DyePlant,
    PriceType,
    YarnDirection,
)
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.fabric_repository import FabricRepository
from backend.features.woven_costing.services.create_costsheet_from_excel_service import (
    CreateCostsheetFromExcelService,
)
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.get_costsheet_import_service import GetCostsheetImportService
from backend.features.woven_costing.services.preview_costsheet_import_service import PreviewCostsheetImportService
from backend.features.woven_costing.tests.helpers import (
    FABRIC,
    SALES_FS1,
    TODAY,
    as_user,
    create_request,
    make_fabric,
    seed_master,
)

D = Decimal
TITLE = "BẢNG TÍNH GIÁ ĐƠN HÀNG VẢI DỆT"
TCDN_LABELS = {"C86": "Nguyên liệu Nhuộm:", "E86": "Cấp màu:", "C91": "Ngoài QT tiêu chuẩn"}
HCM_LABELS = {"C88": "Nguyên liệu nhuộm", "H88": "Chọn loại khổ (Đơn/2/3)", "C92": "Công đoạn đặc biệt"}


def _cells(**changes: Any) -> dict[str, Any]:
    """A TCDN costing file of fabric FABRIC as sales fill it."""
    cells: dict[str, Any] = {
        "B1": TITLE, "B4": "Khách hàng", "E4": "ichimura sangyo", "H4": "Xuất Khẩu", "L4": "Sản Xuất",
        "D5": "PO-778", "F5": "ST-01", "H5": "Vải Thành Phẩm", "L6": datetime(2026, 11, 20), "D9": FABRIC,
        "D11": 10000, "D13": 26100,
        # yarns: names written without the spaces of the app; prices đ/kg (Excel formulas give floats)
        "B21": "WARP", "D21": "TC34/1 (65/35)", "E21": 78000.00000001, "F21": 0.6367, "K21": 0.02, "O21": 1, "P21": 1,
        "D22": "DTY 75D/36F/1 HIM", "E22": 52000, "F22": 0.0083, "O22": 1, "P22": 1,
        "B30": "WEFT", "D30": "DTY150D/48F/1SIM", "E30": 50000, "F30": 0.355, "O30": 0,
        # Se / cone of the file (only compared, BR-131)
        "G60": "Filament", "H60": "150D", "I60": 400, "J60": 33.3, "G73": "999D", "J73": 12,
        "G72": "Không", "G70": "",
        # parameters: S&A differs from the parameter set (0.1009)
        "L41": 15000, "L43": 5000, "H123": 0.09, "H129": 0.08,
        # dyeing TCDN
        "D86": "poly", "G86": "White",
        # price
        "F119": 65000, "J120": "Chi phí test vải", "K120": 300, "F124": 0,
        # results of the file (BR-130)
        "U8": "CP Sợi + Tiêu Hao", "U11": 40000, "V9": "CM Se", "V11": 0, "AD9": "CM Dệt", "AD11": 15000,
        "K84": 9000, "F120": 64000, "F122": 0.0153,
    }  # fmt: skip
    cells |= TCDN_LABELS
    cells |= changes
    return {k: v for k, v in cells.items() if v is not None}


def _file(cells: dict[str, Any], name: str = "EF-test.xlsm", sheet: str = "CostSheet") -> UploadedFileDTO:
    book = Workbook()
    ws = book.active
    ws.title = sheet
    for address, value in cells.items():
        ws[address] = value
    buffer = BytesIO()
    book.save(buffer)
    return UploadedFileDTO(filename=name, content=buffer.getvalue())


def _request(cells: dict[str, Any], **kw: Any) -> CostsheetFileRequest:
    return CostsheetFileRequest(file=_file(cells, **kw), price_type=PriceType.CIF)


def _preview(cells: dict[str, Any]) -> Any:
    with as_user(SALES_FS1):
        return PreviewCostsheetImportService(today=TODAY).handle(_request(cells))


# ---- AC-134, AC-140: read, decide like the app, compare, create --------------------------------------------------
def test_ac134_file_creates_a_draft_with_app_decisions_and_anomalies() -> None:
    seed_master()
    result = _preview(_cells())
    assert result.errors == [] and result.template == DyePlant.TCDN and result.can_create
    assert result.customer_name == "Ichimura Sangyo" and result.tcfno == FABRIC
    parts = ["Sợi + tiêu hao", "Se", "Dệt", "Nhuộm", "Giá vốn", "Giá bán", "GP %"]
    assert [r.part for r in result.compare_rows] == parts
    groups = {a.group for a in result.anomalies}
    assert {"Cone", "Tham số", "Tỷ giá"} <= groups  # AC-140
    sa = next(a for a in result.anomalies if a.group == "Tham số")
    assert sa.in_file == "9,00%" and sa.app_value == "10,09%"
    assert any(a.group == "Cone" and a.content == "Cone 999D" and a.app_value == "Không có" for a in result.anomalies)
    weft = next(a for a in result.anomalies if a.group == "Bảng Se" and "150D" in a.content)
    assert weft.in_file == "33,30 kg"
    assert CostsheetRepository().list_all() == []  # UC-69 saves nothing

    with as_user(SALES_FS1):
        made = CreateCostsheetFromExcelService(today=TODAY).handle(_request(_cells()))
    sheet = CostsheetRepository().get(made.costsheet_id)
    assert sheet is not None and sheet.status == CostsheetStatus.NHAP and sheet.version == 1
    assert made.message == f"Đã tạo costsheet {sheet.costsheet_no} (Nháp) từ file EF-test.xlsm."
    assert sheet.sales_username == "sales1" and sheet.dye_plant == DyePlant.TCDN and sheet.price_type == PriceType.CIF
    assert sheet.note == "PO: PO-778" and sheet.style == "ST-01" and sheet.order_meters == D(10000)
    warp1 = sheet.yarn_lines[0]
    assert warp1.price_currency == Currency.VND and warp1.price_input == D(78000) and warp1.waste_rate == D("0.02")
    assert not sheet.yarn_lines[2].is_sized  # weft: never Hồ (app decision)
    assert sheet.twist_lines and all(t.suggested for t in sheet.twist_lines)  # BR-86 by the app, not the file
    assert "999D" not in [c.count for c in sheet.weaving.cone_lines]  # BR-100 by the app
    assert {o.parameter: o.used_value for o in sheet.parameter_overrides}["sa_rate"] == D("0.09")
    assert sheet.tcdn_dyeing.dye_material == "Poly" and sheet.tcdn_dyeing.color_level == "White"
    assert sheet.price.sell_price_currency == Currency.VND and sheet.price.sell_price_input == D(65000)
    assert [(c.name, c.amount) for c in sheet.price.cogs_extra_lines] == [("Chi phí test vải", D(300))]
    assert sheet.result.calculated

    with as_user(SALES_FS1):
        view = GetCostsheetImportService().handle(CostsheetImportRequest(costsheet_id=sheet.id))
    assert view.found and view.file_name == "EF-test.xlsm" and len(view.compare_rows) == 7  # AC-138
    assert view.anomalies == made.anomalies


# ---- AC-135, AC-136: errors -> no costsheet -------------------------------------------------------------------------
def test_ac135_ac136_errors_block_the_costsheet() -> None:
    seed_master()
    # changed 2026-12-08 (BR-161, user choice 1a 2a): an empty or unknown customer is no error any more; sales choose
    # the customer on the screen, the costsheet cannot be created before (test_viec4_7_20261208)
    result = _preview(_cells(E4=None))
    assert result.errors == [] and result.customer_missing and not result.can_create
    result = _preview(_cells(E4="Khách lạ", D30="DTY 300D/96F/1"))
    assert not any("Khách lạ" in e for e in result.errors) and result.customer_missing
    assert f'Dòng sợi WEFT: mã vải {FABRIC} có sợi "DTY 150D/48F/1 SIM" nhưng file không có.' in result.errors
    assert any(e.startswith('Dòng sợi WEFT: file có "DTY 300D/96F/1" (dòng 30)') for e in result.errors)
    assert result.compare_rows == [] and result.anomalies == []
    result = _preview(_cells(E22=None, D11="nhiều", G86="Xanh"))
    assert 'Ô E22: sợi "DTY 75D/36F/1 HIM" chưa có giá.' in result.errors
    assert any(e.startswith('Ô D11: "nhiều" không phải số.') for e in result.errors)
    assert 'Ô G86: "Xanh" không có trong danh sách cấp màu.' in result.errors
    with as_user(SALES_FS1), pytest.raises(WovenFileError, match="Vui lòng chọn khách hàng trước khi tạo phiếu."):
        CreateCostsheetFromExcelService(today=TODAY).handle(_request(_cells(E4=None)))
    assert CostsheetRepository().list_all() == []


# ---- AC-137 and the HCM template (BR-127) -------------------------------------------------------------------------
def test_ac137_template_and_hcm_file() -> None:
    seed_master()
    # changed 2026-12-03 (BR-127 fix, user choice 4a): a sheet with another name is read when its title is the costing
    # title (test_costsheet_import_20261203), so the refused sheet here has no title either
    with as_user(SALES_FS1), pytest.raises(WovenFileError, match=r"không có sheet CostSheet"):
        PreviewCostsheetImportService(today=TODAY).handle(_request(_cells(B1=None), sheet="Sheet1"))
    with as_user(SALES_FS1), pytest.raises(WovenFileError, match="Không nhận ra file là mẫu HCM hay TCDN."):
        PreviewCostsheetImportService(today=TODAY).handle(_request(_cells(C86=None)))
    hcm = {k: v for k, v in _cells().items() if k not in TCDN_LABELS and k not in ("D86", "G86", "H123", "H129")}
    hcm |= HCM_LABELS | {"D88": "TC/CVC/TR thường", "F88": "Đậm", "J88": 2, "E91": 0.024, "F117": 65000,
                         "F119": None, "H121": 0.1009}  # fmt: skip
    hcm = {k: v for k, v in hcm.items() if v is not None}
    result = _preview(hcm)
    assert result.errors == [] and result.template == DyePlant.HCM
    assert not any(a.group == "Tham số" for a in result.anomalies)
    with as_user(SALES_FS1):
        made = CreateCostsheetFromExcelService(today=TODAY).handle(_request(hcm))
    sheet = CostsheetRepository().get(made.costsheet_id)
    assert sheet is not None and sheet.dye_plant == DyePlant.HCM
    dyeing = sheet.hcm_dyeing
    assert (dyeing.dye_material, dyeing.color_level, dyeing.width_type) == ("TC/CVC/TR thường", "Đậm", 2)
    assert sheet.hcm_dyeing.dye_loss_rate == D("0.024") and sheet.price.sell_price_input == D(65000)


# ---- AC-139: a costsheet made by hand has no comparison --------------------------------------------------------------
def test_ac139_costsheet_by_hand_has_no_excel_comparison() -> None:
    seed_master()
    with as_user(SALES_FS1):
        made = CreateCostsheetService(today=TODAY).handle(create_request())
        view = GetCostsheetImportService().handle(CostsheetImportRequest(costsheet_id=made.id))
    assert not view.found and view.compare_rows == []


# ---- fix 2026-12-02 after the DT T10 files: same yarn twice, yarn cost per good greige meter -------------------------
def test_same_yarn_name_twice_and_yarn_cost_basis() -> None:
    seed_master()
    fabric = make_fabric(code="EM00000001")
    extra = fabric.yarns[1].model_copy(
        update={"seq": 3, "yarn_name": "DTY75D/36F/1HIM 600T/M", "twist_tpm": "600T/M", "rate": D("0.5")}
    )
    FabricRepository().add(fabric.model_copy(update={"yarns": [*fabric.yarns, extra]}))
    cells = _cells(D9="EM00000001", D23="DTY75D/36F/1HIM", E23=61000, F23=0.005)
    with as_user(SALES_FS1):
        made = CreateCostsheetFromExcelService(today=TODAY).handle(_request(cells))
    sheet = CostsheetRepository().get(made.costsheet_id)
    assert sheet is not None
    warp = [line for line in sheet.yarn_lines if line.direction == YarnDirection.WARP]
    assert [line.price_input for line in warp] == [D(78000), D(52000), D(61000)]
    yarn = next(r for r in made.compare_rows if r.part == "Sợi + tiêu hao")
    r = sheet.result
    assert yarn.app == r.yarn_total / (r.greige_meters * (1 - r.greige_bc_rate))  # Excel U10: đ/m mộc đạt
