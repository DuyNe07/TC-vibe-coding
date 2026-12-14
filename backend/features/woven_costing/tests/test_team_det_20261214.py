"""Extension 2026-12-14 "Team Dệt" (BR-188..BR-191): AC-235..AC-241."""

from decimal import Decimal

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.costsheet_dto import (
    CostsheetActionRequest,
    GetCostsheetRequest,
    TcdnDyeingInputDTO,
    TcdnStageInputDTO,
)
from backend.features.woven_costing.dto.department_dto import DocReviewRequest
from backend.features.woven_costing.dto.dyeing_job_dto import CreateDyeingJobRequest
from backend.features.woven_costing.dto.email_dto import SaveMyEmailSettingsRequest
from backend.features.woven_costing.dto.list_dto import ListCostsheetsRequest
from backend.features.woven_costing.models.email import EmailType
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    DyePlant,
    ReportDepartment,
    ReviewDocType,
    SaleForm,
)
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_doc_review_service import GetDocReviewService
from backend.features.woven_costing.services.get_my_email_settings_service import GetMyEmailSettingsService
from backend.features.woven_costing.services.list_costsheets_service import ListCostsheetsService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_my_email_settings_service import SaveMyEmailSettingsService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.tests.helpers import (
    HEAD,
    LEAD_FS1,
    SALES_FS1,
    SO,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
    user,
)
from backend.features.woven_costing.tests.test_department_review_20261202 import _list, _sheet
from backend.features.woven_costing.tests.test_email_20261203 import FakeMailer, account, logs, mail

SALES_DET = user("hai", "SALES", "DET", "NGANH_DET_HCM")
LEAD_DET = user("tho", "TRUONG_TEAM", "DET")
ONLY_DET = user("det_sales", "SALES", "DET")  # no weaving department role
TWO_TEAMS = user("both", "SALES", "FS1", "DET")
WEAVER = user("det1", "NGANH_DET_HCM")
NO_TEAM_TEXT = "Tài khoản của bạn chưa được gán team FS1 / FS2 / Dệt. Liên hệ quản trị viên."


def _det_sheet(who=SALES_DET, submit: bool = True, mailer: FakeMailer | None = None, **changes):  # type: ignore[no-untyped-def]
    with as_user(who):
        created = CreateCostsheetService(today=TODAY).handle(create_request(**changes))
        tcdn = TcdnDyeingInputDTO(dye_material="Poly", color_level="Dark",
                                  extra_stages=[TcdnStageInputDTO(name="Soaping", chemical_price=Decimal(362))])  # fmt: skip
        SaveDraftService(today=TODAY).handle(full_input(created, tcdn_dyeing=tcdn))
        if not submit:
            return created
        return SubmitCostsheetService(today=TODAY, mailer=mailer).handle(
            CostsheetActionRequest(costsheet_id=created.id)
        )


def test_ac235_team_det_creates_every_sale_form_and_two_teams_are_refused() -> None:
    """AC-235 (BR-188, BR-51)."""
    seed_master()
    for form in (SaleForm.WEAVING_JOB, SaleForm.GREIGE, SaleForm.FINISHED):
        with as_user(SALES_DET):
            created = CreateCostsheetService(today=TODAY).handle(create_request(sale_form=form))
        assert created.team == "DET"
    with as_user(TWO_TEAMS), pytest.raises(AppError) as error:
        CreateCostsheetService(today=TODAY).handle(create_request())
    assert NO_TEAM_TEXT in str(error.value)


def test_ac236_teams_do_not_see_each_other_and_lead_det_approves() -> None:
    """AC-236 (BR-188, BR-52, BR-53)."""
    seed_master()
    det = _det_sheet()
    fs1 = _sheet(plant=DyePlant.HCM)
    with as_user(SALES_FS1):
        rows = ListCostsheetsService().handle(ListCostsheetsRequest()).rows
        assert det.costsheet_no not in {r.costsheet_no for r in rows}
        with pytest.raises(AppError) as error:
            GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=det.id))
        assert "Bạn không có quyền xem costsheet này." in str(error.value)
    with as_user(ONLY_DET):
        rows = ListCostsheetsService().handle(ListCostsheetsRequest()).rows
        assert {r.costsheet_no for r in rows} == {det.costsheet_no}
    with as_user(SALES_DET):  # Sales Dệt who also has the weaving department role views (read only) the FS1 sheet
        rows = ListCostsheetsService().handle(ListCostsheetsRequest()).rows
        assert fs1.costsheet_no in {r.costsheet_no for r in rows}
    with as_user(LEAD_DET), pytest.raises(AppError) as error:
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=fs1.id))
    assert "Bạn không có quyền duyệt costsheet này." in str(error.value)
    with as_user(LEAD_FS1), pytest.raises(AppError):
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=det.id))
    with as_user(LEAD_DET):
        approved = ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=det.id))
    assert approved.status == CostsheetStatus.DA_DUYET
    for who in (HEAD, SO):
        other = _det_sheet()
        with as_user(who):
            assert ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=other.id)).status == (
                CostsheetStatus.DA_DUYET
            )


def test_ac237_team_det_sheet_skips_the_weaving_check_but_not_dyeing() -> None:
    """AC-237 (BR-189, BR-125, BR-110)."""
    seed_master()
    det = _det_sheet(dye_plant=DyePlant.TCDN)
    fs1 = _sheet(plant=DyePlant.TCDN)
    weaving = {i.doc_no for i in _list(WEAVER, Department.WEAVING_HCM).items}
    assert fs1.costsheet_no in weaving and det.costsheet_no not in weaving
    dyeing = {i.doc_no for i in _list(user("tcdn1", "NGANH_NHUOM_TCDN"), Department.TCDN).items}
    assert {fs1.costsheet_no, det.costsheet_no} <= dyeing
    with as_user(SALES_DET):
        lines = GetDocReviewService().handle(DocReviewRequest(doc_type=ReviewDocType.COSTSHEET, doc_id=det.id)).lines
    assert lines[-1] == "Dệt HCM – Không cần (team Dệt)" and lines[0].startswith("Nhuộm TCDN")
    with as_user(WEAVER):  # the weaving department still views it
        assert GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=det.id)).costsheet_no == det.costsheet_no


def test_ac238_team_det_does_not_make_dyeing_job_orders() -> None:
    """AC-238 (BR-190)."""
    seed_master()
    with as_user(SALES_DET), pytest.raises(AppError) as error:
        CreateDyeingJobService(today=TODAY).handle(CreateDyeingJobRequest(customer_name="Ichimura Sangyo"))
    assert "Team Dệt không lập phiếu gia công nhuộm." in str(error.value)


def _copy_on(who, on: bool = True) -> None:  # type: ignore[no-untyped-def]
    """The person ticks / unticks "Nhận bản sao khi tôi gửi duyệt" in "Email của tôi" (BR-191)."""
    with as_user(who):
        email = GetMyEmailSettingsService().handle(EmptyRequest()).email
        SaveMyEmailSettingsService().handle(SaveMyEmailSettingsRequest(email=email, copy_on_submit=on))
        assert GetMyEmailSettingsService().handle(EmptyRequest()).copy_on_submit is on


def test_ac239_submitter_gets_a_copy_only_when_switched_on() -> None:
    """AC-239 (BR-191, BR-148)."""
    seed_master()
    for who in (SALES_DET, LEAD_DET, HEAD, LEAD_FS1):
        account(who)
    mailer = FakeMailer()
    first = _det_sheet(mailer=mailer)  # default: switched off -> as before, approvers only
    assert sorted(mailer.sent[-1].to) == sorted([mail("tho"), mail("head")])
    assert first.email_note == "Đã gửi email cho 2 người." and "trưởng team Dệt" in first.message
    _copy_on(SALES_DET)
    sent = _det_sheet(mailer=mailer)
    assert sorted(mailer.sent[-1].to) == sorted([mail("hai"), mail("tho"), mail("head")])
    assert sent.email_note == "Đã gửi email cho 3 người."
    _det_sheet(who=LEAD_DET, mailer=mailer)  # leader submits his own sheet, no copy -> not him (as before)
    assert mailer.sent[-1].to == [mail("head")]
    _copy_on(LEAD_DET)
    _det_sheet(who=LEAD_DET, mailer=mailer)  # leader and submitter at once -> one e-mail to him
    assert sorted(mailer.sent[-1].to) == sorted([mail("tho"), mail("head")])
    _copy_on(SALES_DET, on=False)
    _det_sheet(mailer=mailer)
    assert mail("hai") not in mailer.sent[-1].to


def test_ac239_submitter_without_email_is_skipped() -> None:
    """AC-239: the approvers still get it, the submitter without address is listed as skipped."""
    seed_master()
    account(SALES_DET, with_email=False)
    for who in (LEAD_DET, HEAD):
        account(who)
    _copy_on(SALES_DET)
    mailer = FakeMailer()
    _det_sheet(mailer=mailer)
    assert sorted(mailer.sent[-1].to) == sorted([mail("tho"), mail("head")])
    assert any(s.startswith("Hai (chưa có email)") for s in logs(EmailType.COSTSHEET_WAITING)[0].skipped)


def test_ac240_fs_teams_work_as_before() -> None:
    """AC-240 (regression, BR-51..BR-53): an FS1 sheet keeps its team and the FS1 leader approves it."""
    seed_master()
    fs1 = _sheet(plant=DyePlant.HCM)
    assert fs1.team == "FS1"
    with as_user(LEAD_FS1):
        assert ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=fs1.id)).status == (
            CostsheetStatus.DA_DUYET
        )


def test_ac241_revenue_kind_of_team_det() -> None:
    """AC-241 (BR-121)."""
    kind = RevenueReportBusiness.kind
    assert kind("DET", False, ReportDepartment.TCDN) == "DET"
    assert kind("DET", True, ReportDepartment.HCM) == "DET-GC"
    assert kind("DET", False, ReportDepartment.WEAVING_HCM) == "Hàng CTY"
    assert kind("FS2", False, ReportDepartment.TCDN) == "FS2-FOB"
