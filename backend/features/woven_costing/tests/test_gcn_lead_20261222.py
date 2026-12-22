"""Extension 2026-12-22 (e) "Trưởng team Gia công nhuộm duyệt mọi phiếu gia công" (BR-217): AC-284."""

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, GetCostsheetRequest
from backend.features.woven_costing.dto.dyeing_job_dto import DyeingJobActionRequest, GetDyeingJobRequest
from backend.features.woven_costing.models.email import EmailType
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.approve_dyeing_job_service import ApproveDyeingJobService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_dyeing_job_service import GetDyeingJobService
from backend.features.woven_costing.services.list_my_tasks_service import ListMyTasksService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.tests.helpers import SALES_FS1, as_user, seed_master
from backend.features.woven_costing.tests.test_department_review_20261202 import _sheet
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, account, logs
from backend.features.woven_costing.tests.test_gcn_team_20261222 import LEAD_GCN, _create


def _waiting(code: str) -> list[str]:
    with as_user(LEAD_GCN):
        tasks = ListMyTasksService().handle(EmptyRequest())
    return [r.costsheet_id or "" for g in tasks.groups if g.code == code for r in g.rows]


def test_ac284_gcn_lead_approves_every_dyeing_job_but_no_costsheet() -> None:
    """AC-284 (BR-217, BR-53)."""
    seed_master()
    job = _create(SALES_FS1)  # an FS1 job order, made before the team Gia công nhuộm existed
    account(LEAD_GCN)
    with as_user(SALES_FS1):
        SaveDyeingJobService().handle(_typed(job))
        SubmitDyeingJobService(mailer=FakeMailer()).handle(DyeingJobActionRequest(job_id=job.id))
    assert "gcn_lead" in logs(EmailType.JOB_WAITING)[0].to_users
    sheet = _sheet()  # an FS1 costsheet waiting for approval
    assert job.id in _waiting("job_approve") and sheet.id not in _waiting("approve")
    with as_user(LEAD_GCN):
        assert GetDyeingJobService().handle(GetDyeingJobRequest(job_id=job.id)).id == job.id
        with pytest.raises(AppError):
            GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet.id))
        with pytest.raises(AppError):
            ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=sheet.id))
        approved = ApproveDyeingJobService().handle(DyeingJobActionRequest(job_id=job.id))
    assert approved.status == CostsheetStatus.DA_DUYET
