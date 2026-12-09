"""Extension 2026-12-09: one OC per costsheet (BR-169), "Lưu OC" closes the order (BR-170), revenue report choice and
requests (BR-171, BR-172), outside greige price in VND / USD (BR-175), "OC trùng" filter (BR-176), draft OC kept."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from backend.core.exceptions import BusinessRuleViolation
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.costsheet_dto import (
    CostsheetActionRequest,
    CostsheetResponse,
    GetCostsheetRequest,
    SaveOcRequest,
)
from backend.features.woven_costing.dto.department_dto import (
    CreateRequestItemDTO,
    CreateRequestsRequest,
    Department,
    RequestKind,
)
from backend.features.woven_costing.dto.list_dto import ListCostsheetsRequest
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest
from backend.features.woven_costing.models.enums import (
    CostsheetAction,
    CostsheetStatus,
    Currency,
    HistoryAction,
    ReportDepartment,
    SaleForm,
)
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.calculate_costsheet_service import CalculateCostsheetService
from backend.features.woven_costing.services.cancel_costsheet_service import CancelCostsheetService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.create_sales_requests_service import CreateSalesRequestsService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_revenue_report_service import GetRevenueReportService
from backend.features.woven_costing.services.list_costsheets_service import ListCostsheetsService
from backend.features.woven_costing.services.recalculate_revenue_report_service import (
    RecalculateRevenueReportService,
)
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_oc_service import SaveOcService
from backend.features.woven_costing.services.save_revenue_report_service import SaveRevenueReportService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.tests.helpers import (
    LEAD_FS1,
    SALES_FS1,
    SO,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
)
from backend.features.woven_costing.tests.test_department_review_20261202 import TCDN, _oc, _sheet
from backend.features.woven_costing.tests.test_revenue_report_20261202 import _approved, _file

D = Decimal
OC_X = "KDV10-SX-LO-0726-6564.1"
OC_Y = "KDV10-SX-LO-0726-6565.1"


def _draft(**changes: object) -> CostsheetResponse:
    with as_user(SALES_FS1):
        created = CreateCostsheetService(today=TODAY).handle(create_request())
        return SaveDraftService(today=TODAY).handle(full_input(created, **changes))


def _get(sheet_id: str) -> CostsheetResponse:
    with as_user(SALES_FS1):
        return GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet_id))


def test_ac201_ac202_ac203_one_oc_per_costsheet() -> None:
    """AC-201..AC-203 (BR-169)."""
    seed_master()
    a = _draft(oc_no=OC_X)
    b = _draft()
    held = (
        f"OC {OC_X} đang thuộc costsheet {a.costsheet_no} (Nháp, Sales {a.sales_name}). Mỗi OC chỉ được ở 1 costsheet."
    )
    with as_user(SALES_FS1):
        with pytest.raises(BusinessRuleViolation) as taken:
            SaveOcService().handle(SaveOcRequest(costsheet_id=b.id, oc_no=OC_X))
        assert taken.value.message == held
        with pytest.raises(BusinessRuleViolation) as created:  # AC-203: no costsheet is made
            CreateCostsheetService(today=TODAY).handle(create_request(oc_no=OC_X))
        assert created.value.message == held
    assert _get(b.id).input.oc_no == ""
    with as_user(SALES_FS1):  # AC-202: the same costsheet keeps its OC; a cancelled one frees it
        assert SaveOcService().handle(SaveOcRequest(costsheet_id=a.id, oc_no=OC_X)).input.oc_no == OC_X
        CancelCostsheetService().handle(CostsheetActionRequest(costsheet_id=a.id, reason="Khách hủy"))
        assert SaveOcService().handle(SaveOcRequest(costsheet_id=b.id, oc_no=OC_X)).input.oc_no == OC_X


def test_ac204_ac206_approval_closes_the_order_and_save_oc_on_draft() -> None:
    """AC-204 (BR-170 b), AC-206 (BR-170 d): no "Chốt đơn" button; a draft keeps its status when the OC is saved."""
    seed_master()
    draft = _draft()
    with as_user(SALES_FS1):
        kept = SaveOcService().handle(SaveOcRequest(costsheet_id=draft.id, oc_no=OC_X))
        assert kept.status == CostsheetStatus.NHAP
        sent = SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=draft.id))
    with as_user(LEAD_FS1):
        done = ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=sent.id))
    assert done.status == CostsheetStatus.DA_CHOT_DON
    actions = [h.action for h in CostsheetHistoryRepository().of_costsheet(done.costsheet_no)]
    assert HistoryAction.APPROVE in actions and actions.count(HistoryAction.CLOSE_ORDER) == 1
    assert CostsheetAction.CLOSE_ORDER not in done.allowed_actions
    assert CostsheetAction.CANCEL not in done.allowed_actions
    with as_user(SALES_FS1):
        moved = SaveOcService().handle(SaveOcRequest(costsheet_id=done.id, oc_no=OC_Y))
        assert moved.input.oc_no == OC_Y and moved.status == CostsheetStatus.DA_CHOT_DON


def test_ac205_closed_elsewhere_stays_approved_with_a_notice() -> None:
    """AC-205 (BR-170 c): data saved before the rule, the OC already closed on another costsheet."""
    seed_master()
    a = _draft()
    with as_user(SALES_FS1):
        sent = SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=a.id))
    b = _draft()
    repository = CostsheetRepository()
    stored = repository.get(b.id)
    repository.update(stored.model_copy(update={"oc_no": OC_X, "status": CostsheetStatus.DA_CHOT_DON}))
    stored = repository.get(sent.id)
    repository.update(stored.model_copy(update={"oc_no": OC_X}))
    with as_user(LEAD_FS1):
        done = ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=sent.id))
    assert done.status == CostsheetStatus.DA_DUYET
    assert _get(done.id).oc_notice == f"OC {OC_X} đã được chốt ở costsheet {b.costsheet_no}, hãy sửa OC."


def test_draft_oc_kept_when_the_page_recalculates() -> None:
    """Fix 2026-12-09: the OC typed on a draft is not emptied by the automatic calculation."""
    seed_master()
    draft = _draft()
    with as_user(SALES_FS1):
        shown = CalculateCostsheetService(today=TODAY).handle(full_input(draft, oc_no=OC_X))
    assert shown.input.oc_no == OC_X


def test_ac214_greige_price_in_usd() -> None:
    """AC-214 (BR-175): USD x the costsheet rate; an old costsheet (no typed value) keeps its đ/m price."""
    seed_master()
    with as_user(SALES_FS1):
        created = CreateCostsheetService(today=TODAY).handle(
            create_request(sale_form=SaleForm.DYED, greige_buy_currency=Currency.USD, greige_buy_input=D("0.8"))
        )
    assert created.input.greige_buy_currency == Currency.USD and created.input.greige_buy_input == D("0.8")
    assert created.input.greige_buy_price == D(20800)  # 0.8 x 26.000
    with as_user(SALES_FS1):
        vnd = SaveDraftService(today=TODAY).handle(
            full_input(created, greige_buy_currency=Currency.VND, greige_buy_input=D(21000))
        )
    assert vnd.input.greige_buy_price == D(21000)
    repository = CostsheetRepository()
    old = repository.get(vnd.id)
    repository.update(old.model_copy(update={"greige_buy_input": None, "greige_buy_price": D(19000)}))
    reopened = _get(vnd.id)
    assert reopened.input.greige_buy_currency == Currency.VND and reopened.input.greige_buy_input == D(19000)


def test_ac215_duplicate_oc_filter_and_greige_column() -> None:
    """AC-215 (BR-176, BR-175 d)."""
    seed_master()
    a = _draft(oc_no=OC_X)
    b = _draft()
    _draft(oc_no=OC_Y)
    repository = CostsheetRepository()
    repository.update(repository.get(b.id).model_copy(update={"oc_no": OC_X}))  # duplicate saved before BR-169
    with as_user(SALES_FS1):
        every = ListCostsheetsService().handle(ListCostsheetsRequest(date_from=TODAY, date_to=TODAY))
        shared = ListCostsheetsService().handle(
            ListCostsheetsRequest(date_from=TODAY, date_to=TODAY, duplicate_oc_only=True)
        )
    assert every.kpis.duplicate_oc == 2 and len(every.rows) == 3
    assert sorted(r.costsheet_no for r in shared.rows) == sorted([a.costsheet_no, b.costsheet_no])
    assert "greige_buy_price" in shared.rows[0].model_dump()


def test_ac207_revenue_report_prefers_the_closed_costsheet() -> None:
    """AC-207 (BR-171): Đã chốt đơn first, then the latest approval; note "OC có n phiếu"."""
    seed_master()
    a = _draft(oc_no=OC_X)
    b = _draft()
    repository = CostsheetRepository()
    sheet_a = repository.get(a.id).model_copy(update={
        "status": CostsheetStatus.DA_CHOT_DON, "approved_at": datetime(2026, 12, 1, tzinfo=UTC),
        "sale_form": SaleForm.FINISHED,
    })  # fmt: skip
    sheet_b = repository.get(b.id).model_copy(update={
        "oc_no": OC_X, "status": CostsheetStatus.DA_DUYET, "approved_at": datetime(2026, 12, 5, tzinfo=UTC),
        "sale_form": SaleForm.FINISHED,
    })  # fmt: skip
    business = RevenueReportBusiness()
    key = OC_X.upper()
    picked = business._best_sheet([sheet_a, sheet_b], ReportDepartment.HCM, key)
    assert picked is not None and picked.id == sheet_a.id
    note = business.shared_note([sheet_a, sheet_b], key)
    assert note == f"OC có 2 phiếu: {', '.join(sorted([a.costsheet_no, b.costsheet_no]))}"
    assert business.shared_note([sheet_a], key) == ""


def test_ac208_ac210_sales_filled_in_and_recalculated_report() -> None:
    """AC-208 (BR-172 prefill), AC-210 (BR-173, UC-101): reminder, "Tính lại báo cáo" without a new file."""
    seed_master()
    _sheet(_oc(72), submit=False)  # Nháp of sales1 carrying OC 72
    with as_user(TCDN):
        SaveRevenueReportService().handle(_file([[_oc(71), "", 100], [_oc(72), "", 200]]))
        report = RevenueReportRequest(department=ReportDepartment.TCDN, month=11, year=2026)
        before = GetRevenueReportService().handle(report)
    lines = {x.oc_no: x for x in before.lines}
    assert lines[_oc(72)].suggest_sales_username == "sales1" and lines[_oc(71)].suggest_sales_username == ""
    assert before.newly_priced == 0 and any(u.username == "sales1" for u in before.sales_users)
    _approved(_oc(71))
    with as_user(TCDN):
        reminded = GetRevenueReportService().handle(report)
        assert reminded.newly_priced == 1
        done = RecalculateRevenueReportService().handle(report)
        after = GetRevenueReportService().handle(report)
    assert done.message.endswith("thêm 1 OC có đơn giá, còn 1 OC chưa có đơn giá.")
    assert next(x for x in after.lines if x.oc_no == _oc(71)).priced and after.newly_priced == 0
    assert next(x for x in after.lines if x.oc_no == _oc(72)).meters == 200  # quantities of the saved file kept


def test_ac208_requests_from_the_report_one_per_row() -> None:
    """AC-208 (BR-172): a row without sales is refused, a second request for a waiting OC too."""
    seed_master()
    note = "Báo cáo doanh thu tháng 11/2026: OC chưa có đơn giá"
    rows = [
        CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=OC_X, sales_username="sales1", note=note),
        CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=OC_Y, note=note),
    ]
    with as_user(SO):
        sent = CreateSalesRequestsService(today=TODAY).handle(
            CreateRequestsRequest(department=Department.WEAVING_HCM, items=rows, from_report=True)
        )
        assert sent.created == ["YC-DET-2026-00001"]
        assert sent.failed == [f"Dòng {OC_Y}: vui lòng chọn Sales nhận yêu cầu."]
        again = CreateSalesRequestsService(today=TODAY).handle(
            CreateRequestsRequest(department=Department.WEAVING_HCM, items=rows[:1], from_report=True)
        )
    assert again.failed == [f"OC {OC_X} đã có yêu cầu YC-DET-2026-00001 đang chờ Sales."]
