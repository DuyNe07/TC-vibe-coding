"""2026-12-02 after the first try: review many rows from the table (UC-57 / UC-58) and no team SO in the suggested sales
(BR-118)."""

import pytest

from backend.core.exceptions import AppError
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import BulkReviewItemsRequest, ReviewTargetDTO
from backend.features.woven_costing.models.enums import CostsheetStatus, Department, ReviewDocType, ReviewStatus
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.bulk_review_items_service import BulkReviewItemsService
from backend.features.woven_costing.tests.helpers import as_user, seed_master
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, _list, _oc, _sheet


def _target(doc_id: str, reason: str = "") -> ReviewTargetDTO:
    return ReviewTargetDTO(doc_type=ReviewDocType.COSTSHEET, doc_id=doc_id, reason=reason)


def test_table_approves_and_rejects_many_rows_at_once() -> None:
    seed_master()
    a, b, c = _sheet(_oc(201)), _sheet(_oc(202)), _sheet(_oc(203))
    with as_user(TCDN), pytest.raises(AppError, match="Dòng 1: vui lòng nhập lý do từ chối."):
        BulkReviewItemsService().handle(BulkReviewItemsRequest(department=Department.TCDN, reject=[_target(c.id)]))
    assert {i.status for i in _list(TCDN, Department.TCDN).items} == {ReviewStatus.WAITING}  # nothing saved
    request = BulkReviewItemsRequest(department=Department.TCDN, approve=[_target(a.id), _target(b.id)],
                                     reject=[_target(c.id, "Thiếu Coating")])  # fmt: skip
    with as_user(TCDN):
        result = BulkReviewItemsService().handle(request)
    assert result.message == "Đã duyệt 2 phiếu, từ chối 1 phiếu."
    statuses = {i.doc_id: i.status for i in _list(TCDN, Department.TCDN).items}
    assert statuses[a.id] == statuses[b.id] == ReviewStatus.APPROVED and c.id not in statuses  # c returned to sales
    stored = CostsheetRepository().get(c.id)
    assert stored is not None and stored.status == CostsheetStatus.TRA_LAI


def test_sales_of_team_so_are_never_suggested() -> None:
    seed_master()
    mine = _sheet(_oc(211))
    repo = CostsheetRepository()
    stored = repo.get(mine.id)
    assert stored is not None
    so_sheet = stored.model_copy(update={"id": "so-copy", "team": "SO", "sales_username": "so1", "sales_name": "So1",
                                         "costsheet_no": "CS-ICHI-2026-09999"})  # fmt: skip
    repo.add(so_sheet)
    business = DepartmentReviewBusiness()
    sheets = repo.list_all()
    assert business.suggest_sales("Ichimura Sangyo", sheets, []) == ("sales1", "Sales1")
    assert [u for u, _ in business.sales_options(sheets, [])] == ["sales1"]
