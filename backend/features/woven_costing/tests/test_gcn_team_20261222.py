"""Extension 2026-12-22 (c) "Team Gia công nhuộm" (BR-209..BR-211): AC-272..AC-275."""

import pytest

from backend.core.base import UploadedFileDTO
from backend.core.exceptions import AppError, BusinessRuleViolation
from backend.features.woven_costing.dto.dyeing_job_dto import (
    CreateDyeingJobRequest,
    DyeingJobActionRequest,
    GetDyeingJobRequest,
    ListDyeingJobsRequest,
)
from backend.features.woven_costing.dto.dyeing_job_import_dto import DyeingJobFileRequest
from backend.features.woven_costing.models.email import EmailType
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.services.approve_dyeing_job_service import ApproveDyeingJobService
from backend.features.woven_costing.services.copy_dyeing_job_service import CopyDyeingJobService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.get_dyeing_job_service import GetDyeingJobService
from backend.features.woven_costing.services.list_dyeing_jobs_service import ListDyeingJobsService
from backend.features.woven_costing.services.preview_dyeing_job_import_service import PreviewDyeingJobImportService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.tests.helpers import (
    HEAD,
    LEAD_FS1,
    SALES_FS1,
    SO,
    TODAY,
    as_user,
    create_request,
    seed_master,
    user,
)
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, account, logs

SALES_GCN = user("gcn_sales", "SALES", "GCN")
LEAD_GCN = user("gcn_lead", "TRUONG_TEAM", "GCN")
SO_GCN = user("gcn_so", "SO", "GCN")
FS1_GCN = user("fs1_gcn", "SALES", "FS1", "GCN")
SALES_DET = user("det_only", "SALES", "DET")
BR210 = "Từ 22/12/2026 phiếu gia công nhuộm do team Gia công nhuộm lập. Liên hệ quản trị viên nếu bạn cần lập phiếu."
BR211 = "Team Gia công nhuộm chỉ lập phiếu gia công nhuộm."
JOB = CreateDyeingJobRequest(customer_name="Ichimura Sangyo")


def _create(who):  # type: ignore[no-untyped-def]
    with as_user(who):
        return CreateDyeingJobService(today=TODAY).handle(JOB)


def _refused(action, text: str) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(BusinessRuleViolation) as caught:
        action()
    assert text in str(caught.value)


def _can_create(who) -> bool:  # type: ignore[no-untyped-def]
    with as_user(who):
        return ListDyeingJobsService().handle(ListDyeingJobsRequest()).can_create


def test_ac272_team_gcn_makes_job_orders_and_its_lead_approves() -> None:
    """AC-272 (BR-209, BR-52, BR-53, BR-148)."""
    seed_master()
    for who in (SALES_GCN, LEAD_GCN, LEAD_FS1, HEAD):
        account(who)
    mailer = FakeMailer()
    created = _create(SALES_GCN)
    assert created.team == "GCN"
    with as_user(SALES_GCN):
        assert CopyDyeingJobService(today=TODAY).handle(DyeingJobActionRequest(job_id=created.id)).team == "GCN"
        SaveDyeingJobService().handle(_typed(created))
        SubmitDyeingJobService(mailer=mailer).handle(DyeingJobActionRequest(job_id=created.id))
    waiting = logs(EmailType.JOB_WAITING)[0]
    assert "gcn_lead" in waiting.to_users and "lead1" not in waiting.to_users
    with as_user(LEAD_FS1):
        with pytest.raises(AppError):
            GetDyeingJobService().handle(GetDyeingJobRequest(job_id=created.id))
        with pytest.raises(AppError):
            ApproveDyeingJobService().handle(DyeingJobActionRequest(job_id=created.id))
    with as_user(LEAD_GCN):
        approved = ApproveDyeingJobService(mailer=mailer).handle(DyeingJobActionRequest(job_id=created.id))
    assert approved.status == CostsheetStatus.DA_DUYET
    assert _can_create(SALES_GCN) and _can_create(LEAD_GCN)


def test_ac273_fs_starts_no_new_job_order_once_the_team_gcn_has_a_member() -> None:
    """AC-273 (BR-210): refused to create / copy / upload; the old job orders of FS are still theirs."""
    seed_master()
    old = _create(SALES_FS1)  # made before anyone joined the team Gia công nhuộm
    assert _can_create(SALES_FS1)
    account(SALES_GCN)
    assert not _can_create(SALES_FS1) and not _can_create(LEAD_FS1)
    _refused(lambda: _create(SALES_FS1), BR210)
    with as_user(SALES_FS1):
        _refused(lambda: CopyDyeingJobService(today=TODAY).handle(DyeingJobActionRequest(job_id=old.id)), BR210)
        upload = DyeingJobFileRequest(file=UploadedFileDTO(filename="ngc.xlsx", content=b"x"))
        _refused(lambda: PreviewDyeingJobImportService(today=TODAY).handle(upload), BR210)
        listed = ListDyeingJobsService().handle(ListDyeingJobsRequest())
        assert old.id in [r.id for r in listed.rows]
        SaveDyeingJobService().handle(_typed(old))  # the old draft is still worked on and submitted
        sent = SubmitDyeingJobService(mailer=FakeMailer()).handle(DyeingJobActionRequest(job_id=old.id))
    assert sent.status == CostsheetStatus.CHO_DUYET
    with as_user(LEAD_FS1):
        assert (
            ApproveDyeingJobService().handle(DyeingJobActionRequest(job_id=old.id)).status == CostsheetStatus.DA_DUYET
        )


def test_ac274_team_gcn_makes_no_costsheet() -> None:
    """AC-274 (BR-211); with the SO role the costsheet belongs to team "SO"."""
    seed_master()
    with as_user(SALES_GCN):
        _refused(lambda: CreateCostsheetService(today=TODAY).handle(create_request()), BR211)
    with as_user(SO_GCN):
        assert CreateCostsheetService(today=TODAY).handle(create_request()).team == "SO"


def test_ac275_old_rules_still_hold() -> None:
    """AC-275 (BR-51, BR-188, BR-190): no GCN account -> FS as before; SO always; Dệt never; two teams never."""
    seed_master()
    assert _create(SALES_FS1).team == "FS1"
    with as_user(SALES_FS1):
        assert CreateCostsheetService(today=TODAY).handle(create_request()).team == "FS1"
    account(SALES_GCN)
    assert _create(SO).team == "SO" and _can_create(SO)
    _refused(lambda: _create(SALES_DET), "Team Dệt không lập phiếu gia công nhuộm.")
    assert not _can_create(SALES_DET)
    _refused(lambda: _create(FS1_GCN), "chưa được gán team")
    with as_user(FS1_GCN):
        _refused(lambda: CreateCostsheetService(today=TODAY).handle(create_request()), "chưa được gán team")
    with as_user(SALES_FS1):
        assert CreateCostsheetService(today=TODAY).handle(create_request()).team == "FS1"  # 6a: costsheets unchanged
