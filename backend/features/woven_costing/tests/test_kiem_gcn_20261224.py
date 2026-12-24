"""Extension 2026-12-24 (b) "Kiêm gia công nhuộm" (BR-222, BR-223): AC-293..AC-297."""

import pytest

from backend.core.base import UploadedFileDTO
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, GetCostsheetRequest
from backend.features.woven_costing.dto.dyeing_job_dto import (
    DyeingJobActionRequest,
    GetDyeingJobRequest,
    ListDyeingJobsRequest,
)
from backend.features.woven_costing.dto.dyeing_job_import_dto import DyeingJobFileRequest
from backend.features.woven_costing.dto.language_dto import AppLanguage
from backend.features.woven_costing.models.access import ROLE_LABELS
from backend.features.woven_costing.models.email import EmailType
from backend.features.woven_costing.models.enums import CostsheetStatus, RoleCode
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.approve_dyeing_job_service import ApproveDyeingJobService
from backend.features.woven_costing.services.copy_dyeing_job_service import CopyDyeingJobService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_dyeing_job_service import GetDyeingJobService
from backend.features.woven_costing.services.list_dyeing_jobs_service import ListDyeingJobsService
from backend.features.woven_costing.services.preview_dyeing_job_import_service import PreviewDyeingJobImportService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.tests.helpers import (
    HEAD,
    LEAD_FS1,
    SALES_FS1,
    TODAY,
    as_user,
    create_request,
    seed_master,
    user,
)
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, account, logs
from backend.features.woven_costing.tests.test_gcn_team_20261222 import (
    BR210,
    BR211,
    FS1_GCN,
    LEAD_GCN,
    SALES_DET,
    SALES_GCN,
    _can_create,
    _create,
    _refused,
)
from backend.features.woven_costing.tests.test_gp_confirm_20261224 import _submitted

BOTH = user("both1", "SALES", "FS1", "KIEM_GCN")
LEAD_BOTH = user("both_lead", "TRUONG_TEAM", "FS1", "KIEM_GCN")
SALES_FS2 = user("fs2_only", "SALES", "FS2")
NO_TEAM = "Tài khoản của bạn chưa được gán team FS1 / FS2 / Dệt. Liên hệ quản trị viên."


def _costsheet(who):  # type: ignore[no-untyped-def]
    with as_user(who):
        return CreateCostsheetService(today=TODAY).handle(create_request())


def test_ac293_one_account_makes_costsheets_and_job_orders() -> None:
    """AC-293 (BR-222, BR-51)."""
    seed_master()
    assert ROLE_LABELS[RoleCode.KIEM_GCN] == "Kiêm gia công nhuộm"
    old = _create(user("both1", "SALES", "FS1"))  # before the new role
    assert old.team == "FS1"
    account(SALES_GCN)
    assert _can_create(BOTH)
    assert _costsheet(BOTH).team == "FS1"
    assert _create(BOTH).team == "GCN"
    with as_user(BOTH):
        assert CopyDyeingJobService(today=TODAY).handle(DyeingJobActionRequest(job_id=old.id)).team == "GCN"
        assert GetDyeingJobService().handle(GetDyeingJobRequest(job_id=old.id)).team == "FS1"
        upload = DyeingJobFileRequest(file=UploadedFileDTO(filename="ngc.xlsx", content=b"x"))
        with pytest.raises(AppError) as unreadable:  # past the team check: only the file itself is refused
            PreviewDyeingJobImportService(today=TODAY).handle(upload)
    assert BR210 not in str(unreadable.value) and "team" not in str(unreadable.value)


def test_ac294_reads_the_job_orders_of_the_team_gcn_only() -> None:
    """AC-294 (BR-222, BR-52, BR-31)."""
    seed_master()
    other = _create(SALES_GCN)
    fs1, fs2 = _costsheet(SALES_FS1), _costsheet(SALES_FS2)
    with as_user(BOTH):
        listed = ListDyeingJobsService().handle(ListDyeingJobsRequest())
        assert other.id in [r.id for r in listed.rows]
        assert GetDyeingJobService().handle(GetDyeingJobRequest(job_id=other.id)).team == "GCN"
        with pytest.raises(AppError):
            SaveDyeingJobService().handle(_typed(other))
        assert GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=fs1.id)).team == "FS1"
        with pytest.raises(AppError):
            GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=fs2.id))
    with as_user(SALES_FS1), pytest.raises(AppError):
        GetDyeingJobService().handle(GetDyeingJobRequest(job_id=other.id))


def test_ac295_approval_stays_with_the_leader_of_the_team_gcn() -> None:
    """AC-295 (BR-222, BR-53, BR-217)."""
    seed_master()
    for who in (BOTH, LEAD_BOTH, LEAD_GCN, LEAD_FS1, HEAD):
        account(who)
    job = _create(BOTH)
    with as_user(BOTH):
        SaveDyeingJobService().handle(_typed(job))
        SubmitDyeingJobService(mailer=FakeMailer()).handle(DyeingJobActionRequest(job_id=job.id))
    waiting = logs(EmailType.JOB_WAITING)[0]
    assert "gcn_lead" in waiting.to_users
    assert "lead1" not in waiting.to_users and "both_lead" not in waiting.to_users
    assert _create(LEAD_BOTH).team == "GCN"
    sheet = _submitted()
    with as_user(LEAD_BOTH):
        with pytest.raises(AppError):
            ApproveDyeingJobService().handle(DyeingJobActionRequest(job_id=job.id))
        approved = ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=sheet.id))
        assert approved.status == CostsheetStatus.DA_DUYET
    with as_user(LEAD_GCN):
        done = ApproveDyeingJobService(mailer=FakeMailer()).handle(DyeingJobActionRequest(job_id=job.id))
    assert done.status == CostsheetStatus.DA_DUYET


def test_ac296_two_teams_are_named_in_the_message() -> None:
    """AC-296 (BR-223), also in English (BR-177)."""
    seed_master()
    named = "tick 2 team cùng lúc (Team FS1, Team Gia công nhuộm)"
    for action in (lambda: _costsheet(FS1_GCN), lambda: _create(FS1_GCN)):
        _refused(action, named)
        _refused(action, NO_TEAM)
        _refused(action, 'tick thêm "Kiêm gia công nhuộm"')
    for who, shown in ((FS1_GCN, True), (SALES_FS1, False), (BOTH, False), (user("nobody", "SALES"), False)):
        with as_user(who):  # Screen 8 says it too: its create buttons are hidden
            assert (named in ListDyeingJobsService().handle(ListDyeingJobsRequest()).team_problem) is shown
    with pytest.raises(AppError) as plain:
        _costsheet(user("nobody", "SALES"))
    assert "cùng lúc" not in str(plain.value) and NO_TEAM in str(plain.value)
    with pytest.raises(AppError) as two:
        _create(FS1_GCN)
    assert "2 teams at the same time" in TranslationBusiness(AppLanguage.EN).text(str(two.value.message))


def test_ac297_old_rules_still_hold() -> None:
    """AC-297 (BR-190, BR-210, BR-211)."""
    seed_master()
    account(SALES_GCN)
    _refused(lambda: _create(SALES_FS1), BR210)
    det = user("det_both", "SALES", "DET", "KIEM_GCN")
    for who in (SALES_DET, det):
        _refused(lambda who=who: _create(who), "Team Dệt không lập phiếu gia công nhuộm.")  # type: ignore[misc]
    gcn = user("gcn_both", "SALES", "GCN", "KIEM_GCN")
    for who in (SALES_GCN, gcn):
        _refused(lambda who=who: _costsheet(who), BR211)  # type: ignore[misc]
    access = AccessBusiness()
    assert access.job_team(user("so_only", "SO", "KIEM_GCN")) == "SO"
    assert access.job_team(user("so_fs", "SO", "FS1", "KIEM_GCN")) == "GCN"
    assert access.job_team(user("none", "SALES", "KIEM_GCN")) is None
