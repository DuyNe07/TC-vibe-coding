"""Extension 2026-11-30: the plant's dyeing process reference (F-10) - UC-52..UC-55, BR-106..BR-109 (AC-110..AC-115)."""

from datetime import datetime

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.process_ref_business import NO_REFERENCE, ProcessRefBusiness
from backend.features.woven_costing.dto.costsheet_dto import (
    GetCostsheetRequest,
    NamedCostDTO,
    TcdnOutsourcingDTO,
    TcdnStageInputDTO,
)
from backend.features.woven_costing.dto.process_ref_dto import (
    ProcessRefImportRequest,
    ProcessRefRequest,
    SuggestStagesRequest,
)
from backend.features.woven_costing.models.process_reference import StageKind
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_process_ref_service import GetProcessRefService
from backend.features.woven_costing.services.list_process_ref_uploads_service import ListProcessRefUploadsService
from backend.features.woven_costing.services.preview_process_ref_service import PreviewProcessRefService
from backend.features.woven_costing.services.save_process_ref_service import SaveProcessRefService
from backend.features.woven_costing.services.suggest_process_stages_service import SuggestProcessStagesService
from backend.features.woven_costing.tests.helpers import SALES_FS1, SO, TODAY, as_user, seed_master, user, xlsx
from backend.features.woven_costing.tests.test_bulk_approve_20261127 import _submitted

HEAD = ["Ngày ", "Buyer", "OCNo", "JobOrderNo", "ArticleName", "Color", "Câp màu ", "Proces"]
HATENKO = (
    "Pretreatment - CPB - Ageing - Suse - Soaping - Scutchar - Pre-Setting - High Pressure Dyeing - Scutchar 2 - "
    "Tenter - Inspection, Packing"
)
POLY_REF = (
    "Pretreatment - CPB - Ageing - Suse - High Pressure Dyeing - Scutchar - Drying - Tenter - Coating - Cire - "
    "Inspection, Packing"
)
TENGLONG = (
    "Pretreatment - CPB - Ageing - Suse - Peaching - High Pressure Dyeing - Scutchar - Drying - Tenter - Coating - "
    "Coating 2 - Wicking - Laminating - Inspection, Packing"
)
SQ_RAPID = "Pretreatment - Rapid - Squeezing - Scutchar - Tenter - Shearing - Inspection, Packing"
SQ_HPD = "Pretreatment - High Pressure Dyeing - Squeezing - Scutchar - Tenter - Shearing - Inspection, Packing"


def _file() -> ProcessRefImportRequest:
    towel = [
        HEAD,
        [
            datetime(2026, 1, 12),
            "3M",
            "SHT10-SX-EX-1225-6001.1",
            "25-12010DN",
            "SQ00010024SQ21S",
            "RED",
            "Middle",
            SQ_RAPID,
        ],
        [datetime(2026, 3, 1), "3M", "SHT10-SX-EX-0326-3061.1", "26-1", "SQ00010024SQ21S", "RED", "Middle", SQ_RAPID],
        [datetime(2026, 1, 5), "3M", "SHT10-SX-EX-1225-6840.1", "26-2", "SQ00010024SQ21S", "BLUE", "Dark", SQ_HPD],
        [datetime(2026, 1, 6), "3M", "X", "26-3", None, "BLUE", "Dark", SQ_HPD],  # no article -> skipped
    ]
    fabric = [
        HEAD,
        [datetime(2026, 1, 3), "HATENKO", "KDV20-SX-LO-1225-6999.1", "2512-1040", "EF33290225", "#BROWN", "Blended",
         HATENKO],
        [datetime(2026, 3, 9), "HATENKO", "KDV20-SX-LO-0326-2338.3", "2603-1", "EF33290225", "#BLACK", "Blended", POLY_REF],
        [datetime(2026, 5, 2), "YU", "KDV20-TN-EX-0526-4803.5", "2605-1", "EF34330025YU194BS", "WHITE", "0", POLY_REF],
        [datetime(2026, 1, 2), "TENGLONG", "KDV20-GC-LO-1225-7034.1", "2512-7071", "TL2063-HM", "BLACK", "DARK", TENGLONG],
        [datetime(2026, 1, 2), "TENGLONG", "KDV20-GC-LO-1225-7035.1", "2512-7072", "TL2063-HM", "BLACK", "DARK", None],
    ]  # fmt: skip
    return ProcessRefImportRequest(file=xlsx([], "KHĂN -VẢI-GC 2026.xlsx", sheets={"KHĂN 2026": towel,
                                                                                    "GC+VẢI 2026": fabric}))  # fmt: skip


def _saved() -> None:
    with as_user(SO):
        SaveProcessRefService().handle(_file())


def _refs(code: str, oc: str = "", by_prefix: bool = True) -> list[str]:
    response = GetProcessRefService().handle(ProcessRefRequest(code=code, oc_no=oc, by_prefix=by_prefix))
    return [r.process for r in response.references]


def test_ac110_check_and_save_the_plant_file() -> None:
    """AC-110 (UC-52, UC-53, BR-106): both sheets read, rows without article / process skipped, every name mapped."""
    with as_user(SO):
        preview = PreviewProcessRefService().handle(_file())
    assert preview.sheets == ["KHĂN 2026", "GC+VẢI 2026"]
    assert (preview.row_count, preview.skipped_count, preview.article_count) == (7, 2, 4)
    assert preview.unmapped == []
    assert ListProcessRefUploadsService().handle(EmptyRequest()).uploads == []  # checking saves nothing
    with as_user(SO):
        saved = SaveProcessRefService().handle(_file())
    assert saved.message == "Đã lưu quy trình ngành: 7 dòng, 4 mã hàng."
    uploads = ListProcessRefUploadsService().handle(EmptyRequest()).uploads
    assert len(uploads) == 1 and uploads[0].uploaded_by and uploads[0].row_count == 7
    wrong = ProcessRefImportRequest(file=xlsx([["Mã hàng", "Quy trình"], ["A", "B"]]))
    with (
        as_user(SO),
        pytest.raises(AppError, match="File quy trình ngành không có sheet nào đủ cột ArticleName và Proces."),
    ):
        PreviewProcessRefService().handle(wrong)
    with as_user(SALES_FS1), pytest.raises(AppError):
        SaveProcessRefService().handle(_file())  # only SO uploads


def test_ac111_lookup_by_fabric_code_prefix_and_oc() -> None:
    """AC-111 (BR-107): exact code, first 10 characters, OC first, nothing found, job line = exact item code only."""
    assert GetProcessRefService().handle(ProcessRefRequest(code="EF33290225")).message == NO_REFERENCE  # no file yet
    _saved()
    assert _refs("EF33290225") == [POLY_REF, HATENKO]  # latest first
    assert _refs("ef 34330025") == [POLY_REF]  # first 10 characters, case and spaces ignored
    assert _refs("EF33290225", "KDV20-SX-LO-1225-6999.1") == [HATENKO]
    found = GetProcessRefService().handle(ProcessRefRequest(code="EF33290225", oc_no="KDV20-SX-LO-1225-6999.1"))
    assert found.references[0].matched_oc and found.references[0].oc_no == "KDV20-SX-LO-1225-6999.1"
    assert _refs("EM00000000") == [] and _refs("EF34330025", by_prefix=False) == []
    assert _refs("TL2063-HM", by_prefix=False) == [TENGLONG]


def test_ac112_many_processes_latest_first_with_count() -> None:
    """AC-112 (BR-107): SQ00010024SQ21S without OC -> 2 processes, latest first, with count, OC and date."""
    _saved()
    refs = GetProcessRefService().handle(ProcessRefRequest(code="SQ00010024SQ21S", by_prefix=False)).references
    assert [r.process for r in refs] == [SQ_RAPID, SQ_HPD]
    assert (refs[0].count, refs[0].oc_no, refs[0].process_date) == (2, "SHT10-SX-EX-0326-3061.1", datetime(2026, 3, 1))
    assert refs[1].count == 1


def test_ac113_take_stages_on_a_costsheet() -> None:
    """AC-113 (UC-55, BR-108, BR-109): Poly -> Coating, Cire added (Drying and Tenter are both the standard Dry,
    fix 2026-12-01); again -> nothing; typed rows kept."""
    _saved()
    typed = [TcdnStageInputDTO(name="Soaping", chemical_price=362)]
    request = SuggestStagesRequest(code="EF34330025", dye_material="Poly", extra_stages=typed)
    with as_user(SALES_FS1):
        first = SuggestProcessStagesService(today=TODAY).handle(request)
        assert [s.name for s in first.extra_stages] == ["Soaping", "Coating", "Cire"]
        assert first.message == "Đã thêm 2 công đoạn từ Process reference: Coating, Cire. Kiểm tra lại trước khi lưu."
        again = SuggestProcessStagesService(today=TODAY).handle(
            request.model_copy(update={"extra_stages": first.extra_stages})
        )
    assert again.added_count == 0 and again.message.startswith("Không có công đoạn nào cần thêm.")
    assert again.extra_stages[0].chemical_price == 362
    tenglong = SuggestStagesRequest(code="TL2063", by_prefix=True, dye_material="Poly")
    with as_user(SALES_FS1):
        none = SuggestProcessStagesService(today=TODAY).handle(tenglong)
    assert none.message == NO_REFERENCE and none.added_count == 0
    names = ProcessRefBusiness().map_process(TENGLONG)
    assert [n.name for n in names if n.kind == StageKind.STAGE][:5] == [
        "Chuẩn Bị",
        "CPB",
        "Ageing room",
        "Suse 1",
        "Peach",
    ]
    assert {n.name: n.kind for n in names}["Laminating"] == StageKind.OUTSOURCING
    assert ProcessRefBusiness().map_stage("Rapid").name == "Dyeing"


def test_ac113_tenter_is_the_standard_dry_20261201() -> None:
    """Fix 2026-12-01 (BR-108): Tenter = the standard "Dry"; Pre-Setting stays Setting; a second Dry is skipped silently."""
    _saved()
    assert ProcessRefBusiness().map_stage("Tenter").name == "Dry"
    assert ProcessRefBusiness().map_stage("Pre-Setting").name == "Setting"
    request = SuggestStagesRequest(code="EF33290225", oc_no="KDV20-SX-LO-1225-6999.1", dye_material="Poly")
    with as_user(SALES_FS1):
        answer = SuggestProcessStagesService(today=TODAY).handle(request)
    assert [s.name for s in answer.extra_stages] == ["Soaping", "Setting", "Xếp vải"]
    assert answer.message == (
        "Đã thêm 3 công đoạn từ Process reference: Soaping, Setting, Xếp vải. Kiểm tra lại trước khi lưu."
    )


def test_ac114_job_line_repeats_feature_and_outsourcing() -> None:
    """AC-114 (BR-109, Màn hình 8): Coating twice -> one row, 1 extra time; Wicking -> feature; Laminating listed only.
    On a costsheet Laminating goes to "Gia công ngoài"."""
    _saved()
    job = SuggestStagesRequest(code="TL2063-HM", by_prefix=False, job=True, dye_material="Poly")
    with as_user(SALES_FS1):
        answer = SuggestProcessStagesService(today=TODAY).handle(job)
        sheet = SuggestProcessStagesService(today=TODAY).handle(
            job.model_copy(update={"job": False, "by_prefix": True,
                                   "outsourcing_lines": [TcdnOutsourcingDTO(name="In")],
                                   "special_features": [NamedCostDTO(name="wicking", amount=100)]})
        )  # fmt: skip
    assert [(s.name, s.repeat_count) for s in answer.extra_stages] == [("Peach", 0), ("Coating", 1)]
    assert [f.name for f in answer.special_features] == ["Wicking"] and answer.outsourcing_lines == []
    assert "Laminating" in answer.message
    assert [s.name for s in sheet.extra_stages] == ["Peach", "Coating", "Coating"]
    assert [o.name for o in sheet.outsourcing_lines] == ["In", "Laminating"]
    assert [(f.name, f.amount) for f in sheet.special_features] == [("wicking", 100)]  # already there, kept


def test_ac115_nothing_changes_before_the_button() -> None:
    """AC-115 (hồi quy): reading the reference changes no costsheet; viewers may not use the button."""
    seed_master()
    sheet = _submitted()
    _saved()
    with as_user(SALES_FS1):
        before = GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet.id))
        GetProcessRefService().handle(ProcessRefRequest(code=before.input.tcfno, oc_no=before.input.oc_no))
        after = GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet.id))
    assert after.result == before.result and after.input == before.input and after.status == before.status
    with as_user(user("pd1", "PD")), pytest.raises(AppError):
        SuggestProcessStagesService(today=TODAY).handle(SuggestStagesRequest(code="EF34330025", dye_material="Poly"))
