"""Extension 2026-11-30: recall a costsheet / dyeing job order waiting for approval - UC-49, UC-50, BR-104 (AC-103..AC-106)."""

from decimal import Decimal

import pytest

from backend.core.exceptions import AppError
from backend.features.woven_costing.dto.common_dto import CostsheetAction
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, GetCostsheetRequest
from backend.features.woven_costing.dto.dyeing_job_dto import (
    CreateDyeingJobRequest,
    DyeingJobActionRequest,
    GetDyeingJobRequest,
)
from backend.features.woven_costing.models.enums import CostsheetStatus, HistoryAction
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetHistoryRepository
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.approve_dyeing_job_service import ApproveDyeingJobService
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_dyeing_job_service import GetDyeingJobService
from backend.features.woven_costing.services.new_version_service import NewVersionService
from backend.features.woven_costing.services.recall_costsheet_service import RecallCostsheetService
from backend.features.woven_costing.services.recall_dyeing_job_service import RecallDyeingJobService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.tests.helpers import (
    LEAD_FS1,
    SALES_FS1,
    SALES_FS2,
    SO,
    TODAY,
    as_user,
    full_input,
    seed_master,
)
from backend.features.woven_costing.tests.test_bulk_approve_20261127 import _group, _submitted
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed

S = CostsheetStatus
A = CostsheetAction


def _recall(sheet_id: str, reason: str | None = None):  # type: ignore[no-untyped-def]
    return RecallCostsheetService().handle(CostsheetActionRequest(costsheet_id=sheet_id, reason=reason))


def test_ac103_recall_back_to_draft_same_version_with_history() -> None:
    """AC-103 (UC-49): Chờ duyệt -> Nháp, same version and cells, history "Rút lại", gone from the approver list,
    can be sent again."""
    seed_master()
    sheet = _submitted()
    with as_user(SALES_FS1):
        shown = GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet.id))
        assert A.RECALL in shown.allowed_actions
        done = _recall(sheet.id, "Sửa giá sợi")
    assert done.status == S.NHAP and done.version == 1 and done.editable
    assert done.message == f"Đã rút costsheet {sheet.costsheet_no} v1 về Nháp."
    assert done.input.yarn_lines == sheet.input.yarn_lines and done.input.price == sheet.input.price
    history = CostsheetHistoryRepository().of_costsheet(sheet.costsheet_no)
    recall = [h for h in history if h.action == HistoryAction.RECALL]
    assert len(recall) == 1 and recall[0].comment == "Sửa giá sợi" and recall[0].by == "sales1"
    with as_user(LEAD_FS1):
        assert _group("approve").rows == []
    with as_user(SALES_FS1):
        again = SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=sheet.id))
    assert again.status == S.CHO_DUYET


def test_ac104_recall_refused_when_approved_or_not_owner_and_so_may_recall() -> None:
    """AC-104 (BR-104)."""
    seed_master()
    sheet = _submitted()
    with as_user(SALES_FS2), pytest.raises(AppError, match="Chỉ người lập phiếu hoặc Phòng SO được rút lại."):
        _recall(sheet.id)
    with as_user(LEAD_FS1):
        shown = GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet.id))
        assert A.RECALL not in shown.allowed_actions  # the approver is not the owner
    with as_user(SO):
        assert _recall(sheet.id).status == S.NHAP
    other = _submitted()
    with as_user(LEAD_FS1):
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=other.id))
    with as_user(SALES_FS1):
        approved = GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=other.id))
        assert A.RECALL not in approved.allowed_actions
        with pytest.raises(AppError, match="Costsheet không ở trạng thái Chờ duyệt, không rút lại được."):
            _recall(other.id)
        assert GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=other.id)).status == S.DA_DUYET


def test_ac105_recall_a_dyeing_job_order() -> None:
    """AC-105 (UC-50)."""
    seed_master()
    with as_user(SALES_FS1):
        created = CreateDyeingJobService(today=TODAY).handle(CreateDyeingJobRequest(customer_name="Ichimura Sangyo"))
        SaveDyeingJobService().handle(_typed(created))
        sent = SubmitDyeingJobService().handle(DyeingJobActionRequest(job_id=created.id))
        assert A.RECALL in sent.allowed_actions
        done = RecallDyeingJobService().handle(DyeingJobActionRequest(job_id=created.id))
    assert done.status == S.NHAP and done.editable
    assert done.message == f"Đã rút phiếu gia công {created.job_no} về Nháp."
    with as_user(SALES_FS1):
        SubmitDyeingJobService().handle(DyeingJobActionRequest(job_id=created.id))
    with as_user(LEAD_FS1):
        ApproveDyeingJobService().handle(DyeingJobActionRequest(job_id=created.id))
    with as_user(SALES_FS1):
        job = GetDyeingJobService().handle(GetDyeingJobRequest(job_id=created.id))
        assert job.status == S.DA_DUYET and A.RECALL not in job.allowed_actions
        with pytest.raises(AppError, match="Phiếu gia công không ở trạng thái Chờ duyệt, không rút lại được."):
            RecallDyeingJobService().handle(DyeingJobActionRequest(job_id=created.id))


def test_ac106_reason_optional_and_auto_approval_still_works() -> None:
    """AC-106 (hồi quy, BR-35): a v2 recalled and sent again with the same price is still approved automatically."""
    seed_master()
    first = _submitted()
    with as_user(LEAD_FS1):
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=first.id))
    with as_user(SALES_FS1):
        v2 = NewVersionService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=first.id))
        SaveDraftService(today=TODAY).handle(full_input(v2, Decimal("2.9")))
        SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=v2.id))
        back = _recall(v2.id)  # no reason
        assert back.status == S.NHAP
        SaveDraftService(today=TODAY).handle(full_input(back, first.input.price.sell_price_input))
        sent = SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=v2.id))
    assert sent.status == S.DA_DUYET  # same price as v1: approved automatically (BR-35)
    recall = [
        h for h in CostsheetHistoryRepository().of_costsheet(first.costsheet_no) if h.action == HistoryAction.RECALL
    ]
    assert len(recall) == 1 and recall[0].comment == ""
