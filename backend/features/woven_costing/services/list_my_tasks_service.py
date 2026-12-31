"""UC-30 Việc chờ tôi."""

from datetime import date

from backend.core.base import BaseService, EmptyRequest
from backend.features.woven_costing.builders.task_row_builder import JobTaskRowBuilder, TaskRowBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.approval_business import ApprovalBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.list_business import ListBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.business.submission_business import SubmissionBusiness
from backend.features.woven_costing.dto.list_dto import MyTasksResponse, TaskGroupDTO, TaskRowDTO
from backend.features.woven_costing.models.access import CREATORS, USE_CASE_ROLES
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.department_review import ReviewSources
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.enums import (
    OPEN_REQUEST_STATUSES,
    CostsheetStatus,
    HistoryAction,
    QuoteRequestStatus,
    QuoteStatus,
    RequestStatus,
    ReviewDocType,
    ReviewStatus,
    RoleCode,
    StandardStatus,
    YarnPairStatus,
)
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.department_data import refresh_requests
from backend.features.woven_costing.repositories.department_repository import DepartmentReviewRepository
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.fabric_repository import FabricRepository, load_fabric_set
from backend.features.woven_costing.repositories.master_repository import ExchangeRateRepository, HolidayRepository
from backend.features.woven_costing.repositories.norm_repository import ParameterSetRepository
from backend.features.woven_costing.repositories.quote_data import item_versions, quote_versions
from backend.features.woven_costing.repositories.quote_repository import QuoteRequestRepository
from backend.features.woven_costing.repositories.standard_repository import YarnNameRepository, load_standard

S = CostsheetStatus


def _row(sheet: Costsheet, reason: str = "") -> TaskRowDTO:
    return TaskRowBuilder(sheet, reason).build()


def _job_row(job: DyeingJob, reason: str = "") -> TaskRowDTO:
    return JobTaskRowBuilder(job, reason).build()


class ListMyTasksService(BaseService[EmptyRequest, MyTasksResponse]):
    def __init__(self, repository: CostsheetRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or CostsheetRepository()
        self.today = today or date.today()

    def execute(self, request: EmptyRequest) -> MyTasksResponse:
        user = self.current_user
        access = AccessBusiness()
        sheets = ListBusiness().visible(self.repository.latest_versions(), user)
        mine = [s for s in sheets if access.is_owner(user, s)]
        groups: list[TaskGroupDTO] = []
        pending = [s for s in sheets if s.status == S.CHO_DUYET and access.can_approve(user, s)]
        to_approve = [self._approval_row(s) for s in pending]
        groups.append(TaskGroupDTO(code="approve", title="Chờ tôi duyệt", rows=to_approve))
        groups.append(TaskGroupDTO(code="returned", title="Bị trả lại",
                                   rows=[_row(s, s.return_reason) for s in mine if s.status == S.TRA_LAI]))  # fmt: skip
        groups.append(TaskGroupDTO(code="no_oc", title="Đã duyệt chưa có OC",
                                   rows=[_row(s) for s in mine if s.status == S.DA_DUYET and not s.oc_no]))  # fmt: skip
        holidays = {h.date for h in HolidayRepository().list_all()}
        submission = SubmissionBusiness()
        expired = []
        for sheet in [s for s in mine if s.status == S.NHAP]:
            params = ParameterSetRepository().effective_on(sheet.costing_date)
            days = int(params.values.yarn_price_valid_days) if params else 5
            messages = submission.expired_prices(sheet, self.today, holidays, days)
            if messages:
                expired.append(_row(sheet, messages[0]))
        groups.append(TaskGroupDTO(code="expired_prices", title="Giá sợi hết hiệu lực", rows=expired))
        # 2026-11-25 dyeing job orders (Screen 8)
        jobs = [j for j in DyeingJobRepository().list_all() if access.can_view(user, j)]
        approval = ApprovalBusiness()
        job_approve = [
            JobTaskRowBuilder(j, attention=approval.job_attention(j)).build()
            for j in jobs
            if j.status == S.CHO_DUYET and access.can_approve(user, j)
        ]
        job_returned = [
            _job_row(j, j.return_reason) for j in jobs if j.status == S.TRA_LAI and access.is_owner(user, j)
        ]
        groups.append(TaskGroupDTO(code="job_approve", title="Phiếu gia công chờ tôi duyệt", kind="dyeing_job",
                                   rows=job_approve))  # fmt: skip
        groups.append(TaskGroupDTO(code="job_returned", title="Phiếu gia công bị trả lại", kind="dyeing_job",
                                   rows=job_returned))  # fmt: skip
        # 2026-12-02 department review: requests of the departments and rejects of approved documents (BR-113, BR-115)
        groups.append(TaskGroupDTO(code="dept_requests", title="Ngành yêu cầu", kind="department",
                                   rows=self._department_rows(sheets, jobs)))  # fmt: skip
        groups += self._quote_groups()  # 2026-12-03 phase 2
        if RoleCode.SO.value in access.roles(user):
            rate = ExchangeRateRepository().for_month(self.today.month, self.today.year)
            rate_rows = [] if rate else [TaskRowDTO(reason=f"Chưa có tỷ giá tháng {self.today:%m/%Y}.")]
            groups.append(TaskGroupDTO(code="exchange_rate", title="Tỷ giá tháng này", kind="exchange_rate",
                                       rows=rate_rows))  # fmt: skip
            waiting = [p for p in YarnNameRepository().list_all() if p.status == YarnPairStatus.WAITING]
            groups.append(TaskGroupDTO(code="yarn_names", title="Tên sợi chờ xác nhận", kind="yarn_name", rows=[
                TaskRowDTO(request_id=p.id, item_names=[p.name_a, p.name_b], tcfno=p.tcfno, reason=p.file_name,
                           sales_name=p.requested_by_name, submitted_at=p.created_at)
                for p in sorted(waiting, key=lambda p: p.created_at)]))  # fmt: skip
            missing = [f for f in FabricRepository().list_all() if not f.yarns]
            fabric_rows = [TaskRowDTO(tcfno=f.tcfno, reason=f"{f.fabric_name}: thiếu dòng sợi") for f in missing]
            groups.append(TaskGroupDTO(code="missing_yarn", title="Mã vải thiếu sợi", kind="fabric", rows=fabric_rows))
        self.logger.info("UC-30 tasks: %s", {g.code: len(g.rows) for g in groups})
        return MyTasksResponse(groups=groups)

    def _quote_groups(self) -> list[TaskGroupDTO]:
        """2026-12-03 phase 2: quotes waiting for the head of the TCDN plant, new requests and returned quotes of the
        quoters, the requests of Sales (BR-138, BR-141, BR-144)."""
        user = self.current_user
        access = AccessBusiness()
        roles = access.roles(user)
        me = access.username(user)
        groups: list[TaskGroupDTO] = []
        latest_chemical = [v[-1] for v in quote_versions().values()]
        latest_items = [v[-1] for v in item_versions().values()]
        chemical, item = "Báo giá hóa chất", "Báo giá từng mặt hàng"

        def quote_row(code: str, target: str, quote_id: str, price: object, label: str, reason: str = "") -> TaskRowDTO:
            return TaskRowDTO(quote_id=quote_id, quote_code=code, quote_target=target, quote_price=price,  # type: ignore[arg-type]
                              tcfno=label, reason=reason)  # fmt: skip

        if access.has_any(user, USE_CASE_ROLES["UC-78"]):
            rows = [quote_row(q.quote_code, chemical, q.id, q.result.price_vnd, q.sy_item or q.item_code, q.kind.value)
                    for q in latest_chemical if q.status == QuoteStatus.WAITING]  # fmt: skip
            rows += [quote_row(q.item_quote_no, item, q.id, q.result.total, q.item_code)
                     for q in latest_items if q.status == QuoteStatus.WAITING]  # fmt: skip
            groups.append(TaskGroupDTO(code="quote_approve", title="Báo giá chờ duyệt", kind="quote", rows=rows))
        if access.has_any(user, (RoleCode.TCDN_BAO_GIA_HC.value, RoleCode.TCDN_BAO_GIA_QT.value)):
            business = QuoteRequestBusiness()
            new = [TaskRowDTO(request_id=r.id, request_no=r.request_no, request_status=r.status.value,
                              request_kind=r.kind.value, costsheet_no=r.doc_no, tcfno=r.tcfno, customer_name=r.customer_name,
                              sales_name=r.created_by_name, reason=f"{r.target}: {r.sales_note}".strip(": "),
                              submitted_at=r.created_at)
                   for r in QuoteRequestRepository().list_all()
                   if r.status == QuoteRequestStatus.NEW and business.can_answer(roles, r)]  # fmt: skip
            groups.append(TaskGroupDTO(code="quote_requests", title="Yêu cầu báo giá mới", kind="quote_request",
                                       rows=new))  # fmt: skip
            returned = [quote_row(q.quote_code, chemical, q.id, q.result.price_vnd, q.sy_item, q.return_reason)
                        for q in latest_chemical if q.status == QuoteStatus.RETURNED and q.created_by == me]  # fmt: skip
            returned += [quote_row(q.item_quote_no, item, q.id, q.result.total, q.item_code, q.return_reason)
                         for q in latest_items if q.status == QuoteStatus.RETURNED and q.created_by == me]  # fmt: skip
            groups.append(TaskGroupDTO(code="quote_returned", title="Báo giá bị trả lại", kind="quote", rows=returned))
        if access.has_any(user, CREATORS):
            shown = (*OPEN_REQUEST_STATUSES, QuoteRequestStatus.REJECTED, QuoteRequestStatus.DONE)
            mine = [r for r in QuoteRequestRepository().list_all() if r.created_by == me and r.status in shown
                    and not (r.status == QuoteRequestStatus.DONE and r.applied)]  # fmt: skip
            rows = [TaskRowDTO(request_id=r.id, request_no=r.request_no, request_status=r.status.value,
                               request_kind=r.kind.value, costsheet_id=r.doc_id, costsheet_no=r.doc_no,
                               doc_type=r.doc_type.value, tcfno=r.tcfno, customer_name=r.customer_name,
                               quote_code=r.answer_code or None,
                               reason=r.reject_reason or f"{r.target}: {r.sales_note}".strip(": "),
                               submitted_at=r.created_at)
                    for r in sorted(mine, key=lambda x: x.created_at, reverse=True)]  # fmt: skip
            groups.append(TaskGroupDTO(code="my_quote_requests", title="Yêu cầu báo giá", kind="my_quote_request",
                                       rows=rows))  # fmt: skip
        return groups

    def _department_rows(self, sheets: list[Costsheet], jobs: list[DyeingJob]) -> list[TaskRowDTO]:
        """Requests waiting for this sales person (BR-115) + documents already approved that a department rejected
        (BR-113: a new version is needed). A document waiting for approval was returned: it is in "Bị trả lại"."""
        user = self.current_user
        access = AccessBusiness()
        business = DepartmentReviewBusiness()
        rows: list[TaskRowDTO] = []
        requests = refresh_requests(sheets, jobs, business.completion)
        for r in requests:
            if r.status == RequestStatus.WAITING and (user is None or r.sales_username == access.username(user)):
                rows.append(TaskRowDTO(
                    costsheet_id=r.doc_id or None, costsheet_no=r.doc_no or None, version=r.version or None,
                    customer_name=r.buyer, tcfno=r.item_code, oc_no=r.oc_no, department=r.department.value,
                    request_kind=r.kind.value, reason=r.note, submitted_at=r.created_at,
                    doc_type=ReviewDocType.COSTSHEET.value if r.doc_id else None,
                ))  # fmt: skip
        reviews = DepartmentReviewRepository().list_all()
        docs: list[Costsheet | DyeingJob] = [*sheets, *jobs]
        for doc in docs:
            if doc.status not in (S.DA_DUYET, S.DA_CHOT_DON) or not access.is_owner(user, doc):
                continue
            own = [r for r in reviews if r.doc_id == doc.id]
            for item in business.doc_items(doc, ReviewSources(reviews=own)):
                if item.status != ReviewStatus.REJECTED:
                    continue
                label = f" dòng {item.line_no}" if item.line_no else ""
                rows.append(TaskRowDTO(
                    costsheet_id=doc.id, costsheet_no=item.doc_no + label,
                    version=item.version if item.doc_type == ReviewDocType.COSTSHEET else None,
                    customer_name=item.customer_name, tcfno=item.item_code, oc_no=item.oc_no,
                    department=item.department.value, request_kind="Ngành từ chối", reason=item.reason,
                    submitted_at=item.reviewed_at, doc_type=item.doc_type.value,
                ))  # fmt: skip
        return rows

    def _approval_row(self, sheet: Costsheet) -> TaskRowDTO:
        """2026-11-27: every column a leader needs to approve without opening (BR-101, BR-103, last "Gửi duyệt")."""
        approval = ApprovalBusiness()
        previous = None
        if sheet.version > 1:
            previous = approval.previous_approved(sheet, self.repository.versions(sheet.costsheet_no))
        sent = [
            h.created_at
            for h in CostsheetHistoryRepository().of_costsheet(sheet.costsheet_no)
            if h.version == sheet.version and h.action == HistoryAction.SUBMIT
        ]
        standard = load_standard(load_fabric_set(sheet.tcfno), sheet.sale_form)
        undecided = standard is not None and standard.status in (StandardStatus.OPEN, StandardStatus.NAMES)
        notes = [approval.attention(sheet), "Chưa chốt nguồn mã vải" if undecided else ""]  # BR-241 c (2026-12-30)
        return TaskRowBuilder(
            sheet, detail=True, attention=", ".join(n for n in notes if n), previous=previous,
            submitted_at=max(sent) if sent else None,
        ).build()  # fmt: skip
