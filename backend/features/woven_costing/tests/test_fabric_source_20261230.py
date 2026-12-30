"""Extension 2026-12-30: fabric source WFX / Peace (UC-114, BR-230..BR-234, AC-314..AC-324)."""

from decimal import Decimal
from typing import Any

import pytest

from backend.core.exceptions import AppError, BusinessRuleViolation, StaleDataError
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.costsheet_dto import (
    ChangeFabricSourceRequest,
    CostsheetActionRequest,
    CostsheetInputRequest,
    CostsheetResponse,
    WeavingInputDTO,
)
from backend.features.woven_costing.dto.costsheet_import_dto import CostsheetFileRequest
from backend.features.woven_costing.dto.fabric_dto import (
    FabricYarnDTO,
    PreviewFabricImportRequest,
    SaveFabricRequest,
    SearchFabricsRequest,
)
from backend.features.woven_costing.dto.language_dto import AppLanguage
from backend.features.woven_costing.models.department_review import ReviewSources
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    FabricSource,
    PriceType,
    ReviewDocType,
    SaleForm,
    YarnDirection,
)
from backend.features.woven_costing.models.fabric import Fabric
from backend.features.woven_costing.models.fabric_source import FabricSourceData
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.department_data import load_doc_review_sources, load_review_sources
from backend.features.woven_costing.repositories.fabric_repository import (
    FabricRepository,
    FabricSourceRepository,
    load_fabric_set,
)
from backend.features.woven_costing.services.calculate_costsheet_service import CalculateCostsheetService
from backend.features.woven_costing.services.change_fabric_source_service import ChangeFabricSourceService
from backend.features.woven_costing.services.compare_fabric_source_service import CompareFabricSourceService
from backend.features.woven_costing.services.copy_costsheet_service import CopyCostsheetService
from backend.features.woven_costing.services.create_costsheet_from_excel_service import CreateCostsheetFromExcelService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.preview_costsheet_import_service import PreviewCostsheetImportService
from backend.features.woven_costing.services.preview_fabric_import_service import PreviewFabricImportService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_fabric_import_service import SaveFabricImportService
from backend.features.woven_costing.services.save_fabric_service import SaveFabricService
from backend.features.woven_costing.services.search_fabrics_service import SearchFabricsService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.tests.helpers import (
    FABRIC,
    SALES_FS1,
    SALES_FS2,
    SO,
    TODAY,
    as_user,
    create_request,
    full_input,
    make_fabric,
    seed_master,
    xlsx,
)
from backend.features.woven_costing.tests.test_costsheet_import_20261202 import _cells, _file
from backend.features.woven_costing.tests.test_master_services import PEACE_HEAD, STD_HEAD, WFX_HEAD

D = Decimal
WFX, PEACE = FabricSource.WFX, FabricSource.PEACE
NEW_WEFT = "SPUN POLY 30/1"
GREIGE = [175, 175, 124, 217, 431, 252, 0, 0, 0, 0, 7.5, 5, 0]
FINISHED = [154, 154, 150, 230, 470, 280, 0, 0, 0, 0, 3, 2, 0]


def _source(source: FabricSource, code: str = FABRIC, weft: str = "", **specs: Any) -> FabricSourceData:
    fabric = make_fabric(code, source=source, name=f"FD {source}")
    yarns = [y.model_copy(update={"yarn_name": weft, "raw_yarn_name": weft})
             if weft and y.direction == YarnDirection.WEFT else y for y in fabric.yarns]  # fmt: skip
    values = fabric.model_dump(exclude={"id", "specs", "yarns"})
    return FabricSourceData(**values, specs=fabric.specs.model_copy(update=specs), yarns=yarns, from_file=True)


def _seed(wfx: FabricSourceData | None = None, peace: FabricSourceData | None = None) -> None:
    """Rate, customer and the code FABRIC in both sources (seed_master writes the Peace row of 4.1)."""
    seed_master()
    rows = [wfx or _source(WFX), peace or _source(PEACE, weft=NEW_WEFT, greige_weft_density=D(260))]
    FabricSourceRepository().save_many(rows)


def _create(**changes: Any) -> CostsheetResponse:
    with as_user(SALES_FS1):
        return CreateCostsheetService(today=TODAY).handle(create_request(**changes))


def _priced(created: CostsheetResponse, **changes: Any) -> CostsheetResponse:
    with as_user(SALES_FS1):
        return SaveDraftService(today=TODAY).handle(full_input(created, **changes))


def _change(sheet: CostsheetResponse, source: FabricSource, who: Any = SALES_FS1, **kw: Any) -> CostsheetResponse:
    with as_user(who):
        return ChangeFabricSourceService(today=TODAY).handle(
            ChangeFabricSourceRequest(costsheet_id=sheet.id, source=source, **kw)
        )


def _weaving(system: str, rows: list[tuple[str, str, list[float]]]) -> Any:
    if system == "WFX":
        data = [WFX_HEAD, *[[c, "W", name, "EF", "08/07/2026", *g, *FINISHED, ""] for c, name, g in rows]]
        return xlsx(data, "Weaving_Control_Report.xlsx")
    blank = [None] * 8 + ["Width", "Cut W."]
    data = [PEACE_HEAD, blank, *[["GE", f"G{c}", "C", name, "EF", "Export", "OFFICIAL", "2026/07/08", *g, *FINISHED]
                                 for c, name, g in rows]]  # fmt: skip
    return xlsx(data, "Weaving control.xlsx")


def _standard(system: str, codes: list[str], weft: str) -> Any:
    rows = []
    for code in codes:
        name = code if system == "WFX" else f"G{code}"
        rows += [
            [name, "WARP", "", "", "", "", "", "", "", "Y1", "TC 30/1", 1, 60, "Soi doc", "", "Soi don", "", "", 0],
            [name, "WEFT", "", "", "", "", "", "", "", "Y2", weft, 2, 40, "Soi ngang", "", "Soi don", "", "", 0],
        ]
    if system == "WFX":
        return xlsx([[*STD_HEAD, "TPM"], *[[*r, "0"] for r in rows]], "TCFNO_Standard_Report.xlsx")
    return xlsx([STD_HEAD, *rows], "TCFNO STANDARD.xlsx")


def _load(*files: Any) -> Any:
    request = PreviewFabricImportRequest(files=list(files))
    with as_user(SO):
        preview = PreviewFabricImportService().handle(request)
        SaveFabricImportService().handle(request)
    return preview


def _search(**kw: Any) -> Any:
    with as_user(SO):
        return SearchFabricsService().handle(SearchFabricsRequest(**kw))


# ---- AC-314: both sources kept ----------------------------------------------------------------------------------------
def test_ac314_each_file_updates_only_its_own_source() -> None:
    code, other = "EF29900023", "EL37140026"
    greige_wfx = [180, *GREIGE[1:]]
    peace = (_weaving("Peace", [(code, "PEACE NAME", GREIGE)]), _standard("Peace", [code], "DTY 300D"))
    wfx = (_weaving("WFX", [(code, "WFX NAME", greige_wfx), (other, "ONLY WFX", GREIGE)]),
           _standard("WFX", [code, other], "DTY 150D"))  # fmt: skip
    preview = _load(*peace, *wfx)
    assert (preview.new_count, preview.save_count) == (2, 2)
    assert {(c.source, c.new_count) for c in preview.source_counts} == {(WFX, 2), (PEACE, 1)}
    both = _search(selected_tcfno=code)
    assert [d.source for d in both.details] == [WFX, PEACE] and both.not_loaded == []
    assert [d.greige_width_cm for d in both.details] == [D(180), D(175)]
    assert [d.yarns[1].yarn_name for d in both.details] == ["DTY 150D", "DTY 300D"]
    assert next(r for r in both.source_specs if r.label == "Khổ mộc (cm)").different
    assert not next(r for r in both.source_specs if r.label == "g/m mộc").different
    assert [r.different for r in both.source_yarns] == [False, True]
    assert {r.tcfno: r.sources for r in both.rows} == {code: "WFX + Peace", other: "WFX"}
    assert [r.tcfno for r in _search(both_sources_only=True).rows] == [code]

    # the warping loss belongs to the code: it stays when a file is loaded again
    detail = both.details[1]
    with as_user(SO):
        SaveFabricService().handle(SaveFabricRequest(
            is_new=False, tcfno=code, source=PEACE, fabric_name="PEACE NAME", warping_loss_rate=D("0.2"),
            greige_width_cm=D(175), greige_warp_density=D(431), greige_weft_density=D(252), greige_g_per_m=D(217),
            yarns=detail.yarns, data_stamp=detail.data_stamp))  # fmt: skip
    again = _load(_weaving("WFX", [(code, "WFX NAME", [190, *GREIGE[1:]])]), _standard("WFX", [code], "DTY 150D"))
    assert [(c.source, c.changed_count) for c in again.source_counts] == [(WFX, 1)] and again.changed_count == 1
    left, right = _search(selected_tcfno=code).details
    assert left.greige_width_cm == D(190) and right.greige_width_cm == D(175)
    assert right.yarns[1].yarn_name == "DTY 300D" and right.fabric_name == "PEACE NAME"
    assert left.warping_loss_rate == right.warping_loss_rate == D("0.2")


def test_ac314_a_code_stored_before_keeps_its_source_and_gets_the_other_one() -> None:
    FabricRepository().add(make_fabric("EF29900023"))  # stored before 2026-12-30: one Peace row in 4.1
    before = _search(selected_tcfno="EF29900023")
    assert [d.source for d in before.details] == [PEACE] and before.not_loaded == [WFX, PEACE]
    preview = _load(_weaving("WFX", [("EF29900023", "WFX", [180, *GREIGE[1:]])]),
                    _standard("WFX", ["EF29900023"], "DTY 150D"))  # fmt: skip
    assert (preview.new_count, preview.changed_count) == (0, 1)
    after = _search(selected_tcfno="EF29900023")
    assert [d.greige_width_cm for d in after.details] == [D(180), D(175)] and after.not_loaded == [PEACE]
    assert FabricRepository().by_tcfno("EF29900023").source == PEACE  # type: ignore[union-attr]
    assert len(FabricSourceRepository().of_code("EF29900023")) == 2


def test_ac314_same_files_again_write_nothing_and_missing_codes_stay() -> None:
    files = (_weaving("WFX", [("EF29900023", "A", GREIGE), ("EL37140026", "B", GREIGE)]),
             _standard("WFX", ["EF29900023", "EL37140026"], "DTY 150D"))  # fmt: skip
    _load(*files)
    again = _load(*files)
    assert (again.save_count, again.unchanged_count) == (0, 2)
    _load(_weaving("WFX", [("EF29900023", "A2", GREIGE)]), _standard("WFX", ["EF29900023"], "DTY 150D"))
    assert _search().total == 2 and len(FabricSourceRepository().list_all()) == 2


def test_ac314_yarns_of_one_source_never_fill_the_other() -> None:
    preview = _load(_weaving("Peace", [("EF29900023", "P", GREIGE)]), _standard("WFX", ["EF29900023"], "DTY 150D"))
    assert "WFX chỉ có dòng sợi" in preview.rows[0].reason and preview.error_count == 0
    details = _search(selected_tcfno="EF29900023").details
    assert [d.source for d in details] == [PEACE] and details[0].yarns == []


def test_ac314_one_file_of_a_source_keeps_the_yarns_stored() -> None:
    code = "EF29900023"
    _load(_weaving("WFX", [(code, "A", GREIGE)]), _standard("WFX", [code], "DTY 150D"))
    _load(_weaving("WFX", [(code, "A", [185, *GREIGE[1:]])]))
    detail = _search(selected_tcfno=code).details[0]
    assert detail.greige_width_cm == D(185) and len(detail.yarns) == 2


# ---- AC-315..AC-317: source of a new costsheet -------------------------------------------------------------------------
def test_ac315_wfx_by_default_peace_when_chosen() -> None:
    _seed()
    first = _create()
    assert first.fabric.source == WFX and first.fabric_source_note == "" and first.other_fabric_source == PEACE
    assert first.fabric.greige_weft_density == D(252)
    chosen = _create(fabric_source=PEACE)
    assert chosen.fabric.source == PEACE and chosen.fabric.greige_weft_density == D(260)
    assert chosen.fabric_source_note == "Sales chọn dùng Peace." and chosen.other_fabric_source == WFX


def test_ac316_peace_when_wfx_has_no_code_or_lacks_numbers() -> None:
    seed_master()
    only = _create()
    assert only.fabric.source == PEACE and only.other_fabric_source is None
    assert only.fabric_source_note == f"Đang dùng Peace vì WFX không có mã {FABRIC}."
    FabricSourceRepository().save_many(
        [_source(WFX, finished_g_per_m=D(0), finished_weft_density=D(0)), _source(PEACE, weft=NEW_WEFT)]
    )
    sheet = _create()
    assert sheet.fabric.source == PEACE and sheet.yarn_lines[-1].yarn_name == NEW_WEFT  # the whole Peace data
    assert sheet.fabric_source_note == "Đang dùng Peace vì WFX thiếu g/m thành phẩm, mật độ ngang thành phẩm."
    assert sheet.result.shrinkage == D("0.1")
    greige = _create(sale_form=SaleForm.GREIGE)  # nothing finished needed
    assert greige.fabric.source == WFX and greige.fabric_source_note == ""


def test_ac316_wfx_when_peace_is_chosen_but_has_no_code() -> None:
    seed_master()
    base = FabricRepository().by_tcfno(FABRIC)
    assert base is not None
    FabricRepository().update(base.model_copy(update={"source": WFX}))
    sheet = _create(fabric_source=PEACE)
    assert sheet.fabric.source == WFX
    assert sheet.fabric_source_note == f"Đang dùng WFX vì Peace không có mã {FABRIC}."


def test_ac317_one_counts_as_missing_and_both_incomplete_keep_wfx() -> None:
    _seed(_source(WFX, greige_weft_density=D(1)))
    assert _create().fabric_source_note == "Đang dùng Peace vì WFX thiếu mật độ ngang mộc."
    for row in FabricSourceRepository().of_code(FABRIC):
        specs = row.specs.model_copy(update={"greige_g_per_m": None})
        FabricSourceRepository().update(row.model_copy(update={"specs": specs}))
    sheet = _create()
    assert sheet.fabric.source == WFX and not sheet.result.calculated
    assert any("g/m mộc" in w.message for w in sheet.warnings)
    asked = "Hãy nhờ Phòng SO kiểm tra mã vải trước khi dùng giá này."
    assert sheet.fabric_source_reminder == f"WFX thiếu mật độ ngang mộc, g/m mộc. {asked}"


def test_ac317_single_source_without_finished_density_is_told() -> None:
    """Before, the shrinkage was 0% without a word."""
    seed_master()
    base = FabricRepository().by_tcfno(FABRIC)
    assert base is not None
    specs = base.specs.model_copy(update={"finished_weft_density": D(0)})
    FabricRepository().update(base.model_copy(update={"specs": specs}))
    assert _create().fabric_source_reminder.startswith("Peace thiếu mật độ ngang thành phẩm. ")
    assert _create(sale_form=SaleForm.GREIGE).fabric_source_reminder == ""


def test_ac314_long_remark_is_unchanged_on_the_second_load() -> None:
    row = ["EF29900023", "W", "A", "EF", "08/07/2026", *GREIGE, *FINISHED, "x" * 499 + " y"]
    files = (xlsx([WFX_HEAD, row], "Weaving_Control_Report.xlsx"), _standard("WFX", ["EF29900023"], "DTY 150D"))
    _load(*files)
    assert _load(*files).save_count == 0


def test_br231_no_yarns_counts_only_when_the_yarns_are_used() -> None:
    _seed(_source(WFX).model_copy(update={"yarns": []}))
    assert _create().fabric_source_note == "Đang dùng Peace vì WFX thiếu dòng sợi."
    dyed = _create(sale_form=SaleForm.DYED, greige_buy_input=D(30000))
    assert dyed.fabric.source == WFX


# ---- AC-318, AC-319: UC-114 --------------------------------------------------------------------------------------------
def test_ac318_compare_then_change_keeps_the_typed_prices() -> None:
    _seed()
    draft = _priced(_create())
    with as_user(SALES_FS1):
        compared = CompareFabricSourceService(today=TODAY).handle(
            ChangeFabricSourceRequest(costsheet_id=draft.id, source=PEACE)
        )
    assert (compared.before.source, compared.after.source) == (WFX, PEACE)
    assert compared.before.shrinkage == D("0.1") and compared.after.shrinkage != compared.before.shrinkage
    assert compared.before.unpriced == [] and compared.after.unpriced == [NEW_WEFT]
    assert compared.before.unit_cost_vnd != compared.after.unit_cost_vnd
    assert [r.label for r in compared.specs if r.different] == ["Mật độ ngang mộc"]
    stored = CostsheetRepository().get(draft.id)
    assert stored is not None and stored.fabric_source == WFX  # "Không": nothing stored

    changed = _change(draft, PEACE, data_stamp=draft.data_stamp)
    assert changed.fabric.source == PEACE and changed.fabric.greige_weft_density == D(260)
    lines = {y.yarn_name: y for y in changed.yarn_lines}
    assert lines["TC 34/1 (65/35)"].price_input == D(3) and lines["TC 34/1 (65/35)"].waste_rate == D("0.02")
    assert not lines[NEW_WEFT].price_input
    assert changed.input.price.sell_price_input == D("2.6") and changed.input.hcm_dyeing.color_level == "Đậm"
    assert changed.message.startswith(f"Đã đổi nguồn mã vải {FABRIC} sang Peace. Giá vốn ")
    history = CostsheetHistoryRepository().of_costsheet(draft.costsheet_no)
    assert history[-1].comment.startswith("Đổi nguồn mã vải: WFX -> Peace. Giá vốn ")
    assert "(chưa đủ giá sợi)" in history[-1].comment
    assert changed.result.unit_cost_vnd == compared.after.unit_cost_vnd  # the window told the truth

    back = _change(changed, WFX, data_stamp=changed.data_stamp)
    assert back.fabric.source == WFX and back.fabric_source_note == ""


def test_ac318_yarns_in_another_order_keep_their_own_price() -> None:
    peace = _source(PEACE)
    first, second, weft = peace.yarns
    swapped = [second.model_copy(update={"seq": 1}), first.model_copy(update={"seq": 2}), weft]
    _seed(peace=peace.model_copy(update={"yarns": swapped}))
    created = _create()
    typed = full_input(created)
    prices = {y.yarn_name: D(i + 2) for i, y in enumerate(created.yarn_lines)}
    names = {(y.direction, y.seq): y.yarn_name for y in created.yarn_lines}
    typed = typed.model_copy(update={"yarn_lines": [
        y.model_copy(update={"price_input": prices[names[(y.direction, y.seq)]]}) for y in typed.yarn_lines]})  # fmt: skip
    changed = _change(created, PEACE, input=typed)  # cells typed but not saved yet
    assert {y.yarn_name: y.price_input for y in changed.yarn_lines} == prices


@pytest.mark.parametrize(("wfx", "peace", "kept"), [
    ("FDY 75D/72F/1 RECYCLE", "FDY 75D/72F/1 RECYCLE - 600T/M", True),
    ("TC 30/2 (65/35)", "TC 30/2 (65/35) 800 T/M (Z)", True),
    ("DTY 150D/48F/1 (CD 100%)", "DTY 150D/48F/1 (CD100%)", True),
    ("DTY 150D/48F/1 400T/M", "DTY-150D/48F/1", True),
    ("TC 45/1 (65/35)", "TC 45/2 (65/35)", False),
    ("DTY 150D/48F/1", "DTY 150D/48F/2 - 400T/M", False),
    ("DTY 150D/48F/1 SIM", "DTY 150D/48F/1 HIM", False),
    ("WHITE C 20D/3F/1", "WHITE CACBON 20D/3F/1", True),  # the same yarn (user decision 2026-12-30)
    ("BLACK C 20D/6F/1", "BLACK CARBON 20D/6F/1 - 400T/M", True),
    ("WHITE C 20D/3F/1", "BLACK CACBON 20D/3F/1", False),
    ("WHITE C 20D/3F/1", "WHITE CACBON 25D/3F/1", False),
])  # fmt: skip
def test_ac318_yarn_written_with_another_twist_or_spaces_keeps_its_price(wfx: str, peace: str, kept: bool) -> None:
    _seed(_source(WFX, weft=wfx), _source(PEACE, weft=peace))
    changed = _change(_priced(_create()), PEACE)
    assert changed.yarn_lines[-1].yarn_name == peace
    assert bool(changed.yarn_lines[-1].price_input) is kept
    assert ("(chưa đủ giá sợi)" in changed.message) is not kept


def test_ac318_exact_names_first_and_one_yarn_on_more_lines() -> None:
    """Two twists of one yarn keep their own prices; a yarn split into two lines takes the same price twice."""
    plain, twisted, weft = "DTY 75D/36F/1", "DTY 75D/36F/1 - 400T/M", "DTY 150D/48F/1 SIM"

    def yarns(source: FabricSource, *names: str) -> FabricSourceData:
        data = _source(source)
        warp, last = data.yarns[0], data.yarns[-1]
        lines = [warp.model_copy(update={"seq": i + 1, "yarn_name": n, "raw_yarn_name": n, "rate": D(60) / len(names)})
                 for i, n in enumerate(names)]  # fmt: skip
        return data.model_copy(update={"yarns": [*lines, last.model_copy(update={"yarn_name": weft, "raw_yarn_name": weft})]})

    _seed(yarns(WFX, plain, twisted), yarns(PEACE, twisted, plain, plain))
    created = _create()
    typed = full_input(created)
    lines = [y.model_copy(update={"price_input": D(i + 2)}) for i, y in enumerate(typed.yarn_lines)]
    changed = _change(created, PEACE, input=typed.model_copy(update={"yarn_lines": lines}))
    assert [(y.yarn_name, y.price_input) for y in changed.yarn_lines] == [
        (twisted, D(3)), (plain, D(2)), (plain, D(2)), (weft, D(4)),
    ]  # fmt: skip


def test_ac318_the_window_tells_what_the_other_source_lacks() -> None:
    _seed(_source(WFX, finished_g_per_m=D(0)))
    draft = _create()
    assert draft.fabric.source == PEACE
    with as_user(SALES_FS1):
        compared = CompareFabricSourceService(today=TODAY).handle(
            ChangeFabricSourceRequest(costsheet_id=draft.id, source=WFX)
        )
    assert compared.after.missing == ["g/m thành phẩm"] and compared.before.missing == []


def test_ac318_two_people_one_costsheet() -> None:
    _seed()
    draft = _create()
    _priced(draft)
    with pytest.raises(StaleDataError):
        _change(draft, PEACE, data_stamp=draft.data_stamp)


def test_ac319_only_the_owner_on_a_draft_with_two_sources() -> None:
    _seed()
    draft = _priced(_create())
    with pytest.raises(AppError):
        _change(draft, PEACE, who=SALES_FS2)
    with as_user(SALES_FS1):
        waiting = SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=draft.id))
    assert waiting.status == CostsheetStatus.CHO_DUYET and waiting.other_fabric_source is None
    with pytest.raises(BusinessRuleViolation, match="Phiếu không ở trạng thái Nháp / Trả lại"):
        _change(waiting, PEACE)
    assert _change(_create(), PEACE, who=SO).fabric.source == PEACE  # SO like the owner


def test_ac319_one_source_only() -> None:
    seed_master()
    draft = _create()
    assert draft.other_fabric_source is None
    with pytest.raises(BusinessRuleViolation, match=f"Mã vải {FABRIC} chỉ có ở Peace, không có nguồn khác để đổi."):
        _change(draft, WFX)


# ---- AC-320, AC-321: a costsheet keeps its source --------------------------------------------------------------------
def test_ac320_draft_and_waiting_costsheets_after_the_files_are_loaded() -> None:
    seed_master()  # Peace only, as before 2026-12-30
    draft, waiting = _priced(_create()), _priced(_create())
    with as_user(SALES_FS1):
        waiting = SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=waiting.id))
    FabricSourceRepository().save_many([_source(WFX, greige_width_cm=D(190)), _source(PEACE)])
    with as_user(SALES_FS1):
        again = CalculateCostsheetService(today=TODAY).handle(full_input(draft))
        saved = SaveDraftService(today=TODAY).handle(full_input(draft))
        kept = GetCostsheetService().handle(type_get(waiting.id))
    assert again.fabric.source == saved.fabric.source == PEACE
    assert saved.result.unit_cost_vnd == draft.result.unit_cost_vnd
    assert saved.other_fabric_source == WFX
    peace = next(r for r in FabricSourceRepository().of_code(FABRIC) if r.source == PEACE)
    specs = peace.specs.model_copy(update={"greige_width_cm": D(200)})
    FabricSourceRepository().update(peace.model_copy(update={"specs": specs}))
    with as_user(SALES_FS1):
        newest = SaveDraftService(today=TODAY).handle(full_input(draft))
        kept = GetCostsheetService().handle(type_get(waiting.id))
    assert newest.fabric.greige_width_cm == D(200)  # the newest numbers of its own source
    assert kept.fabric.greige_width_cm == D(175) and kept.result.unit_cost_vnd == waiting.result.unit_cost_vnd


def type_get(costsheet_id: str) -> Any:
    from backend.features.woven_costing.dto.costsheet_dto import GetCostsheetRequest

    return GetCostsheetRequest(costsheet_id=costsheet_id)


def test_ac321_copy_keeps_the_source_another_code_starts_again() -> None:
    _seed()
    peace = _create(fabric_source=PEACE)
    with as_user(SALES_FS1):
        copied = CopyCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=peace.id))
    assert copied.fabric.source == PEACE
    FabricRepository().add(make_fabric("EF29900023", source=WFX))
    typed = CostsheetInputRequest(costsheet_id=peace.id, **(peace.input.model_dump() | {"tcfno": "EF29900023"}))
    with as_user(SALES_FS1):
        moved = SaveDraftService(today=TODAY).handle(typed)
    assert moved.fabric.tcfno == "EF29900023" and moved.fabric.source == WFX and moved.fabric_source_note == ""


def test_br233_reminder_when_the_other_source_is_complete() -> None:
    _seed()
    draft = _create()
    assert draft.fabric_source_reminder == ""
    wfx = next(r for r in FabricSourceRepository().of_code(FABRIC) if r.source == WFX)
    specs = wfx.specs.model_copy(update={"finished_weft_density": D(0)})
    FabricSourceRepository().update(wfx.model_copy(update={"specs": specs}))
    saved = _priced(draft)
    assert saved.fabric.source == WFX  # never changed by the app
    assert saved.fabric_source_reminder == (
        'WFX thiếu mật độ ngang thành phẩm, Peace có đủ. Bấm "Đổi sang Peace" nếu muốn dùng.'
    )


# ---- AC-322: Excel ---------------------------------------------------------------------------------------------------
def _excel(**changes: Any) -> CostsheetFileRequest:
    return CostsheetFileRequest(file=_file(_cells(**changes)), price_type=PriceType.CIF)


def test_ac322_excel_takes_wfx_then_peace_by_its_yarns() -> None:
    _seed()
    with as_user(SALES_FS1):
        wfx = CreateCostsheetFromExcelService(today=TODAY).handle(_excel())
        peace = CreateCostsheetFromExcelService(today=TODAY).handle(_excel(D30=NEW_WEFT))
        neither = PreviewCostsheetImportService(today=TODAY).handle(_excel(D30="COTTON 20/1"))
    first, second = CostsheetRepository().get(wfx.costsheet_id), CostsheetRepository().get(peace.costsheet_id)
    assert first is not None and first.fabric_source == WFX and first.fabric_source_note == ""
    assert not any(a.group == "Nguồn mã vải" for a in wfx.anomalies)
    note = "Đang dùng Peace vì sợi trong file khớp Peace, không khớp WFX."
    assert second is not None and second.fabric_source == PEACE and second.fabric_source_note == note
    assert [a.content for a in peace.anomalies if a.group == "Nguồn mã vải"] == [note]
    assert not neither.can_create
    assert any('file có "COTTON 20/1"' in e for e in neither.errors)
    assert any("DTY 150D/48F/1 SIM" in e for e in neither.errors)  # told against WFX, the default source


def test_ac322_many_files_choose_the_source_one_by_one() -> None:
    from backend.features.woven_costing.tests.test_batch_import_20261210 import _check, _items
    from backend.features.woven_costing.tests.test_batch_import_20261210 import _create as create_batch

    _seed()
    files = [_file(_cells(), "a.xlsm"), _file(_cells(D30=NEW_WEFT), "b.xlsm")]
    assert create_batch(_items(_check(*files), files)).created == 2
    assert sorted(s.fabric_source for s in CostsheetRepository().list_all()) == [PEACE, WFX]


def test_ac321_new_version_keeps_the_source() -> None:
    from backend.features.woven_costing.services.new_version_service import NewVersionService

    _seed()
    first = CostsheetRepository().get(_create(fabric_source=PEACE).id)
    assert first is not None
    CostsheetRepository().update(first.model_copy(update={"status": CostsheetStatus.DA_DUYET}))
    with as_user(SALES_FS1):
        second = NewVersionService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=first.id))
    assert second.version == 2 and second.fabric.source == PEACE


# ---- AC-323: weaving department--------------------------------------------------------------------------------------
def _gaps(sheet: CostsheetResponse) -> list[str]:
    from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness

    found: list[str] = []
    for sources, _ in (load_doc_review_sources(Department.WEAVING_HCM, ReviewDocType.COSTSHEET, sheet.id),
                       load_review_sources(Department.WEAVING_HCM)):  # fmt: skip
        found += _spec_gaps(DepartmentReviewBusiness(), sources, sheet)
    return found


def _spec_gaps(business: Any, sources: ReviewSources, sheet: CostsheetResponse) -> list[str]:
    from types import SimpleNamespace

    item: Any = SimpleNamespace(doc_id=sheet.id, item_code=FABRIC, oc_no="")
    return [g for g in business._weaving_gaps(item, None, sources)[0] if g.startswith("Thông số vải khác")]


def test_ac323_weaving_gaps_against_the_source_of_the_costsheet() -> None:
    _seed()
    sheet = _priced(_create(fabric_source=PEACE), weaving=WeavingInputDTO(size_material="TC", warping_band="Không"))
    with as_user(SALES_FS1):
        SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=sheet.id))
    assert _gaps(sheet) == []  # WFX differs, the costsheet uses Peace
    peace = next(r for r in FabricSourceRepository().of_code(FABRIC) if r.source == PEACE)
    specs = peace.specs.model_copy(update={"greige_weft_density": D(300)})
    FabricSourceRepository().update(peace.model_copy(update={"specs": specs}))
    assert len(_gaps(sheet)) == 2  # one by each way of reading the data


# ---- AC-324: "Nhập tay" ---------------------------------------------------------------------------------------------
def test_ac324_manual_code_then_replaced_by_the_file() -> None:
    code = "ZZ12340026"
    seed_master()
    base = {"tcfno": code, "fabric_name": "Thử", "greige_width_cm": D(150), "greige_warp_density": D(400),
            "greige_weft_density": D(250), "greige_g_per_m": D(200)}  # fmt: skip
    yarns = [FabricYarnDTO(direction=d, yarn_name="TC 40/1", rate=D(50)) for d in YarnDirection]
    with as_user(SO):
        SaveFabricService().handle(SaveFabricRequest(**base, yarns=yarns))
    sheet = _create(tcfno=code, fabric_source=PEACE)
    assert sheet.fabric.source == FabricSource.MANUAL and sheet.fabric_source_note == ""
    assert sheet.other_fabric_source is None and FabricSourceRepository().list_all() == []
    with pytest.raises(BusinessRuleViolation, match="chỉ có ở Nhập tay"):
        _change(sheet, PEACE)
    preview = _load(_weaving("Peace", [(code, "NOW PEACE", GREIGE)]), _standard("Peace", [code], "DTY 300D"))
    assert preview.rows[0].reason == "Mã nhập tay được thay bằng dữ liệu file" and preview.changed_count == 1
    fabrics = load_fabric_set(code)
    assert fabrics is not None and fabrics.names == [PEACE] and fabrics.base.source == PEACE
    with as_user(SALES_FS1):
        saved = SaveDraftService(today=TODAY).handle(full_input(sheet))
    assert saved.fabric.source == PEACE and saved.fabric.fabric_name == "NOW PEACE"


def test_uc03_edits_one_source_only() -> None:
    _seed()
    detail = next(d for d in _search(selected_tcfno=FABRIC).details if d.source == WFX)
    values = {k: getattr(detail, k) for k in SaveFabricRequest.model_fields if hasattr(detail, k)}
    values |= {"is_new": False, "greige_width_cm": D(188)}
    with as_user(SO):
        SaveFabricService().handle(SaveFabricRequest(**values))
        with pytest.raises(StaleDataError):  # somebody else had the same form open
            SaveFabricService().handle(SaveFabricRequest(**values))
    left, right = _search(selected_tcfno=FABRIC).details
    assert (left.greige_width_cm, right.greige_width_cm) == (D(188), D(175))


def test_screen4_filter_wfx_missing() -> None:
    _seed(_source(WFX, finished_g_per_m=D(1)))
    FabricRepository().add(make_fabric("EF29900023", source=WFX))
    found = _search(wfx_missing_only=True)
    assert [(r.tcfno, r.source) for r in found.rows] == [(FABRIC, PEACE)]  # numbers of the source a costsheet takes
    assert _search(source=WFX).total == 2 and _search(source=PEACE).total == 1


@pytest.mark.parametrize(("text", "english"), [
    ("Đang dùng Peace vì WFX không có mã EF29900023.", "Using Peace because WFX does not have code EF29900023."),
    ("Đang dùng Peace vì WFX thiếu g/m thành phẩm, mật độ ngang thành phẩm.",
     "Using Peace because WFX lacks finished g/m, finished weft density."),
    ("Đổi sang Peace", "Change to Peace"),
    ("Sales chọn dùng Peace.", "Sales chose Peace."),
    ("Chưa có dữ liệu WFX / Peace lưu riêng. Hãy tải lại file WFX / Peace.",
     "No WFX / Peace data stored separately yet. Please load the WFX / Peace files again."),
])  # fmt: skip
def test_english_texts(text: str, english: str) -> None:
    assert TranslationBusiness(AppLanguage.EN).text(text) == english


def test_fabric_row_is_still_written_for_the_version_running_during_the_update() -> None:
    _load(_weaving("Peace", [("EF29900023", "P", GREIGE)]), _standard("Peace", ["EF29900023"], "DTY 300D"))
    row = FabricRepository().by_tcfno("EF29900023")
    assert isinstance(row, Fabric) and row.source == PEACE and len(row.yarns) == 2
