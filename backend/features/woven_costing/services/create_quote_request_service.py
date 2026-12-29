"""UC-87 Sales gửi yêu cầu báo giá từ costsheet / phiếu gia công TCDN (phase 2, 2026-12-03, BR-144)."""

from datetime import date
from typing import Any

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.email_business import QUOTERS, EmailBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.quote_dto import CreateQuoteRequestRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.enums import ReviewDocType
from backend.features.woven_costing.models.quote_request import QuoteRequest
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts
from backend.features.woven_costing.repositories.quote_repository import QuoteRequestRepository


class CreateQuoteRequestService(BaseService[CreateQuoteRequestRequest, MessageResponse]):
    exclusive = (QuoteRequestRepository,)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: CreateQuoteRequestRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-87")
        if request.doc_type == ReviewDocType.COSTSHEET:
            doc = CostsheetRepository().get(request.doc_id)
            if doc is None:
                raise CostsheetNotFoundError("Hãy lưu nháp costsheet trước khi gửi yêu cầu báo giá.")
            doc_no, version = doc.costsheet_no, doc.version
        else:
            job = DyeingJobRepository().get(request.doc_id)
            if job is None:
                raise CostsheetNotFoundError("Hãy lưu phiếu gia công trước khi gửi yêu cầu báo giá.")
            doc, doc_no, version = job, job.job_no, 1  # type: ignore[assignment]
        access.ensure_owner(user, doc)
        business = QuoteRequestBusiness()
        repository = QuoteRequestRepository()
        number = business.next_number(date.today(), [r.request_no for r in repository.list_all()])
        target = request.target.strip()
        saved = repository.add(QuoteRequest(
            request_no=number, kind=business.kind_of(target), doc_type=request.doc_type, doc_id=request.doc_id,
            doc_no=doc_no, version=version, line_no=request.line_no, target=target, target_index=request.target_index,
            quote_kind=request.quote_kind, tcfno=request.tcfno.strip().upper(), sy_item=request.sy_item.strip(),
            customer_name=request.customer_name.strip(), treatment=request.treatment.strip(),
            process=request.process.strip(), color=request.color.strip(), quantity_m=request.quantity_m,
            sales_note=request.sales_note.strip(), created_by=access.username(user),
            created_by_name=access.display_name(user),
        ))  # fmt: skip
        self.logger.info("UC-87 quote request %s for %s (%s)", saved.request_no, doc_no, target)
        emails = EmailBusiness()  # BR-148 E-07: every quoter of the right kind
        role = QUOTERS[saved.kind]
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        outcome = notify(self._mailer or self.mailer, emails.resolve, emails.quote_request_new(saved),
                         lambda book: emails.holders(book, (role,)), access.username(user),
                         access.display_name(user))  # fmt: skip
        note, warning = outcome_texts([outcome])
        return MessageResponse(message=f"Đã gửi yêu cầu báo giá {saved.request_no} cho ngành TCDN.", email_note=note,
                               email_warning=warning)  # fmt: skip
