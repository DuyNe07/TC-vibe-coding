"""Extension 2026-12-02 "duyệt giá ngành Dệt" (BR-125, BR-126): AC-131..AC-133."""

from decimal import Decimal

from backend.features.woven_costing.dto.department_dto import (
    CreateRequestItemDTO,
    CreateRequestsRequest,
    DocReviewRequest,
    OcFileRequest,
    ReviewActionRequest,
    ReviewListRequest,
    ReviewTargetDTO,
)
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    DyePlant,
    RequestKind,
    ReviewDocType,
    SaleForm,
)
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.fabric_repository import FabricRepository
from backend.features.woven_costing.services.create_sales_requests_service import CreateSalesRequestsService
from backend.features.woven_costing.services.get_doc_review_service import GetDocReviewService
from backend.features.woven_costing.services.list_department_reviews_service import ListDepartmentReviewsService
from backend.features.woven_costing.services.review_document_service import ReviewDocumentService
from backend.features.woven_costing.services.save_oc_file_service import SaveOcFileService
from backend.features.woven_costing.tests.helpers import FABRIC, SALES_FS1, TODAY, as_user, seed_master, user, xlsx
from backend.features.woven_costing.tests.test_department_review_20261202 import _oc, _sheet

D = Decimal
WEAVER = user("det1", "NGANH_DET_HCM")


def _items():  # type: ignore[no-untyped-def]
    with as_user(WEAVER):
        return ListDepartmentReviewsService().handle(ReviewListRequest(department=Department.WEAVING_HCM)).items


def test_ac131_weaving_department_sees_costsheets_with_weaving() -> None:
    """AC-131 (BR-125): Vải Thành Phẩm of both plants; not Vải Nhuộm; two department lines on the costsheet."""
    seed_master()
    hcm, tcdn, dyed = _sheet(_oc(91), plant=DyePlant.HCM), _sheet(_oc(92)), _sheet(_oc(93), plant=DyePlant.HCM)
    repo = CostsheetRepository()
    stored = repo.get(dyed.id)
    assert stored is not None
    repo.update(stored.model_copy(update={"sale_form": SaleForm.DYED}))
    with as_user(WEAVER):
        seen = ListDepartmentReviewsService().handle(ReviewListRequest())
    assert seen.departments == [Department.WEAVING_HCM]
    assert {i.doc_id for i in seen.items} == {hcm.id, tcdn.id}
    item = next(i for i in seen.items if i.doc_id == hcm.id)
    assert item.info[0].startswith("Mã vải: Khổ mộc 175") and item.dye_cost_per_m is not None
    with as_user(SALES_FS1):
        lines = GetDocReviewService().handle(DocReviewRequest(doc_type=ReviewDocType.COSTSHEET, doc_id=hcm.id)).lines
    assert [line.split(" – ")[0] for line in lines] == ["Nhuộm HCM", "Dệt HCM"]


def test_ac132_weaving_gaps_steps_and_fabric_specs() -> None:
    """AC-132 (BR-126): steps vs the plant process; specs vs the fabric data today."""
    seed_master()
    sheet = _sheet(_oc(94), plant=DyePlant.HCM)
    fabric = FabricRepository().list_all()[0]
    assert fabric.tcfno == FABRIC
    FabricRepository().update(
        fabric.model_copy(update={"specs": fabric.specs.model_copy(update={"greige_width_cm": D(180)})})
    )
    with as_user(WEAVER):
        SaveOcFileService().handle(OcFileRequest(department=Department.WEAVING_HCM,
                                                 file=xlsx([["OC", "Quy trình"], [_oc(94), "Se - Mắc - Dệt - Kiểm"]])))  # fmt: skip
    item = next(i for i in _items() if i.doc_id == sheet.id)
    assert "Hồ" in item.stages and "Se" not in item.stages
    assert "Thiếu: Se" in item.gaps
    assert any(g.startswith("Dư: ") and "Hồ" in g for g in item.gaps)
    assert "Thông số vải khác dữ liệu mã vải: Khổ mộc phiếu 175, mã vải 180" in item.gaps


def test_ac133_weaving_reject_returns_and_requests() -> None:
    """AC-133 (BR-125): reject a waiting costsheet -> returned; requests numbered YC-DET-…"""
    seed_master()
    sheet = _sheet(_oc(95), plant=DyePlant.HCM)
    target = ReviewTargetDTO(doc_type=ReviewDocType.COSTSHEET, doc_id=sheet.id, reason="Sai chi số sợi ngang")
    with as_user(WEAVER):
        ReviewDocumentService().handle(ReviewActionRequest(department=Department.WEAVING_HCM, target=target,
                                                           approve=False))  # fmt: skip
        sent = CreateSalesRequestsService(today=TODAY).handle(CreateRequestsRequest(
            department=Department.WEAVING_HCM,
            items=[CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=_oc(96), sales_username="sales1")],
        ))  # fmt: skip
    stored = CostsheetRepository().get(sheet.id)
    assert stored is not None and stored.status == CostsheetStatus.TRA_LAI
    assert stored.return_reason == "Ngành Dệt HCM từ chối: Sai chi số sợi ngang"
    assert sent.created == ["YC-DET-2026-00001"]
