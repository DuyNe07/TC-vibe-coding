"""Extension 2026-12-02 "duyệt giá ngành" (UC-56..UC-64, BR-110..BR-118): AC-116..AC-123."""

from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.base import UploadedFileDTO
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.department_review_business import text_key
from backend.features.woven_costing.dto.costsheet_dto import (
    CostsheetActionRequest,
    CostsheetResponse,
    TcdnDyeingInputDTO,
    TcdnStageInputDTO,
)
from backend.features.woven_costing.dto.department_dto import (
    BulkReviewRequest,
    CreateRequestItemDTO,
    CreateRequestsRequest,
    DocReviewRequest,
    OcFileRequest,
    OcSearchRequest,
    RequestListRequest,
    ReviewActionRequest,
    ReviewExportRequest,
    ReviewListRequest,
    ReviewTargetDTO,
)
from backend.features.woven_costing.dto.dyeing_job_dto import CreateDyeingJobRequest, DyeingJobActionRequest
from backend.features.woven_costing.dto.process_ref_dto import ProcessRefRequest
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    DyePlant,
    RequestKind,
    RequestStatus,
    ReviewDocType,
    ReviewStatus,
)
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.bulk_review_oc_file_service import BulkReviewOcFileService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.create_sales_requests_service import CreateSalesRequestsService
from backend.features.woven_costing.services.download_oc_template_service import DownloadOcTemplateService
from backend.features.woven_costing.services.export_department_service import ExportDepartmentService
from backend.features.woven_costing.services.get_doc_review_service import GetDocReviewService
from backend.features.woven_costing.services.get_process_ref_service import GetProcessRefService
from backend.features.woven_costing.services.list_department_reviews_service import ListDepartmentReviewsService
from backend.features.woven_costing.services.list_my_tasks_service import ListMyTasksService
from backend.features.woven_costing.services.list_sales_requests_service import ListSalesRequestsService
from backend.features.woven_costing.services.preview_oc_file_service import PreviewOcFileService
from backend.features.woven_costing.services.review_document_service import ReviewDocumentService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.save_oc_file_service import SaveOcFileService
from backend.features.woven_costing.services.search_oc_service import SearchOcService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.tests.helpers import (
    LEAD_FS1,
    SALES_FS1,
    SO,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
    user,
    xlsx,
)
from backend.features.woven_costing.tests.test_dyeing_job_20261125 import _typed

D = Decimal
S = CostsheetStatus
TCDN = user("tcdn1", "NGANH_NHUOM_TCDN")
HCM = user("hcm1", "NGANH_NHUOM_HCM")
POLY_REF = (
    "Pretreatment - CPB - Ageing - Suse - High Pressure Dyeing - Scutchar - Drying - Tenter - Coating - Cire - "
    "Inspection, Packing"
)
HEAD = ["OC", "Mã hàng", "Nguyên liệu", "Cấp màu", "Quy trình", "Buyer"]


def _oc(n: int) -> str:
    return f"KDV20-SX-LO-1226-{n}.1"


NEW_OC = _oc(32)


def _sheet(oc: str = "", plant: DyePlant = DyePlant.TCDN, submit: bool = True) -> CostsheetResponse:
    with as_user(SALES_FS1):
        created = CreateCostsheetService(today=TODAY).handle(create_request(dye_plant=plant, oc_no=oc))
        tcdn = TcdnDyeingInputDTO(dye_material="Poly", color_level="Dark",
                                  extra_stages=[TcdnStageInputDTO(name="Soaping", chemical_price=D(362))])  # fmt: skip
        saved = SaveDraftService(today=TODAY).handle(full_input(created, tcdn_dyeing=tcdn))
        if not submit:
            return saved
        return SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=created.id))


def _list(who, department: Department, **filters):  # type: ignore[no-untyped-def]
    with as_user(who):
        return ListDepartmentReviewsService().handle(ReviewListRequest(department=department, **filters))


def _review(
    who,
    item_id: str,
    approve: bool = True,
    reason: str = "",
    line: int = 0,  # type: ignore[no-untyped-def]
    doc_type: ReviewDocType = ReviewDocType.COSTSHEET,
    department: Department = Department.TCDN,
):
    target = ReviewTargetDTO(doc_type=doc_type, doc_id=item_id, line_no=line, reason=reason)
    with as_user(who):
        return ReviewDocumentService().handle(
            ReviewActionRequest(department=department, target=target, approve=approve)
        )


def _file(rows: list[list[object]], head: list[str] = HEAD) -> OcFileRequest:
    return OcFileRequest(department=Department.TCDN, file=xlsx([head, *rows], "OC-1202.xlsx"))


def test_ac116_each_department_sees_its_own_documents() -> None:
    """AC-116 (UC-56, BR-110): TCDN sees TCDN costsheets waiting / approved, not HCM, not drafts; HCM the HCM ones."""
    seed_master()
    tcdn = _sheet(_oc(11))
    hcm = _sheet(_oc(12), plant=DyePlant.HCM)
    _sheet(_oc(13), submit=False)
    seen = _list(TCDN, Department.TCDN)
    assert [i.doc_no for i in seen.items] == [tcdn.costsheet_no] and seen.departments == [Department.TCDN]
    assert seen.items[0].status == ReviewStatus.WAITING and seen.waiting_count == 1
    assert [i.doc_no for i in _list(HCM, Department.HCM).items] == [hcm.costsheet_no]
    with as_user(TCDN), pytest.raises(AppError, match="Bạn không có quyền kiểm phiếu của ngành Nhuộm HCM."):
        ListDepartmentReviewsService().handle(ReviewListRequest(department=Department.HCM))
    with as_user(SALES_FS1), pytest.raises(AppError):
        ListDepartmentReviewsService().handle(ReviewListRequest(department=Department.TCDN))


def test_ac117_gaps_against_the_real_process_of_the_oc() -> None:
    """AC-117 (BR-112, BR-114): missing / extra stages; empty columns -> nothing compared; colour wording."""
    seed_master()
    first = _sheet(_oc(21))
    second = _sheet(_oc(22))
    with as_user(TCDN):
        SaveOcFileService().handle(_file([[_oc(21), "EM35790026", "Poly", "Middle", POLY_REF, ""], [_oc(22)]]))
    items = {i.doc_no: i for i in _list(TCDN, Department.TCDN).items}
    gaps = items[first.costsheet_no].gaps
    assert gaps == ["Cấp màu: ngành Middle, Sales Dark", "Thiếu: Coating, Cire", "Dư: Soaping"]
    assert items[first.costsheet_no].plant is not None and items[first.costsheet_no].plant.process == POLY_REF
    assert items[second.costsheet_no].gaps == []
    assert items[second.costsheet_no].note == "Không có dữ liệu để so, ngành tự kiểm theo số Sales nhập."
    with as_user(TCDN):
        SaveOcFileService().handle(_file([[_oc(21), "EM35790026", "poly", "DARK", POLY_REF, ""]]))
    again = next(i for i in _list(TCDN, Department.TCDN).items if i.doc_no == first.costsheet_no)
    assert again.gaps == ["Thiếu: Coating, Cire", "Dư: Soaping"]  # same material / colour, case ignored
    assert text_key("Middle") == text_key("Medium")  # BR-112 b: TCDN plant wording
    with as_user(SALES_FS1):  # BR-107: the OC file rows are a process reference too
        refs = GetProcessRefService().handle(ProcessRefRequest(code="EM35790026", oc_no=_oc(21)))
    assert [r.process for r in refs.references] == [POLY_REF]


def test_ac118_approve_reject_and_send_again() -> None:
    """AC-118 (UC-57, UC-58, BR-111, BR-113)."""
    seed_master()
    ok, bad, done = _sheet(_oc(1)), _sheet(_oc(2)), _sheet(_oc(3))
    assert _review(TCDN, ok.id).message == f"Đã duyệt phần Nhuộm TCDN của {ok.costsheet_no} v1."
    stored = CostsheetRepository().get(ok.id)
    assert stored is not None and stored.status == S.CHO_DUYET
    with as_user(LEAD_FS1):
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=ok.id))
    with pytest.raises(AppError, match="Vui lòng nhập lý do từ chối"):
        _review(TCDN, bad.id, approve=False, reason="sai")
    _review(TCDN, bad.id, approve=False, reason="Thiếu công đoạn Coating")
    returned = CostsheetRepository().get(bad.id)
    assert returned is not None and returned.status == S.TRA_LAI
    assert returned.return_reason == "Ngành Nhuộm TCDN từ chối: Thiếu công đoạn Coating"
    statuses = {i.doc_no: i.status for i in _list(TCDN, Department.TCDN).items}
    assert statuses == {ok.costsheet_no: ReviewStatus.APPROVED, done.costsheet_no: ReviewStatus.WAITING}
    with as_user(SALES_FS1):
        SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=bad.id))
    resent = next(i for i in _list(TCDN, Department.TCDN).items if i.doc_no == bad.costsheet_no)
    assert resent.status == ReviewStatus.WAITING
    with as_user(LEAD_FS1):
        ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=done.id))
    _review(TCDN, done.id, approve=False, reason="Cấp màu phải là Dark")
    kept = CostsheetRepository().get(done.id)
    # BR-113 keeps the status of an approved sheet; since 2026-12-09 (BR-170 b) a sheet with an OC is closed on approval
    assert kept is not None and kept.status == S.DA_CHOT_DON
    with as_user(SALES_FS1):
        rows = next(g for g in ListMyTasksService(today=TODAY).handle(None).groups if g.code == "dept_requests").rows
    assert [(r.costsheet_no, r.request_kind, r.reason) for r in rows] == [
        (done.costsheet_no, "Ngành từ chối", "Cấp màu phải là Dark")
    ]
    with as_user(SALES_FS1):
        line = GetDocReviewService().handle(DocReviewRequest(doc_type=ReviewDocType.COSTSHEET, doc_id=ok.id))
    assert line.lines[0].startswith("Nhuộm TCDN – Đã duyệt (Tcdn1")


def test_ac119_request_sales_for_an_oc_without_costsheet() -> None:
    """AC-119 (UC-59, UC-60, BR-115, BR-118)."""
    seed_master()
    _sheet(_oc(31))  # sales1 priced for Ichimura Sangyo: suggested for this customer
    with as_user(TCDN):
        found = SearchOcService().handle(OcSearchRequest(department=Department.TCDN, oc_no=NEW_OC))
        assert found.items == [] and found.message == "Chưa có phiếu nào mang OC này." and found.can_request
        item = CreateRequestItemDTO(kind=RequestKind.PRICE_OC, oc_no=NEW_OC, buyer="Ichimura Sangyo",
                                    sales_username="sales1", note="Đang sản xuất")  # fmt: skip
        sent = CreateSalesRequestsService(today=TODAY).handle(
            CreateRequestsRequest(department=Department.TCDN, items=[item])
        )
        assert sent.message == "Đã gửi yêu cầu YC-TCDN-2026-00001 cho Sales1."
        twice = CreateSalesRequestsService(today=TODAY).handle(
            CreateRequestsRequest(department=Department.TCDN, items=[item])
        )
        assert twice.failed == [f"{NEW_OC}: OC {NEW_OC} đã có yêu cầu đang chờ Sales (YC-TCDN-2026-00001)."]
    with as_user(SALES_FS1):
        rows = next(g for g in ListMyTasksService(today=TODAY).handle(None).groups if g.code == "dept_requests").rows
        assert [(r.oc_no, r.request_kind, r.reason) for r in rows] == [(NEW_OC, "Tính giá cho OC", "Đang sản xuất")]
    priced = _sheet(NEW_OC)
    with as_user(TCDN):
        listed = ListSalesRequestsService().handle(RequestListRequest(department=Department.TCDN))
    assert (
        listed.requests[0].status == RequestStatus.DONE
        and listed.requests[0].done_doc_no == priced.costsheet_no + " v1"
    )
    assert _list(TCDN, Department.TCDN).done_request_count == 1
    _review(TCDN, priced.id)
    with as_user(TCDN):
        closed = ListSalesRequestsService().handle(RequestListRequest(department=Department.TCDN))
    assert closed.requests[0].status == RequestStatus.CLOSED


def test_ac120_oc_file_matched_and_unmatched() -> None:
    """AC-120 (UC-61, UC-62, BR-114, BR-116)."""
    seed_master()
    sheets = [_sheet(_oc(n)) for n in range(1, 4)]
    draft = _sheet(_oc(4), submit=False)
    rows = [[_oc(n)] for n in range(1, 6)]
    with as_user(TCDN):
        preview = PreviewOcFileService().handle(_file(rows, ["OC"]))
        assert [i.doc_no for i in preview.matched] == [s.costsheet_no for s in sheets]
        assert [(u.oc_no, u.reason) for u in preview.unmatched] == [
            (_oc(4), f"Sales Sales1 chưa gửi duyệt phiếu {draft.costsheet_no} v1"),
            (_oc(5), "Chưa có phiếu nào mang OC này"),
        ]
        assert preview.unmatched[0].sales_username == "sales1" and preview.upload_id == ""
        with pytest.raises(AppError, match="File OC không có cột OC."):
            PreviewOcFileService().handle(_file([["X"]], ["Mã hàng"]))
        saved = SaveOcFileService().handle(_file(rows, ["OC"]))
    assert saved.message == "Đã lưu file OC: 5 dòng, ghép được 3 phiếu, 2 OC chưa có phiếu." and saved.upload_id


def test_ac121_bulk_approval_from_the_oc_file() -> None:
    """AC-121 (UC-63, BR-117): a reject without reason changes nothing; with reason: 2 approved, 1 rejected."""
    seed_master()
    sheets = [_sheet(_oc(n)) for n in range(1, 4)]
    with as_user(TCDN):
        saved = SaveOcFileService().handle(_file([[_oc(n)] for n in range(1, 4)], ["OC"]))
        no_reason = [ReviewTargetDTO(doc_type=ReviewDocType.COSTSHEET, doc_id=sheets[0].id)]
        with pytest.raises(AppError, match="Dòng 1: vui lòng nhập lý do từ chối."):
            BulkReviewOcFileService().handle(
                BulkReviewRequest(department=Department.TCDN, upload_id=saved.upload_id, rejected=no_reason)
            )
    assert {i.status for i in _list(TCDN, Department.TCDN).items} == {ReviewStatus.WAITING}
    rejected = [ReviewTargetDTO(doc_type=ReviewDocType.COSTSHEET, doc_id=sheets[0].id, reason="Sai nguyên liệu")]
    with as_user(TCDN):
        result = BulkReviewOcFileService().handle(
            BulkReviewRequest(department=Department.TCDN, upload_id=saved.upload_id, rejected=rejected)
        )
    assert result.message == "Đã duyệt 2 phiếu, từ chối 1 phiếu."
    statuses = {i.doc_id: i.status for i in _list(TCDN, Department.TCDN).items}
    assert statuses[sheets[1].id] == ReviewStatus.APPROVED and sheets[0].id not in statuses  # returned to sales
    with as_user(TCDN):
        again = BulkReviewOcFileService().handle(
            BulkReviewRequest(department=Department.TCDN, upload_id=saved.upload_id)
        )
    assert again.message == "Đã duyệt 0 phiếu, từ chối 0 phiếu."  # checked rows are not changed


def test_ac122_dyeing_job_lines_are_checked_one_by_one() -> None:
    """AC-122 (BR-110, BR-111, Screen 8): one item per line; the job is approved by the department when every line is."""
    seed_master()
    with as_user(SALES_FS1):
        created = CreateDyeingJobService(today=TODAY).handle(CreateDyeingJobRequest(customer_name="Ichimura Sangyo"))
        SaveDyeingJobService().handle(_typed(created))
        SubmitDyeingJobService().handle(DyeingJobActionRequest(job_id=created.id))
    items = _list(TCDN, Department.TCDN).items
    assert [(i.doc_type, i.line_no, i.oc_no) for i in items] == [(ReviewDocType.JOB, 1, "KDV20-GC-EX-0926-8643")]
    assert items[0].stages == ["Chuẩn Bị", "Coating (1.861 đ/m)"]
    _review(TCDN, created.id, line=1, doc_type=ReviewDocType.JOB)
    with as_user(SALES_FS1):
        line = GetDocReviewService().handle(DocReviewRequest(doc_type=ReviewDocType.JOB, doc_id=created.id))
    assert line.by_line == {1: "Đã duyệt"} and line.lines[0].startswith("Nhuộm TCDN – Đã duyệt")


def test_ac122_excel_shows_every_dyeing_cell_sales_typed() -> None:
    """AC-122 (F-12, 2026-12-02 after the first try): prices, quantity, dyeing cost; full headers when empty."""
    seed_master()
    sheet = _sheet(_oc(41))
    item = next(i for i in _list(TCDN, Department.TCDN).items if i.doc_id == sheet.id)
    assert item.stages == ["Soaping (362 đ/m)"] and item.order_meters == D(10000)
    assert item.dye_cost_per_m is not None and item.dye_cost_per_m > 0
    with as_user(TCDN):
        out = ExportDepartmentService(today=TODAY).handle(
            ReviewExportRequest(review=ReviewListRequest(department=Department.TCDN))
        )
    sheet_rows = list(load_workbook(BytesIO(out.content))["Kiem nganh"].iter_rows(values_only=True))
    row = dict(zip(sheet_rows[0], sheet_rows[1], strict=True))
    assert row["Công đoạn ngoài quy trình"] == "Soaping (362 đ/m)" and row["Số lượng (m)"] == 10000
    assert row["Chi phí nhuộm (đ/m)"] == round(float(item.dye_cost_per_m), 0)
    with as_user(SO):
        empty = ExportDepartmentService(today=TODAY).handle(
            ReviewExportRequest(review=ReviewListRequest(department=Department.HCM))
        )
    headers = next(load_workbook(BytesIO(empty.content))["Kiem nganh"].iter_rows(values_only=True))
    assert "Chi phí nhuộm (đ/m)" in headers and "Phẩm nhuộm đặc biệt" in headers and len(headers) > 20


def test_ac120_sample_oc_file_is_read_back() -> None:
    """AC-120 (F-11, "Tải file mẫu"): the sample file is accepted by "Kiểm tra" (3 OCs, none matched here)."""
    seed_master()
    with as_user(TCDN):
        sample = DownloadOcTemplateService().handle(None)
        checked = PreviewOcFileService().handle(
            OcFileRequest(department=Department.TCDN, file=UploadedFileDTO(filename=sample.filename,
                                                                            content=sample.content))
        )  # fmt: skip
    assert sample.filename == "mau-file-oc-nganh.xlsx" and checked.row_count == 3
    assert [u.oc_no for u in checked.unmatched][0] == "KDV20-SX-LO-1225-6999.1"
    with as_user(SALES_FS1), pytest.raises(AppError):
        DownloadOcTemplateService().handle(None)


def test_ac123_nothing_changes_for_sales_without_department_work() -> None:
    """AC-123 (hồi quy): approval of sales unchanged; a department only reads costsheets of its own plant."""
    seed_master()
    sheet = _sheet(_oc(9))
    with as_user(LEAD_FS1):
        approved = ApproveCostsheetService().handle(CostsheetActionRequest(costsheet_id=sheet.id))
    assert approved.status == S.DA_CHOT_DON  # 2026-12-09 BR-170 b: the sheet carries an OC, approval closes the order
    with as_user(SALES_FS1):
        groups = {g.code: g.rows for g in ListMyTasksService(today=TODAY).handle(None).groups}
    assert groups["dept_requests"] == []
