"""Extension 2026-12-30 (c): a sales file with mistakes still makes a draft (BR-242..BR-245, UC-119)."""

from decimal import Decimal
from io import BytesIO
from typing import Any

import pytest
from openpyxl import load_workbook

from backend.core.exceptions import AppError
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, CostsheetResponse
from backend.features.woven_costing.dto.costsheet_import_dto import (
    CostsheetBatchCreateRequest,
    CostsheetBatchExportRequest,
    CostsheetBatchItemDTO,
    CostsheetFileRequest,
    CostsheetFilesRequest,
    HeaderChoiceDTO,
)
from backend.features.woven_costing.dto.list_dto import ListCostsheetsRequest
from backend.features.woven_costing.dto.standard_dto import (
    ResolveAdjustmentRequest,
    SaveStandardSourcesRequest,
    SaveYarnNamesRequest,
    StandardPickDTO,
    YarnNameInputDTO,
)
from backend.features.woven_costing.models.enums import (
    AdjustAction,
    AdjustKind,
    BatchFileStatus,
    CostsheetStatus,
    Currency,
    FabricSource,
    PriceType,
    SaleForm,
    YarnDirection,
)
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.fabric_repository import FabricRepository
from backend.features.woven_costing.services.check_costsheet_files_service import CheckCostsheetFilesService
from backend.features.woven_costing.services.copy_costsheet_service import CopyCostsheetService
from backend.features.woven_costing.services.create_costsheet_from_excel_service import CreateCostsheetFromExcelService
from backend.features.woven_costing.services.create_costsheets_from_files_service import (
    CreateCostsheetsFromFilesService,
)
from backend.features.woven_costing.services.export_costsheet_batch_service import ExportCostsheetBatchService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.list_costsheets_service import ListCostsheetsService
from backend.features.woven_costing.services.preview_costsheet_import_service import PreviewCostsheetImportService
from backend.features.woven_costing.services.resolve_adjustment_service import ResolveAdjustmentService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_standard_sources_service import SaveStandardSourcesService
from backend.features.woven_costing.services.save_yarn_names_service import SaveYarnNamesService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.tests.helpers import (
    FABRIC,
    SALES_FS1,
    SALES_FS2,
    SO,
    TODAY,
    as_user,
    full_input,
    make_fabric,
    seed_master,
)
from backend.features.woven_costing.tests.test_costsheet_import_20261202 import _cells, _file
from backend.features.woven_costing.tests.test_fabric_source_20261230 import NEW_WEFT, PEACE, WFX, _seed

D = Decimal
K = AdjustKind
WEFT_OF_CODE = "DTY 150D/48F/1 SIM"
NEW_CODE = "ES35150126"


def _req(name: str = "a.xlsm", choice: HeaderChoiceDTO | None = None, **cells: Any) -> CostsheetFileRequest:
    return CostsheetFileRequest(file=_file(_cells(**cells), name), price_type=PriceType.CIF, as_draft=True,
                                choice=choice or HeaderChoiceDTO())  # fmt: skip


def _check(request: CostsheetFileRequest) -> Any:
    with as_user(SALES_FS1):
        return PreviewCostsheetImportService(today=TODAY).handle(request)


def _make(request: CostsheetFileRequest) -> CostsheetResponse:
    with as_user(SALES_FS1):
        made = CreateCostsheetFromExcelService(today=TODAY).handle(request)
    return _open(made.costsheet_id)


def _open(costsheet_id: str) -> CostsheetResponse:
    from backend.features.woven_costing.dto.costsheet_dto import GetCostsheetRequest

    with as_user(SALES_FS1):
        return GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=costsheet_id))


def _do(sheet: CostsheetResponse, kind: AdjustKind, action: AdjustAction, who: Any = SALES_FS1, **kw: Any) -> Any:
    item = next(i for i in sheet.adjustments if i.kind == kind)
    with as_user(who):
        return ResolveAdjustmentService(today=TODAY).handle(
            ResolveAdjustmentRequest(costsheet_id=sheet.id, item_id=item.id, action=action, data_stamp=sheet.data_stamp,
                                     **kw)
        )  # fmt: skip


def _submit(sheet: CostsheetResponse) -> CostsheetResponse:
    with as_user(SALES_FS1):
        return SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=sheet.id))


def _kinds(result: Any) -> list[AdjustKind]:
    return sorted(i.kind for i in result.adjustments)


# ---- AC-342: a yarn of the file is not the yarn of the code ----------------------------------------------------------
def test_ac342_the_rest_of_the_file_is_kept() -> None:
    seed_master()
    checked = _check(_req(D30="COTTON 20/1"))
    assert checked.errors == [] and checked.can_create and _kinds(checked) == sorted([K.FILE_YARN, K.MISSING_YARN])
    sheet = _make(_req(D30="COTTON 20/1"))
    stray = next(i for i in sheet.adjustments if i.kind == K.FILE_YARN)
    assert (stray.cell, stray.in_file, stray.price, stray.direction) == ("D30", "COTTON 20/1", 50000, "WEFT")
    lines = {y.yarn_name: y.price_input for y in sheet.yarn_lines}
    assert lines == {"TC 34/1 (65/35)": 78000, "DTY75D/36F/1HIM": 52000, WEFT_OF_CODE: None}
    assert sheet.input.price.sell_price_input == 65000 and sheet.input.order_meters == 10000
    assert sheet.status == CostsheetStatus.NHAP and sheet.input.tcdn_dyeing.color_level


def test_ac344_use_the_price_then_send() -> None:
    seed_master()
    sheet = _make(_req(D30="COTTON 20/1", K30=0.03, N30=0.05))
    with pytest.raises(AppError, match="Còn 2 mục cần điều chỉnh"):
        _submit(sheet)
    sheet = _open(sheet.id)  # a refused "Gửi duyệt" saves the costsheet: a new version of the data
    with pytest.raises(AppError, match="cùng hướng"):
        _do(sheet, K.FILE_YARN, AdjustAction.USE, line_seq=2)  # the weft has one line only
    with pytest.raises(AppError, match="nhập giá"):
        _do(sheet, K.MISSING_YARN, AdjustAction.DONE)
    with pytest.raises(AppError):  # another team
        _do(sheet, K.FILE_YARN, AdjustAction.USE, who=SALES_FS2, line_seq=1)
    done = _do(_open(sheet.id), K.FILE_YARN, AdjustAction.USE, line_seq=1)
    weft = next(y for y in done.yarn_lines if y.direction == YarnDirection.WEFT)
    assert (weft.price_input, weft.price_currency) == (50000, Currency.VND)
    assert (weft.waste_rate, weft.tax_rate) == (D("0.03"), D("0.05"))
    assert done.adjustments == [] and "COTTON 20/1" in done.history[-1].comment + done.history[0].comment
    with as_user(SALES_FS1):
        ready = SaveDraftService(today=TODAY).handle(full_input(done, price_type=PriceType.FOB))
    assert _submit(ready).status in (CostsheetStatus.CHO_DUYET, CostsheetStatus.DA_DUYET)


def test_ac344_left_out_yarn_is_never_counted_and_a_typed_price_closes_the_other() -> None:
    seed_master()
    sheet = _make(_req(D30="COTTON 20/1"))
    before = sheet.result.cogs_vnd
    dropped = _do(sheet, K.FILE_YARN, AdjustAction.DONE)
    assert dropped.result.cogs_vnd == before and _kinds(dropped) == [K.MISSING_YARN]
    with as_user(SALES_FS1):
        typed = SaveDraftService(today=TODAY).handle(full_input(dropped))
    assert typed.adjustments == []


def test_ac344_cells_typed_and_not_saved_are_kept() -> None:
    seed_master()
    sheet = _make(_req(D30="COTTON 20/1"))
    typed = full_input(sheet, order_meters=D(12000))
    done = _do(sheet, K.FILE_YARN, AdjustAction.DONE, input=typed)
    assert done.input.order_meters == 12000 and done.adjustments == []


def test_ac344_a_copy_keeps_what_is_open() -> None:
    seed_master()
    sheet = _make(_req(D30="COTTON 20/1"))
    with as_user(SALES_FS1):
        copy = CopyCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=sheet.id))
    assert _kinds(copy) == _kinds(sheet)


# ---- AC-343: the other mistakes --------------------------------------------------------------------------------------
def test_ac343_lists_cells_and_missing_prices() -> None:
    seed_master()
    request = _req(G86="Xanh", K120="ba trăm", E22="chưa hỏi", N21=1.5, L6="hôm nay")
    checked = _check(request)
    found = {(i.kind, i.cell): i.in_file for i in checked.adjustments}
    assert checked.errors == [] and found == {
        (K.NOT_IN_LIST, "G86"): "Xanh", (K.BAD_CELL, "K120"): "ba trăm", (K.NO_PRICE, "E22"): "chưa hỏi",
        (K.BAD_CELL, "N21"): "150,00%", (K.BAD_CELL, "L6"): "hôm nay",
    }  # fmt: skip
    sheet = _make(request)
    assert sheet.input.tcdn_dyeing.color_level == "" and sheet.input.costing_date == TODAY
    typed = sheet.input.tcdn_dyeing.model_copy(update={"color_level": "White"})
    with as_user(SALES_FS1):
        chosen = SaveDraftService(today=TODAY).handle(full_input(sheet, tcdn_dyeing=typed))
    assert _kinds(chosen) == [K.BAD_CELL] * 3  # the colour and the price answered themselves
    for _ in range(3):
        chosen = _do(chosen, K.BAD_CELL, AdjustAction.DONE)
    assert chosen.adjustments == []


def test_ac343_header_is_chosen_on_the_box_and_some_files_stay_refused() -> None:
    seed_master()
    empty = _req(H4=None, D11="nhiều", L4="Lạ")
    asked = _check(empty)
    assert asked.needs == ["market", "order_type", "order_meters"] and not asked.can_create and asked.errors == []
    with as_user(SALES_FS1), pytest.raises(AppError, match="thị trường, loại đơn hàng, số lượng"):
        CreateCostsheetFromExcelService(today=TODAY).handle(empty)
    choice = HeaderChoiceDTO(market="Xuất Khẩu", order_type="Sản Xuất", order_meters=D(5000))
    sheet = _make(empty.model_copy(update={"choice": choice}))
    assert sheet.input.order_meters == 5000 and sheet.input.market == "Xuất Khẩu"
    assert _check(_req(D9=None)).errors and _check(_req(D9="SAI MÃ")).errors  # no usable fabric code
    from datetime import datetime

    assert any("tỷ giá" in e.lower() for e in _check(_req(L6=datetime(2026, 3, 1))).errors)
    with pytest.raises(AppError):
        _check(_req(B1="Bảng khác"))


# ---- AC-347, AC-348: weaving jobs ------------------------------------------------------------------------------------
def _job(**cells: Any) -> dict[str, Any]:
    return {"H5": "Mộc", "L4": "Gia Công", "E21": None, "E22": None, "E30": None, "D86": None, "G86": None} | cells


def test_ac347_greige_plus_outsource_is_a_weaving_job() -> None:
    seed_master()
    checked = _check(_req(**_job()))
    assert checked.sale_form == SaleForm.WEAVING_JOB and checked.adjustments == [] and checked.can_create
    assert any("app hiểu là Gia công dệt" in a.content for a in checked.anomalies)
    sold = _check(_req(**_job(L4="Sản Xuất")))
    assert sold.sale_form == SaleForm.GREIGE and _kinds(sold) == [K.NO_PRICE] * 3
    chosen = _check(_req(choice=HeaderChoiceDTO(sale_form="Gia công dệt"), **_job(L4="Sản Xuất")))
    assert chosen.sale_form == SaleForm.WEAVING_JOB and chosen.adjustments == []


def test_ac347_without_a_draft_the_job_is_read_the_same_way() -> None:
    seed_master()
    checked = _check(_req(**_job()).model_copy(update={"as_draft": False}))
    assert checked.errors == [] and checked.sale_form == SaleForm.WEAVING_JOB


def test_ac347_other_yarn_name_only_needs_a_confirmation() -> None:
    seed_master()
    sheet = _make(_req(**_job(D30="COTTON 20/1")))
    done = _do(sheet, K.FILE_YARN, AdjustAction.USE, line_seq=1)
    assert done.adjustments == [] and all(not y.price_input for y in done.yarn_lines)
    again = _make(_req("b.xlsm", **_job(D30="COTTON 20/1")))
    left = _do(_do(again, K.FILE_YARN, AdjustAction.DONE), K.MISSING_YARN, AdjustAction.DONE)
    assert left.adjustments == []


def test_ac348_a_code_the_app_does_not_have_yet() -> None:
    seed_master()
    cells = _job(D9=NEW_CODE, I9=163, I10=110, I11=91, I12=418, I13=256.44, J9=0, F21=0.6367, F22=0.0083, F30=0.355)
    sheet = _make(_req(**cells))
    assert _kinds(sheet) == [K.NEW_FABRIC] and sheet.input.tcfno == NEW_CODE
    fabric = sheet.fabric
    assert (fabric.greige_width_cm, fabric.greige_weft_density, fabric.greige_warp_density) == (163, 110, 91)
    assert fabric.greige_g_per_m == 418 and len(sheet.yarn_lines) == 3 and sheet.result.calculated
    with as_user(SALES_FS1):
        saved = SaveDraftService(today=TODAY).handle(full_input(sheet, price_type=PriceType.FOB))
    assert saved.result.calculated and _kinds(saved) == [K.NEW_FABRIC]
    with pytest.raises(AppError, match="Còn 1 mục"):
        _submit(saved)
    with pytest.raises(AppError, match="Nhờ SO / PD nhập mã"):
        _do(_open(saved.id), K.NEW_FABRIC, AdjustAction.DONE)
    FabricRepository().add(make_fabric(NEW_CODE, source=WFX))
    sent = _submit(saved)
    assert sent.adjustments == [] and sent.fabric.greige_width_cm == 175 and sent.fabric.source == WFX


# ---- AC-325, AC-331, AC-339: names and sources -----------------------------------------------------------------------
def test_ac325_carbon_and_twist_are_read_as_one_yarn() -> None:
    seed_master()
    fabric = FabricRepository().by_tcfno(FABRIC)
    assert fabric is not None
    name = "WHITE CACBON 20D/3F/1"
    yarns = [y if y.direction == "WARP" else y.model_copy(update={"yarn_name": name, "raw_yarn_name": name})
             for y in fabric.yarns]  # fmt: skip
    FabricRepository().update(fabric.model_copy(update={"yarns": yarns}))
    strict = _req(D30="WHITE C 20D/3F/1", D21="TC 34/1 (65/35) - 800T/M").model_copy(update={"as_draft": False})
    checked = _check(strict)
    assert checked.errors == [] and next(y for y in checked.yarns if y.yarn_name == name).price_vnd == 50000


def test_ac327_ac333_pairs_are_suggested_and_so_joins_them() -> None:
    seed_master()
    request = _req(D30="DTY 150D/48F/1 HCR")
    checked = _check(request)
    assert [(p.file_name, p.app_name, p.status) for p in checked.name_pairs] == [
        ("DTY 150D/48F/1 HCR", WEFT_OF_CODE, None)
    ]
    assert _check(_req(D30="DTY 300D/96F/1")).name_pairs == []
    pair = YarnNameInputDTO(name_a="DTY 150D/48F/1 HCR", name_b=WEFT_OF_CODE)
    with as_user(SALES_FS1):
        SaveYarnNamesService().handle(SaveYarnNamesRequest(pairs=[pair]))
    assert _check(request).name_pairs[0].status == "Chờ SO xác nhận"
    with as_user(SO):
        SaveYarnNamesService().handle(SaveYarnNamesRequest(pairs=[pair]))
    assert _check(request).adjustments == [] and _check(request).name_pairs == []


def test_ac331_ac339_source_of_a_file() -> None:
    _seed()
    closer = _make(_req(D30=NEW_WEFT, D22="LẠ 1"))  # one stranger with Peace, two with WFX
    assert closer.fabric.source == PEACE and "gần với Peace hơn WFX" in closer.fabric_source_note
    with as_user(SO):
        SaveStandardSourcesService().handle(
            SaveStandardSourcesRequest(picks=[StandardPickDTO(tcfno=FABRIC, source=FabricSource.WFX)])
        )
    fixed = _make(_req("b.xlsm", D30=NEW_WEFT))
    assert fixed.fabric.source == WFX and _kinds(fixed) == sorted([K.FILE_YARN, K.MISSING_YARN])


# ---- AC-345: many files ----------------------------------------------------------------------------------------------
def test_ac345_states_of_an_upload_and_the_list() -> None:
    seed_master()
    files = [
        _file(_cells(), "dung.xlsm"), _file(_cells(D30="COTTON 20/1"), "lech.xlsm"), _file(_cells(E4=None), "khach.xlsm"),
        _file(_cells(H4=None), "thieu.xlsm"), _file(_cells(B1="Khác"), "sai.xlsm"), _file(_cells(), "dung.xlsm"),
    ]  # fmt: skip
    with as_user(SALES_FS1):
        checked = CheckCostsheetFilesService(today=TODAY).handle(CostsheetFilesRequest(files=files, as_draft=True))
    states = BatchFileStatus
    assert [r.status for r in checked.rows] == [
        states.READY, states.TO_ADJUST, states.NEED_CUSTOMER, states.NEED_HEADER, states.REFUSED, states.READY,
    ]  # fmt: skip
    assert [r.ticked for r in checked.rows] == [True, True, False, False, False, False]
    assert checked.message == "Đã kiểm tra 6 file: 2 sẵn sàng, 1 cần điều chỉnh, 2 cần chọn, 1 không tạo được."
    items = [
        CostsheetBatchItemDTO(row_no=n, create=n in (1, 2, 5), reason=r.error_text,
                              request=CostsheetFileRequest(file=f, price_type=PriceType.FOB, as_draft=True))
        for n, (f, r) in enumerate(zip(files, checked.rows, strict=True), 1)
    ]  # fmt: skip
    with as_user(SALES_FS1):
        made = CreateCostsheetsFromFilesService(today=TODAY).handle(CostsheetBatchCreateRequest(items=items))
        file = ExportCostsheetBatchService().handle(CostsheetBatchExportRequest(rows=made.rows))
        every = ListCostsheetsService().handle(ListCostsheetsRequest())
        open_ = ListCostsheetsService().handle(ListCostsheetsRequest(to_adjust_only=True))
    assert made.message.startswith("Đã tạo 2 costsheet nháp: 1 sẵn sàng, 1 cần điều chỉnh. 1 file không tạo được")
    assert [r.to_adjust for r in made.rows] == [0, 2, 0, 0, 0, 0]
    assert {s.status for s in CostsheetRepository().list_all()} == {CostsheetStatus.NHAP}
    assert sorted(r.to_adjust for r in every.rows) == [0, 2] and [r.to_adjust for r in open_.rows] == [2]
    head = next(load_workbook(BytesIO(file.content)).active.iter_rows(max_row=1, values_only=True))
    assert "Cần điều chỉnh" in head


def test_ac345_choices_of_a_row_are_checked_again() -> None:
    seed_master()
    with as_user(SALES_FS1):
        one = CheckCostsheetFilesService(today=TODAY).handle(
            CostsheetFilesRequest(files=[_file(_cells(H4=None))], as_draft=True,
                                  choices=[HeaderChoiceDTO(market="Nội Địa")])
        )  # fmt: skip
    assert one.rows[0].status == BatchFileStatus.READY and one.rows[0].result.market == "Nội Địa"


# ---- AC-346 ----------------------------------------------------------------------------------------------------------
def test_ac346_a_file_without_mistakes_gives_the_same_costsheet() -> None:
    seed_master()
    strict = _make(_req().model_copy(update={"as_draft": False}))
    draft = _make(_req("b.xlsm"))
    assert draft.adjustments == [] and draft.result == strict.result and draft.input == strict.input
