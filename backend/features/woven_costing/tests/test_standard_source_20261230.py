"""Extension 2026-12-30 (b), (c): yarn names (BR-235..BR-238) and standard source (BR-239..BR-241)."""

from decimal import Decimal
from io import BytesIO
from typing import Any

import pytest
from openpyxl import load_workbook

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError, ConflictError
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, CreateCostsheetRequest
from backend.features.woven_costing.dto.fabric_dto import SearchFabricsRequest
from backend.features.woven_costing.dto.standard_dto import (
    DecideYarnNameRequest,
    ExportFabricDifferencesRequest,
    ListYarnNamesRequest,
    SaveStandardSourcesRequest,
    SaveYarnNamesRequest,
    SourceStatusRequest,
    StandardPickDTO,
    YarnNameInputDTO,
)
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    FabricSource,
    SaleForm,
    StandardStatus,
    YarnDirection,
    YarnNameAction,
    YarnPairStatus,
)
from backend.features.woven_costing.models.yarn_names import yarn_counts
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.fabric_repository import FabricSourceRepository, load_fabric_set
from backend.features.woven_costing.repositories.standard_repository import (
    StandardSourceRepository,
    YarnNameRepository,
    load_standard,
)
from backend.features.woven_costing.services.decide_yarn_name_service import DecideYarnNameService
from backend.features.woven_costing.services.export_fabric_differences_service import ExportFabricDifferencesService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_source_status_service import GetSourceStatusService
from backend.features.woven_costing.services.list_my_tasks_service import ListMyTasksService
from backend.features.woven_costing.services.list_yarn_names_service import ListYarnNamesService
from backend.features.woven_costing.services.save_standard_sources_service import SaveStandardSourcesService
from backend.features.woven_costing.services.save_yarn_names_service import SaveYarnNamesService
from backend.features.woven_costing.services.search_fabrics_service import SearchFabricsService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.tests.helpers import FABRIC, LEAD_FS1, SALES_FS1, SO, TODAY, as_user, user
from backend.features.woven_costing.tests.test_fabric_source_20261230 import (
    NEW_WEFT,
    PEACE,
    WFX,
    _change,
    _create,
    _priced,
    _seed,
    _source,
)

D = Decimal
PD = user("pd1", "PD")
CARBON_A, CARBON_B = "WHITE C 20D/3F/1", "WHITE CACBON 20D/3F/1"


def _standard(sale_form: SaleForm | None = None) -> Any:
    found = load_standard(load_fabric_set(FABRIC), sale_form)
    assert found is not None
    return found


def _decide(source: FabricSource, who: Any = SO, seen: str = "", **kw: Any) -> Any:
    with as_user(who):
        return SaveStandardSourcesService().handle(
            SaveStandardSourcesRequest(
                picks=[StandardPickDTO(tcfno=FABRIC, source=source, seen_choice_id=seen)], **kw
            )
        )


def _names(a: str, b: str, who: Any = SO, **kw: Any) -> Any:
    with as_user(who):
        return SaveYarnNamesService().handle(
            SaveYarnNamesRequest(pairs=[YarnNameInputDTO(name_a=a, name_b=b)], tcfno=FABRIC, **kw)
        )


def _answer(pair_id: str, action: YarnNameAction, who: Any = SO, reason: str = "") -> Any:
    with as_user(who):
        return DecideYarnNameService().handle(DecideYarnNameRequest(pair_id=pair_id, action=action, reason=reason))


def _edit(source: FabricSource, **specs: Any) -> None:
    row = next(r for r in FabricSourceRepository().of_code(FABRIC) if r.source == source)
    FabricSourceRepository().update(row.model_copy(update={"specs": row.specs.model_copy(update=specs)}))


# ---- AC-336: what the app fills in -----------------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("peace", "status", "source"),
    [
        ({"greige_g_per_m": D("218.08")}, StandardStatus.AUTO, WFX),  # 0,5 % apart
        ({"greige_g_per_m": D("219.17")}, StandardStatus.OPEN, None),  # 1 % apart
        ({"weft": NEW_WEFT}, StandardStatus.OPEN, None),  # another yarn, same need
        ({"weft": "DTY 150D/48F/1 HCR"}, StandardStatus.NAMES, None),  # same counts, other name
        ({"finished_weft_density": D(0)}, StandardStatus.AUTO, WFX),
    ],
)
def test_ac336_rules(peace: dict[str, Any], status: StandardStatus, source: FabricSource | None) -> None:
    _seed(peace=_source(PEACE, **peace))
    found = _standard()
    assert (found.status, found.source) == (status, source)


def test_ac336_missing_numbers() -> None:
    _seed(wfx=_source(WFX, finished_g_per_m=D(1)), peace=_source(PEACE))
    assert (_standard().status, _standard().source) == (StandardStatus.AUTO, PEACE)
    assert _standard(SaleForm.GREIGE).source == WFX  # a greige sale does not need the finished numbers
    _edit(PEACE, finished_weft_density=None)
    assert _standard().status == StandardStatus.MISSING


def test_ac336_joined_name_makes_the_code_the_same() -> None:
    _seed(peace=_source(PEACE, weft="DTY 150D/48F/1 HCR"))
    _names("DTY 150D/48F/1 HCR", "DTY 150D/48F/1 SIM")
    assert (_standard().status, _standard().source) == (StandardStatus.AUTO, WFX)


def test_ac336_a_shift_between_two_yarns_counts() -> None:
    """The total need is the same but the warp takes 2 points more and the weft 2 points less."""
    peace = _source(PEACE)
    rates = {0: D("61.67"), 2: D("37.5")}
    yarns = [y.model_copy(update={"rate": rates[i]}) if i in rates else y for i, y in enumerate(peace.yarns)]
    _seed(peace=peace.model_copy(update={"yarns": yarns}))
    assert _standard().status == StandardStatus.OPEN


# ---- AC-337, AC-338: SO / PD decide ----------------------------------------------------------------------------------
def test_ac337_who_decides_and_the_reason_of_a_change() -> None:
    _seed()
    with pytest.raises(AppError):
        _decide(PEACE, who=SALES_FS1)
    assert _decide(PEACE, who=PD).message == "Đã chốt nguồn chuẩn cho 1 mã."
    first = _standard()
    assert (first.status, first.source, first.decided_by_name) == (StandardStatus.LOCKED, PEACE, "Pd1")
    with pytest.raises(ConflictError):  # somebody decided since the screen was drawn
        _decide(WFX, seen="")
    with pytest.raises(AppError, match="lý do"):
        _decide(WFX, seen=first.choice_id)
    _decide(WFX, seen=first.choice_id, reason="PD đo lại mật độ")
    assert _standard().source == WFX and len(StandardSourceRepository().history(FABRIC)) == 2
    assert _decide(WFX, seen=_standard().choice_id).saved == 0  # nothing changes, no new row


def test_ac337_a_source_that_lacks_numbers_is_asked_again() -> None:
    _seed(wfx=_source(WFX, finished_g_per_m=D(0)))
    asked = _decide(WFX)
    assert asked.saved == 0 and asked.need_confirm == [f"{FABRIC}: WFX thiếu g/m thành phẩm, Peace có đủ."]
    assert StandardSourceRepository().current(FABRIC) is None
    assert _decide(WFX, confirm_missing=True).saved == 1


def test_ac338_new_numbers_ask_for_another_look() -> None:
    _seed()
    _decide(PEACE)
    row = next(r for r in FabricSourceRepository().of_code(FABRIC) if r.source == WFX)
    FabricSourceRepository().update(row.model_copy(update={"remark": "tải lại, số như cũ"}))
    assert _standard().status == StandardStatus.LOCKED
    _edit(WFX, greige_width_cm=D(180))
    assert (_standard().status, _standard().source) == (StandardStatus.REVIEW, PEACE)
    assert _create().fabric.source == PEACE
    _decide(PEACE, seen=_standard().choice_id)  # looked at again, same answer: no reason needed
    assert _standard().status == StandardStatus.LOCKED


# ---- AC-339..AC-341: costsheets --------------------------------------------------------------------------------------
def test_ac339_costsheets_take_the_decided_source() -> None:
    _seed()
    _decide(PEACE)
    sheet = _create(fabric_source=WFX)
    assert sheet.fabric.source == PEACE and sheet.standard_source == PEACE and sheet.other_fabric_source is None
    assert sheet.fabric_source_note == "Đang dùng Peace theo nguồn chuẩn SO / PD đã chốt."
    with pytest.raises(AppError, match="Nguồn chuẩn của mã"):
        _change(sheet, WFX)


def test_ac339_the_screen_offers_no_other_source_when_the_app_filled_it_in() -> None:
    _seed(peace=_source(PEACE))
    sheet = _create()
    assert (sheet.fabric.source, sheet.standard_source, sheet.other_fabric_source) == (WFX, WFX, None)


def test_ac340_undecided_code_can_be_sent_with_both_costs_shown() -> None:
    _seed()
    sheet = _priced(_create())
    assert sheet.other_fabric_source == PEACE
    with as_user(SALES_FS1):
        seen = GetSourceStatusService(today=TODAY).handle(SourceStatusRequest(costsheet_id=sheet.id))
        sent = SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=sheet.id))
    assert sent.status == CostsheetStatus.CHO_DUYET
    assert seen.status == StandardStatus.OPEN and {c.source for c in seen.costs} == {WFX, PEACE}
    assert seen.costs[0].cogs_vnd == sheet.result.cogs_vnd and seen.costs[1].cogs_vnd != seen.costs[0].cogs_vnd
    assert "chưa chốt nguồn chuẩn" in seen.note
    with as_user(LEAD_FS1):
        again = GetSourceStatusService(today=TODAY).handle(SourceStatusRequest(costsheet_id=sheet.id))
        tasks = ListMyTasksService(today=TODAY).handle(EmptyRequest())
    assert again.note == seen.note
    row = next(g for g in tasks.groups if g.code == "approve").rows[0]
    assert "Chưa chốt nguồn mã vải" in row.attention


def test_ac341_a_decision_changes_no_costsheet_by_itself() -> None:
    _seed()
    draft, sent = _priced(_create()), _priced(_create())
    stored = CostsheetRepository().get(sent.id)
    assert stored is not None
    CostsheetRepository().update(stored.model_copy(update={"status": CostsheetStatus.DA_DUYET}))
    _decide(PEACE)
    with as_user(SALES_FS1):
        note = GetSourceStatusService(today=TODAY).handle(SourceStatusRequest(costsheet_id=draft.id))
        closed = GetSourceStatusService(today=TODAY).handle(SourceStatusRequest(costsheet_id=sent.id))
        opened = GetCostsheetService().handle(CreateGet(costsheet_id=draft.id))
    assert note.note == f"Nguồn chuẩn của mã {FABRIC} là Peace, phiếu đang dùng WFX." and closed.note == ""
    assert opened.fabric.source == WFX and opened.other_fabric_source == PEACE
    assert _change(opened, PEACE).fabric.source == PEACE
    approved = CostsheetRepository().get(sent.id)
    assert approved is not None and approved.fabric_source == WFX and approved.result == stored.result


# ---- UC-118 on Screen 4 ----------------------------------------------------------------------------------------------
def test_uc118_list_filter_history_and_count() -> None:
    _seed()
    with as_user(PD):
        found = SearchFabricsService().handle(SearchFabricsRequest(standard_status=StandardStatus.OPEN))
    assert found.total == 1 and found.open_count == 1 and found.rows[0].standard is None
    assert found.rows[0].gap_pct is not None
    _decide(PEACE)
    with as_user(PD):
        after = SearchFabricsService().handle(SearchFabricsRequest(selected_tcfno=FABRIC))
        none = SearchFabricsService().handle(SearchFabricsRequest(standard_status=StandardStatus.OPEN))
    row = after.rows[0]
    assert (row.standard, row.standard_status, row.source) == (PEACE, StandardStatus.LOCKED, PEACE)
    assert after.detail is not None and after.detail.source == PEACE and none.total == 0 and none.open_count == 0
    assert [h.source for h in after.standard_history] == [PEACE]


# ---- AC-327..AC-330, AC-332: yarn names ------------------------------------------------------------------------------
def test_ac326_counts_of_a_name() -> None:
    assert yarn_counts("TC 45/2 (65/35) - 800T/M") == ("45", "2", "65", "35")
    assert yarn_counts("DTY 75D/36F/1") != yarn_counts("DTY 75D/36F/2")


def test_ac327_ac328_sales_ask_so_answers() -> None:
    _seed()
    a, b = "DTY 150D/48F/1 HCR", "DTY 150D/48F/1 SIM"
    assert _names(a, b, who=SALES_FS1, file_name="a.xlsm").message == "Đã gửi SO xác nhận 1 cặp tên sợi."
    assert "đang chờ SO" in _names(b, a, who=SALES_FS1).message
    pair = YarnNameRepository().list_all()
    assert len(pair) == 1 and pair[0].status == YarnPairStatus.WAITING
    with as_user(SO):
        tasks = ListMyTasksService(today=TODAY).handle(EmptyRequest())
    group = next(g for g in tasks.groups if g.code == "yarn_names")
    assert group.rows[0].item_names == [a, b] and group.rows[0].request_id == pair[0].id
    with pytest.raises(AppError, match="lý do"):
        _answer(pair[0].id, YarnNameAction.REJECT)
    _answer(pair[0].id, YarnNameAction.REJECT, reason="Sợi của nhà khác")
    with pytest.raises(ConflictError):  # AC-330: another SO answered first
        _answer(pair[0].id, YarnNameAction.ACCEPT)
    _names(a, b, who=SALES_FS1)  # a refused pair may be sent again
    waiting = next(p for p in YarnNameRepository().list_all() if p.status == YarnPairStatus.WAITING)
    _answer(waiting.id, YarnNameAction.ACCEPT)
    assert YarnNameRepository().names().canon(a) == YarnNameRepository().names().canon(b)


def test_ac329_ac330_so_adds_and_removes() -> None:
    _seed()
    with pytest.raises(AppError, match="không cần ghép"):
        _names(CARBON_A, CARBON_B)
    with pytest.raises(AppError, match="khác chi số"):
        _names("DTY 75D/36F/1", "DTY 75D/36F/2")
    _names("DTY 75D/36F/1", "DTY 75D/36F/2", confirm_different=True)
    row = YarnNameRepository().list_all()[0]
    assert row.status == YarnPairStatus.ACTIVE and row.different_count
    with pytest.raises(AppError, match="đã có trong danh sách"):
        _names("DTY 75D/36F/2 - 400T/M", "DTY 75D/36F/1", confirm_different=True)
    with pytest.raises(AppError):
        _answer(row.id, YarnNameAction.REMOVE, who=SALES_FS1)
    with pytest.raises(AppError, match="khác chi số"):  # Sales never join yarns of other counts
        _names("TC 45/1", "TC 45/2", who=SALES_FS1, confirm_different=True)
    _answer(row.id, YarnNameAction.REMOVE)
    names = YarnNameRepository().names()
    assert names.canon("DTY 75D/36F/1") != names.canon("DTY 75D/36F/2")
    with as_user(SALES_FS1):
        shown = ListYarnNamesService().handle(ListYarnNamesRequest(keyword="75d", status=YarnPairStatus.REMOVED))
    assert [r.id for r in shown.rows] == [row.id]


def test_ac332_joined_names_keep_the_price_when_the_source_changes() -> None:
    _seed()
    _names(NEW_WEFT, "DTY 150D/48F/1 SIM", confirm_different=True)
    sheet = _change(_priced(_create()), PEACE)
    weft = next(y for y in sheet.yarn_lines if y.direction == YarnDirection.WEFT)
    assert weft.yarn_name == NEW_WEFT and weft.price_input == D(3)


def test_names_are_followed_from_one_to_the_next() -> None:
    _seed()
    _names("AAA 30/1", "BBB 30/1")
    _names("BBB 30/1", "CCC 30/1")
    names = YarnNameRepository().names()
    assert names.canon("AAA 30/1") == names.canon("ccc30/1") != names.canon("DDD 30/1")


# ---- AC-335: codes whose sources differ ------------------------------------------------------------------------------
def test_ac335_list_and_file_of_different_yarns() -> None:
    _seed()
    with as_user(SO):
        found = SearchFabricsService().handle(SearchFabricsRequest(different_yarns_only=True))
        file = ExportFabricDifferencesService().handle(ExportFabricDifferencesRequest())
    assert [r.tcfno for r in found.rows] == [FABRIC]
    rows = list(load_workbook(BytesIO(file.content)).active.iter_rows(min_row=2, values_only=True))
    assert len(rows) == 1 and rows[0][3] == "DTY 150D/48F/1 SIM" and rows[0][5] == NEW_WEFT
    _names(NEW_WEFT, "DTY 150D/48F/1 SIM", confirm_different=True)
    with as_user(SO):
        assert SearchFabricsService().handle(SearchFabricsRequest(different_yarns_only=True)).total == 0


def CreateGet(costsheet_id: str) -> Any:  # noqa: N802 - reads like the request it builds
    from backend.features.woven_costing.dto.costsheet_dto import GetCostsheetRequest

    return GetCostsheetRequest(costsheet_id=costsheet_id)


def test_a_code_with_one_source_needs_no_decision() -> None:
    _seed()
    peace = next(r for r in FabricSourceRepository().of_code(FABRIC) if r.source == PEACE)
    assert load_fabric_set(FABRIC) is not None and CreateCostsheetRequest is not None
    FabricSourceRepository().delete(peace.id)
    base = load_fabric_set(FABRIC)
    assert base is not None
    from backend.features.woven_costing.repositories.fabric_repository import FabricRepository

    FabricRepository().update(base.base.model_copy(update={"source": WFX}))
    assert (_standard().status, _standard().source) == (StandardStatus.AUTO, WFX)
    with pytest.raises(AppError, match="không có cả hai nguồn"):
        _decide(WFX)
