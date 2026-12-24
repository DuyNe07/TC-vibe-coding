"""Extension 2026-12-24: filters, averages and low GP confirmation of the approval tables (UC-109, UC-110,
BR-218..BR-221): AC-285..AC-292."""

from decimal import Decimal
from typing import Any

import pytest

from backend.core.exceptions import AppError
from backend.features.woven_costing.business.approval_business import ApprovalBusiness
from backend.features.woven_costing.business.approval_table_business import ApprovalTableBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, GetCostsheetRequest
from backend.features.woven_costing.dto.dyeing_job_dto import (
    CreateDyeingJobRequest,
    DyeingJobActionRequest,
    GetDyeingJobRequest,
)
from backend.features.woven_costing.dto.language_dto import AppLanguage
from backend.features.woven_costing.dto.list_dto import (
    ApprovalFilter,
    AverageApprovalsRequest,
    BulkApproveRequest,
    FilterApprovalsRequest,
    TaskRowDTO,
)
from backend.features.woven_costing.models.approval import ApprovalItem
from backend.features.woven_costing.models.enums import CostsheetStatus, HistoryAction
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.approve_costsheets_service import ApproveCostsheetsService
from backend.features.woven_costing.services.approve_dyeing_job_service import ApproveDyeingJobService
from backend.features.woven_costing.services.approve_dyeing_jobs_service import ApproveDyeingJobsService
from backend.features.woven_costing.services.average_approvals_service import AverageApprovalsService
from backend.features.woven_costing.services.copy_costsheet_service import CopyCostsheetService
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.filter_approvals_service import FilterApprovalsService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_dyeing_job_service import GetDyeingJobService
from backend.features.woven_costing.services.new_version_service import NewVersionService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.tests.helpers import LEAD_FS1, SALES_FS1, TODAY, as_user, seed_master
from backend.features.woven_costing.tests.test_bulk_approve_20261127 import _group, _submitted
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed

D = Decimal
S = CostsheetStatus
RATE = D(26000)
REASON = "Khách chiến lược"


def _set_gp(costsheet_id: str, gp_pct: str, *, gp_below: bool, op_below: bool = False) -> None:
    """Gives a waiting costsheet the margins of the example (threshold 15%)."""
    repo = CostsheetRepository()
    sheet = repo.get(costsheet_id)
    assert sheet is not None
    result = sheet.result.model_copy(
        update={"gp_pct": D(gp_pct), "gp_threshold": D("0.15"), "gp_below": gp_below, "op_below": op_below}
    )
    repo.update(sheet.model_copy(update={"result": result}))


def _waiting(gp_pct: str, *, gp_below: bool, op_below: bool = False) -> str:
    sheet_id = _submitted().id
    _set_gp(sheet_id, gp_pct, gp_below=gp_below, op_below=op_below)
    return sheet_id


def _stored(costsheet_id: str) -> Any:
    sheet = CostsheetRepository().get(costsheet_id)
    assert sheet is not None
    return sheet


def _comments(costsheet_no: str) -> list[str]:
    return [
        h.comment for h in CostsheetHistoryRepository().of_costsheet(costsheet_no) if h.action == HistoryAction.APPROVE
    ]


def _job(**line: Any) -> str:
    with as_user(SALES_FS1):
        created = CreateDyeingJobService(today=TODAY).handle(CreateDyeingJobRequest(customer_name="Ichimura Sangyo"))
        SaveDyeingJobService().handle(_typed(created, **line))
        SubmitDyeingJobService().handle(DyeingJobActionRequest(job_id=created.id))
    return created.id


def _row(no: str, sales: str, team: str, oc: str, *names: str) -> TaskRowDTO:
    return TaskRowDTO(costsheet_id=no, costsheet_no=no, sales_name=sales, team=team, oc_nos=[oc] if oc else [],
                      item_names=list(names))  # fmt: skip


def _filter(rows: list[TaskRowDTO], **wanted: Any) -> list[str | None]:
    request = FilterApprovalsRequest(rows=rows, wanted=ApprovalFilter(**wanted))
    return [r.costsheet_no for r in FilterApprovalsService().handle(request).rows]


def _usd(label: str, meters: int, sell: str, cogs: str, op: str, rate: Decimal = RATE) -> ApprovalItem:
    return ApprovalItem(id=label, label=label, meters=D(meters), rate=rate, sell=D(sell) * rate, cogs=D(cogs) * rate,
                        gp=(D(sell) - D(cogs)) * rate, op=D(op) * rate)  # fmt: skip


def test_ac285_filters() -> None:
    """AC-285 (BR-218)."""
    rows = [
        _row("A", "An", "FS1", "KDV20-GC-8643", "J100", "TC34/1 + DTY75D"),
        _row("B", "Binh", "FS2", "KDV20-EX-0001", "J200", "CVC Twill"),
        _row("C", "An", "FS2", "", "K300", "Poly Oxford"),
    ]
    with as_user(LEAD_FS1):
        assert _filter(rows) == ["A", "B", "C"]
        assert _filter(rows, sales=["An"]) == ["A", "C"]
        assert _filter(rows, sales=["An", "Binh"], teams=["FS2"]) == ["B", "C"]
        assert _filter(rows, oc_no="  gc-86 ") == ["A"]
        assert _filter(rows, name="j2") == ["B"]  # part of the fabric code
        assert _filter(rows, name="oxford") == ["C"]  # part of the fabric name
        assert _filter(rows, sales=["An"], name="twill") == []


def test_ac286_averages_are_weighted_by_metres() -> None:
    """AC-286 (BR-219): the numbers of the document."""
    business = ApprovalTableBusiness()
    a = _usd("A", 10_000, "2.50", "2.00", "0.30")
    b = _usd("B", 2_000, "3.00", "2.70", "0.05", rate=D(25000))  # every sheet has its own rate
    both = business.average([a, b])
    assert (both.count, both.meters) == (2, D(12000))
    assert [round(v, 4) for v in (both.sell, both.cogs, both.gp, both.op)] == [
        D("2.5833"), D("2.1167"), D("0.4667"), D("0.2583")]  # fmt: skip
    assert (round(both.gp_pct, 4), round(both.op_pct, 4)) == (D("0.1806"), D("0.1000"))
    one = business.average([a])
    assert (one.sell, one.cogs, one.gp, one.gp_pct, one.op, one.op_pct) == (
        D("2.5"), D("2"), D("0.5"), D("0.2"), D("0.3"), D("0.12"))  # fmt: skip


def test_ac287_sheets_without_enough_figures_are_left_out() -> None:
    """AC-287 (BR-219): no rate, no metres or not calculated."""
    business = ApprovalTableBusiness()
    a = _usd("A", 10_000, "2.50", "2.00", "0.30")
    bad = [
        a.model_copy(update={"id": "B", "label": "B", "rate": D(0)}),
        a.model_copy(update={"id": "C", "label": "C", "meters": None}),
        a.model_copy(update={"id": "D", "label": "D", "gp": None}),
    ]
    average = business.average([a, *bad])
    assert average.sell == D("2.5") and average.count == 4 and average.meters == D(10000)
    assert business.left_out_text(average) == "3 phiếu chưa đủ số để tính trung bình: B, C, D."
    assert business.left_out_text(business.average([a])) == ""
    assert business.average([bad[0]]).meters == 0


def test_ac287_average_of_a_real_row_is_the_typed_price() -> None:
    """AC-287: Avg FOB = the sell price of the sheet, whatever the price type and freight."""
    seed_master()
    sheet = _stored(_submitted().id)
    with as_user(LEAD_FS1):
        rows = _group("approve").rows
        average = AverageApprovalsService().handle(AverageApprovalsRequest(rows=rows)).average
    assert round(average.sell, 6) == round(sheet.price.sell_price_input, 6)
    assert round(average.gp, 6) == round(sheet.result.gp / sheet.exchange_rate, 6)
    assert round(average.op_pct, 6) == round(sheet.result.op_pct, 6)
    assert rows[0].item_names == [sheet.tcfno, sheet.fabric_snapshot.fabric_name]


def test_ac288_one_costsheet_below_the_threshold() -> None:
    """AC-288 (BR-220, BR-221)."""
    seed_master()
    sheet_id = _waiting("0.125", gp_below=True)
    label = _stored(sheet_id).label
    with as_user(LEAD_FS1):
        with pytest.raises(AppError) as refused:
            ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=sheet_id, gp_warned=False))
        assert refused.value.message == (
            f"Không duyệt được {label}: GP% (12,5%) thấp hơn ngưỡng 15%, cần xác nhận duyệt."
        )
        assert _stored(sheet_id).status == S.CHO_DUYET
        done = ApproveCostsheetService().handle(
            CostsheetActionRequest(costsheet_id=sheet_id, gp_warned=True, reason=f" {REASON} ")
        )
        seen = GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet_id)).gp_confirmation
    assert done.status == S.DA_DUYET and seen is not None and seen == done.gp_confirmation
    assert (seen.confirmed_by, seen.gp_pct, seen.gp_threshold, seen.reason) == (
        "lead1", D("0.125"), D("0.15"), REASON)  # fmt: skip
    assert _comments(done.costsheet_no) == [f"Xác nhận duyệt GP dưới ngưỡng: GP% 12,5% < 15%. Lý do: {REASON}"]


def test_ac288_new_version_and_copy_do_not_carry_the_record() -> None:
    """BR-221: the record belongs to the approved version only."""
    seed_master()
    sheet_id = _waiting("0.125", gp_below=True)
    with as_user(LEAD_FS1):
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=sheet_id, gp_warned=True))
    with as_user(SALES_FS1):
        version = NewVersionService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=sheet_id))
        copy = CopyCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=sheet_id))
    assert version.gp_confirmation is None and copy.gp_confirmation is None
    assert _stored(sheet_id).gp_confirmation is not None


def test_ac289_only_the_low_one_of_three_is_recorded() -> None:
    """AC-289 (BR-102, BR-221)."""
    seed_master()
    low = _waiting("0.125", gp_below=True)
    good = [_waiting("0.2", gp_below=False) for _ in range(2)]
    with as_user(LEAD_FS1):
        result = ApproveCostsheetsService().handle(
            BulkApproveRequest(ids=[low, *good], warned_ids=[low], reason=REASON)
        )
    assert len(result.approved) == 3 and result.failed == []
    kept = _stored(low)
    assert kept.gp_confirmation.reason == REASON
    assert _comments(kept.costsheet_no) == [f"Xác nhận duyệt GP dưới ngưỡng: GP% 12,5% < 15%. Lý do: {REASON}"]
    for sheet_id in good:
        sheet = _stored(sheet_id)
        assert sheet.gp_confirmation is None and _comments(sheet.costsheet_no) == [""]


def test_ac290_a_sheet_that_became_low_meanwhile_is_refused() -> None:
    """AC-290 (BR-220): not in the warning the approver saw -> refused, the others approved."""
    seed_master()
    changed, good = _waiting("0.2", gp_below=False), _waiting("0.2", gp_below=False)
    _set_gp(changed, "0.1", gp_below=True)
    with as_user(LEAD_FS1):
        result = ApproveCostsheetsService().handle(BulkApproveRequest(ids=[changed, good], warned_ids=[]))
    assert result.approved == [_stored(good).label]
    assert result.failed == [
        f"Không duyệt được {_stored(changed).label}: GP% (10%) thấp hơn ngưỡng 15%, cần xác nhận duyệt."
    ]
    assert _stored(changed).status == S.CHO_DUYET


def test_ac291_dyeing_jobs() -> None:
    """AC-291 (BR-218..BR-221): filter values, averages, one and many."""
    seed_master()
    one, many = _job(job_price_vnd=D(100)), _job(job_price_vnd=D(100))
    good = _job(job_price_vnd=D(100_000))
    repo = DyeingJobRepository()
    with as_user(LEAD_FS1):
        rows = _group("job_approve").rows
        assert _filter(rows, oc_no="8643", name="safm001", teams=["FS1"]) == [r.costsheet_no for r in rows]
        assert _filter(rows, name="không có") == []
        average = AverageApprovalsService().handle(AverageApprovalsRequest(rows=rows)).average
        jobs = [repo.get(i) for i in (one, many, good)]
        revenue = sum((j.result.total_revenue / j.exchange_rate for j in jobs if j), D(0))
        assert average.count == 3 and average.meters == D(7404) * 3
        assert round(average.sell, 6) == round(revenue / average.meters, 6)

        with pytest.raises(AppError) as refused:
            ApproveDyeingJobService().handle(DyeingJobActionRequest(job_id=one, gp_warned=False))
        assert "thấp hơn ngưỡng" in refused.value.message and "cần xác nhận duyệt." in refused.value.message
        done = ApproveDyeingJobService().handle(DyeingJobActionRequest(job_id=one, gp_warned=True, reason=REASON))
        assert done.gp_confirmation is not None and done.gp_confirmation.reason == REASON
        result = ApproveDyeingJobsService().handle(BulkApproveRequest(ids=[many, good], warned_ids=[]))
        assert len(result.approved) == 1 and len(result.failed) == 1
        ApproveDyeingJobsService().handle(BulkApproveRequest(ids=[many], warned_ids=[many]))
        low = GetDyeingJobService().handle(GetDyeingJobRequest(job_id=many))
        fine = GetDyeingJobService().handle(GetDyeingJobRequest(job_id=good))
    assert low.status == S.DA_DUYET and low.gp_confirmation is not None
    assert fine.status == S.DA_DUYET and fine.gp_confirmation is None


def test_ac292_at_or_above_the_threshold_nothing_changes() -> None:
    """AC-292 (BR-28, BR-53, BR-102): at the threshold / only OP below -> approved as before, no record."""
    seed_master()
    equal = _waiting("0.15", gp_below=False)
    op_only = _waiting("0.2", gp_below=False, op_below=True)
    with as_user(LEAD_FS1):
        first = ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=equal, gp_warned=False))
        result = ApproveCostsheetsService().handle(BulkApproveRequest(ids=[op_only], warned_ids=[]))
    assert first.status == S.DA_DUYET and first.gp_confirmation is None
    assert len(result.approved) == 1 and _stored(op_only).gp_confirmation is None


def test_ac292_documents_stored_before_have_no_record() -> None:
    """AC-292: a costsheet stored without the new cell opens as before."""
    seed_master()
    old = _stored(_submitted().id)
    data = old.model_dump()
    data.pop("gp_confirmation")
    assert type(old).model_validate(data).gp_confirmation is None
    assert ApprovalBusiness().confirm_low_gp(old, None, "lead1", "Lead1", None) is None


def test_new_texts_have_an_english_version() -> None:
    """BR-177: the texts of UC-109 / UC-110."""
    english = TranslationBusiness(AppLanguage.EN)
    assert english.text("1 trong 3 phiếu có GP dưới ngưỡng.") == "1 of 3 documents have GP below threshold."
    assert english.text("2 phiếu chưa đủ số để tính trung bình: A, B.") == (
        "2 documents do not have enough figures for the average: A, B."
    )
    refused = "Không duyệt được CS-1 v1: GP% (12,5%) thấp hơn ngưỡng 15%, cần xác nhận duyệt."
    assert english.text(refused) == (
        "Could not approve CS-1 v1: GP% (12.5%) is below the threshold 15%, approval must be confirmed."
    )
    assert english.text("Có phiếu GP dưới ngưỡng") == "Documents with GP below threshold"
