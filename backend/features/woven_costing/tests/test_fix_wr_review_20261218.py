"""Fix 2026-12-18 (BR-112, BR-114): on "Duyệt giá ngành" the WR feature Sales chose ("W/R (C6)"...) counts as the WR
stage of the plant process; before, the department saw "Thiếu: WR" on a costsheet that has WR."""

from backend.features.woven_costing.dto.costsheet_dto import (
    CostsheetActionRequest,
    TcdnDyeingInputDTO,
    TcdnStageInputDTO,
)
from backend.features.woven_costing.models.enums import Department, DyePlant
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_oc_file_service import SaveOcFileService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.tests.helpers import (
    SALES_FS1,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
)
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, D, _file, _list, _oc

WR_REF = (
    "Pretreatment - CPB - Ageing - Suse - High Pressure Dyeing - Scutchar - Drying - Tenter - WR - "
    "Inspection, Packing"
)


def _sheet(oc: str, wr: str) -> str:
    with as_user(SALES_FS1):
        created = CreateCostsheetService(today=TODAY).handle(create_request(dye_plant=DyePlant.TCDN, oc_no=oc))
        tcdn = TcdnDyeingInputDTO(dye_material="Poly", color_level="Dark", wr_chemical=wr,
                                  extra_stages=[TcdnStageInputDTO(name="Soaping", chemical_price=D(362))])  # fmt: skip
        SaveDraftService(today=TODAY).handle(full_input(created, tcdn_dyeing=tcdn))
        SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=created.id))
    return created.costsheet_no


def test_wr_feature_counts_as_the_wr_stage_on_department_review() -> None:
    seed_master()
    with_wr, without_wr = _sheet(_oc(31), "W/R (C6)"), _sheet(_oc(32), "")
    with as_user(TCDN):
        SaveOcFileService().handle(_file([[_oc(31), "EM35790026", "Poly", "Dark", WR_REF, ""],
                                          [_oc(32), "EM35790026", "Poly", "Dark", WR_REF, ""]]))  # fmt: skip
    items = {i.doc_no: i for i in _list(TCDN, Department.TCDN).items}
    assert {with_wr, without_wr} <= set(items), ([with_wr, without_wr], [(i.doc_no, i.status) for i in items.values()])
    assert items[with_wr].gaps == ["Dư: Soaping"]
    assert items[without_wr].gaps == ["Thiếu: WR", "Dư: Soaping"]
