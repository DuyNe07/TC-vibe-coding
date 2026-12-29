"""UC-88 ngành "Nhận làm" / "Dùng giá có sẵn" / "Từ chối" một yêu cầu báo giá; UC-89 Sales "Hủy yêu cầu" (phase 2,
2026-12-03, BR-144). "Dùng giá có sẵn" writes the price into the document while it can still be edited."""

from datetime import UTC, date, datetime
from typing import Any

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.dyeing_job_business import DyeingJobBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.quote_pick_business import QuotePickBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.quote_dto import RequestAction, UpdateQuoteRequestRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.costsheet import CostsheetHistory
from backend.features.woven_costing.models.costsheet_input import QuotePick
from backend.features.woven_costing.models.enums import (
    OPEN_REQUEST_STATUSES,
    DyePlant,
    HistoryAction,
    QuoteRequestKind,
    QuoteRequestStatus,
    ReviewDocType,
)
from backend.features.woven_costing.models.quote_request import QuoteRequest
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts
from backend.features.woven_costing.repositories.quote_data import items_in_use, quotes_in_use
from backend.features.woven_costing.repositories.quote_repository import (
    ChemicalQuoteRepository,
    ItemQuoteRepository,
    QuoteRequestRepository,
)


class UpdateQuoteRequestService(BaseService[UpdateQuoteRequestRequest, MessageResponse]):
    exclusive = (
        ChemicalQuoteRepository,
        ItemQuoteRepository,
        QuoteRequestRepository,
        CostsheetRepository,
        DyeingJobRepository,
    )

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: UpdateQuoteRequestRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        repository = QuoteRequestRepository()
        found = repository.get(request.request_id)
        if found is None:
            raise CostsheetNotFoundError("Không tìm thấy yêu cầu báo giá.")
        business = QuoteRequestBusiness()
        username, name, now = access.username(user), access.display_name(user), datetime.now(UTC)
        if request.action == RequestAction.CANCEL:
            access.ensure_use_case(user, "UC-89")
            if found.created_by != username and not access.is_so(user):
                raise CostsheetNotFoundError("Chỉ người gửi yêu cầu được hủy yêu cầu.")
            business.ensure_status(found, OPEN_REQUEST_STATUSES)
            repository.update(found.model_copy(update={"status": QuoteRequestStatus.CANCELLED}))
            return MessageResponse(message=f"Đã hủy yêu cầu {found.request_no}.")
        access.ensure_use_case(user, "UC-88")
        business.ensure_answerer(access.roles(user), found)
        if request.action == RequestAction.TAKE:
            business.ensure_status(found, (QuoteRequestStatus.NEW,))
            repository.update(found.model_copy(update={"status": QuoteRequestStatus.WORKING, "assignee": username,
                                                       "assignee_name": name}))  # fmt: skip
            return MessageResponse(message=f"Đã nhận làm yêu cầu {found.request_no}.")
        if request.action == RequestAction.REJECT:
            reason = business.ensure_reason(request.reason)
            business.ensure_status(found, OPEN_REQUEST_STATUSES)
            saved = repository.update(found.model_copy(update={
                "status": QuoteRequestStatus.REJECTED, "reject_reason": reason, "answered_at": now,
                "assignee": found.assignee or username, "assignee_name": found.assignee_name or name}))  # fmt: skip
            note, warning = self._answered(saved, username, name)
            return MessageResponse(message=f"Đã từ chối yêu cầu {found.request_no}.", email_note=note,
                                   email_warning=warning)  # fmt: skip
        business.ensure_status(found, OPEN_REQUEST_STATUSES)  # USE_EXISTING
        picks = QuotePickBusiness()
        code = request.code.strip()
        if found.kind == QuoteRequestKind.PROCESS:
            item = items_in_use().get(code)
            picks.ensure_found(item is not None and item.usable, code)
            assert item is not None
            pick = picks.pick_item(item)
        else:
            quote = quotes_in_use().get(code)
            picks.ensure_found(quote is not None and quote.usable, code)
            assert quote is not None
            pick = picks.pick(quote)
        applied = self._apply(found, pick, username, name)
        saved = repository.update(found.model_copy(update={
            "status": QuoteRequestStatus.DONE, "answer_code": pick.code, "answered_at": now, "applied": applied,
            "assignee": found.assignee or username, "assignee_name": found.assignee_name or name,
        }))  # fmt: skip
        self.logger.info("UC-88 request %s answered with %s (applied=%s)", found.request_no, pick.code, applied)
        note, warning = self._answered(saved, username, name)
        return MessageResponse(message=f"Đã trả lời yêu cầu {found.request_no} bằng {pick.code}.", email_note=note,
                               email_warning=warning)  # fmt: skip

    def _answered(self, request: QuoteRequest, username: str, name: str) -> tuple[str, str]:
        """BR-148 E-08 to the sales person who asked."""
        emails = EmailBusiness()
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        outcome = notify(self._mailer or self.mailer, emails.resolve, emails.quote_request_answered(request),
                         [request.created_by], username, name)  # fmt: skip
        return outcome_texts([outcome])

    def _apply(self, request: QuoteRequest, pick: QuotePick, username: str, name: str) -> bool:
        """BR-144: the price goes into the document while it is Nháp / Trả lại (same as UC-78)."""
        requests = QuoteRequestBusiness()
        if request.doc_type == ReviewDocType.COSTSHEET:
            sheets = CostsheetRepository()
            sheet = sheets.get(request.doc_id)
            if sheet is None or not sheet.is_editable_status or sheet.dye_plant != DyePlant.TCDN:
                return False
            tcdn = requests.apply(sheet.tcdn_dyeing, request, pick)
            if tcdn is None:
                return False
            sheet = CostsheetBusiness().recalculate(sheet.model_copy(update={"tcdn_dyeing": tcdn}),
                                                    load_costing_data(sheet.tcfno), date.today())  # fmt: skip
            sheet = sheets.update(sheet)
            CostsheetHistoryRepository().add(CostsheetHistory(
                costsheet_no=sheet.costsheet_no, version=sheet.version, action=HistoryAction.SAVE, by=username,
                by_name=name, comment=f"Ngành TCDN báo giá {pick.code}",
            ))  # fmt: skip
            return True
        jobs = DyeingJobRepository()
        job = jobs.get(request.doc_id)
        if job is None or not job.is_editable_status or job.dye_plant != DyePlant.TCDN:
            return False
        index = request.line_no if request.line_no is not None else -1
        if not 0 <= index < len(job.lines):
            return False
        line = job.lines[index]
        if pick.items is not None and request.quote_kind is None:
            line = line.model_copy(update={"quoted_items": pick.items, "item_quote": pick})
        else:
            tcdn = requests.apply(line.tcdn_dyeing, request, pick)
            if tcdn is None:
                return False
            line = line.model_copy(update={"tcdn_dyeing": tcdn})
        lines = list(job.lines)
        lines[index] = line
        jobs.update(DyeingJobBusiness().recalculate(job.model_copy(update={"lines": lines}), load_costing_data("")))
        return True
