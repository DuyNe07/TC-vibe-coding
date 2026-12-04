"""UC-93 e-mail "Việc chờ tôi" at 7:30, Monday..Friday except holidays (BR-154): every user with an address and at
least one task in the groups of Screen 3 gets one e-mail, sent from the app mailbox only (BR-150).

The groups are counted like UC-30 (``ListMyTasksService``) for each user, seen with his own roles."""

from datetime import date
from typing import Any

from backend.core.base import BaseService, EmptyRequest
from backend.core.current_user import CurrentUser
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness, money, percent
from backend.features.woven_costing.business.list_business import ListBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.business.submission_business import SubmissionBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.models.access import CREATORS, USE_CASE_ROLES
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.department_review import ReviewSources
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.email import AUTO_SENDER, EmailStatus, EmailType
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    QuoteRequestStatus,
    QuoteStatus,
    RequestStatus,
    ReviewStatus,
    RoleCode,
)
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.department_data import refresh_requests
from backend.features.woven_costing.repositories.department_repository import DepartmentReviewRepository
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import address_book, deliver
from backend.features.woven_costing.repositories.fabric_repository import FabricRepository
from backend.features.woven_costing.repositories.master_repository import ExchangeRateRepository, HolidayRepository
from backend.features.woven_costing.repositories.norm_repository import ParameterSetRepository
from backend.features.woven_costing.repositories.quote_data import item_versions, quote_versions
from backend.features.woven_costing.repositories.quote_repository import QuoteRequestRepository

S = CostsheetStatus
Rows = list[dict[str, str]]


def _sheet(sheet: Costsheet, note: str = "") -> dict[str, str]:
    return {"Số / mã": f"{sheet.costsheet_no} v{sheet.version}", "Khách hàng": sheet.customer_name,
            "Mã hàng": sheet.tcfno, "Người lập": sheet.sales_name, "Ghi chú": note}  # fmt: skip


def _job(job: DyeingJob, note: str = "") -> dict[str, str]:
    return {"Số / mã": job.job_no, "Khách hàng": job.customer_name, "Mã hàng": "", "Người lập": job.sales_name,
            "Ghi chú": note}  # fmt: skip


def _row(code: str, customer: str = "", item: str = "", by: str = "", note: str = "") -> dict[str, str]:
    return {"Số / mã": code, "Khách hàng": customer, "Mã hàng": item, "Người lập": by, "Ghi chú": note}


class SendMorningTasksService(BaseService[EmptyRequest, MessageResponse]):
    def __init__(self, today: date | None = None, mailer: Any = None) -> None:
        self.today = today or date.today()
        self._mailer = mailer

    def execute(self, request: EmptyRequest) -> MessageResponse:
        business = EmailBusiness()
        holidays = [h.date for h in HolidayRepository().list_all()]
        if not business.morning_due(self.today, holidays):
            self.logger.info("UC-93 %s is not a working day: no e-mail", self.today)
            return MessageResponse(message=f"Ngày {self.today:%d/%m/%Y} là ngày nghỉ: không gửi email.")
        book = address_book()
        mailer = self._mailer or self.mailer
        sent = failed = 0
        warning = ""
        for user in book.users:
            key = user.username.lower()
            if not book.emails.get(key) or (key, EmailType.MORNING_TASKS.value) in book.disabled:
                continue
            notice = business.morning(self.today, self.groups(business.as_user(user), set(holidays)))
            if notice is None:
                continue
            outgoing = business.resolve(notice, [user.username], book, actor="", actor_name=AUTO_SENDER)
            outcome = deliver(mailer, outgoing.model_copy(update={"sent_by_name": AUTO_SENDER}), scheduled=True)
            if outcome.status == EmailStatus.SENT:
                sent += 1
            else:
                failed += 1
                warning = warning or outcome.warning
        self.logger.info("UC-93 morning e-mails %s: %s sent, %s not sent", self.today, sent, failed)
        message = f"Đã gửi {sent} email Việc chờ tôi." + (f" {failed} email chưa gửi được." if failed else "")
        return MessageResponse(message=message, email_warning=warning)

    def groups(self, user: CurrentUser, holidays: set[date]) -> list[tuple[str, Rows]]:
        """The groups of Screen 3 (UC-30) for one user, as rows of the e-mail."""
        access = AccessBusiness()
        roles = access.roles(user)
        me = access.username(user)
        repository = CostsheetRepository()
        sheets = ListBusiness().visible(repository.latest_versions(), user)
        mine = [s for s in sheets if access.is_owner(user, s)]
        groups: list[tuple[str, Rows]] = [
            ("Chờ tôi duyệt", [_sheet(s, f"GP {percent(s.result.gp_pct)}") for s in sheets
                               if s.status == S.CHO_DUYET and access.can_approve(user, s)]),
            ("Bị trả lại", [_sheet(s, s.return_reason) for s in mine if s.status == S.TRA_LAI]),
            ("Đã duyệt chưa có OC", [_sheet(s) for s in mine if s.status == S.DA_DUYET and not s.oc_no]),
        ]  # fmt: skip
        submission = SubmissionBusiness()
        expired: Rows = []
        for sheet in [s for s in mine if s.status == S.NHAP]:
            params = ParameterSetRepository().effective_on(sheet.costing_date)
            days = int(params.values.yarn_price_valid_days) if params else 5
            messages = submission.expired_prices(sheet, self.today, holidays, days)
            if messages:
                expired.append(_sheet(sheet, messages[0]))
        groups.append(("Giá sợi hết hiệu lực", expired))
        jobs = [j for j in DyeingJobRepository().list_all() if access.can_view(user, j)]
        groups.append(("Phiếu gia công chờ tôi duyệt",
                       [_job(j) for j in jobs if j.status == S.CHO_DUYET and access.can_approve(user, j)]))  # fmt: skip
        groups.append(("Phiếu gia công bị trả lại",
                       [_job(j, j.return_reason) for j in jobs if j.status == S.TRA_LAI and access.is_owner(user, j)]))  # fmt: skip
        groups.append(("Ngành yêu cầu", self._department(user, sheets, jobs)))
        groups += self._quotes(user, roles, me)
        if RoleCode.SO.value in roles:
            rate = ExchangeRateRepository().for_month(self.today.month, self.today.year)
            groups.append(
                ("Tỷ giá tháng này", [] if rate else [_row("", note=f"Chưa có tỷ giá tháng {self.today:%m/%Y}.")])
            )
            groups.append(("Mã vải thiếu sợi", [_row(f.tcfno, note=f"{f.fabric_name}: thiếu dòng sợi")
                                                for f in FabricRepository().list_all() if not f.yarns]))  # fmt: skip
        return groups

    def _department(self, user: CurrentUser, sheets: list[Costsheet], jobs: list[DyeingJob]) -> Rows:
        access = AccessBusiness()
        business = DepartmentReviewBusiness()
        rows: Rows = []
        for r in refresh_requests(sheets, jobs, business.completion):
            if r.status == RequestStatus.WAITING and r.sales_username == access.username(user):
                rows.append(_row(r.request_no, r.buyer, r.item_code, r.created_by_name, f"{r.kind.value}: {r.note}"))
        reviews = DepartmentReviewRepository().list_all()
        docs: list[Costsheet | DyeingJob] = [*sheets, *jobs]
        for doc in docs:
            if doc.status not in (S.DA_DUYET, S.DA_CHOT_DON) or not access.is_owner(user, doc):
                continue
            own = [r for r in reviews if r.doc_id == doc.id]
            for item in business.doc_items(doc, ReviewSources(reviews=own)):
                if item.status == ReviewStatus.REJECTED:
                    rows.append(_row(item.doc_no, item.customer_name, item.item_code, item.department.value,
                                     f"Ngành từ chối: {item.reason}"))  # fmt: skip
        return rows

    def _quotes(self, user: CurrentUser, roles: frozenset[str], me: str) -> list[tuple[str, Rows]]:
        access = AccessBusiness()
        groups: list[tuple[str, Rows]] = []
        chemical = [v[-1] for v in quote_versions().values()]
        items = [v[-1] for v in item_versions().values()]
        if access.has_any(user, USE_CASE_ROLES["UC-78"]):
            rows = [_row(q.quote_code, q.customer_name, q.sy_item or q.item_code, q.created_by_name,
                         f"{money(q.result.price_vnd)} đ/m") for q in chemical if q.status == QuoteStatus.WAITING]  # fmt: skip
            rows += [_row(q.item_quote_no, q.customer_name, q.item_code, q.created_by_name,
                          f"{money(q.result.total)} đ/m") for q in items if q.status == QuoteStatus.WAITING]  # fmt: skip
            groups.append(("Báo giá chờ duyệt", rows))
        if access.has_any(user, (RoleCode.TCDN_BAO_GIA_HC.value, RoleCode.TCDN_BAO_GIA_QT.value)):
            business = QuoteRequestBusiness()
            groups.append(("Yêu cầu báo giá mới", [
                _row(r.request_no, r.customer_name, r.tcfno, r.created_by_name, f"{r.target}: {r.sales_note}".strip(": "))
                for r in QuoteRequestRepository().list_all()
                if r.status == QuoteRequestStatus.NEW and business.can_answer(roles, r)
            ]))  # fmt: skip
            back = [_row(q.quote_code, q.customer_name, q.sy_item, "", q.return_reason)
                    for q in chemical if q.status == QuoteStatus.RETURNED and q.created_by == me]  # fmt: skip
            back += [_row(q.item_quote_no, q.customer_name, q.item_code, "", q.return_reason)
                     for q in items if q.status == QuoteStatus.RETURNED and q.created_by == me]  # fmt: skip
            groups.append(("Báo giá bị trả lại", back))
        if access.has_any(user, CREATORS):
            answered = [r for r in QuoteRequestRepository().list_all() if r.created_by == me and (
                r.status == QuoteRequestStatus.REJECTED or (r.status == QuoteRequestStatus.DONE and not r.applied))]  # fmt: skip
            groups.append(("Yêu cầu báo giá đã có kết quả", [
                _row(r.request_no, r.customer_name, r.tcfno, "", r.reject_reason or f"Đã có giá {r.answer_code}")
                for r in answered
            ]))  # fmt: skip
        return groups
