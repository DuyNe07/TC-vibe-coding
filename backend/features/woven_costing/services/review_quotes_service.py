"""UC-78 Trưởng ngành duyệt / trả lại / ngưng dùng báo giá (phase 2, 2026-12-03, BR-138, BR-141, BR-144): an
approved answer of a quote request is written into the Sales document while it can still be edited."""

from datetime import UTC, date, datetime
from typing import Any

from backend.core.base import BaseService, ensure_unchanged
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.dyeing_job_business import DyeingJobBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.quote_pick_business import QuotePickBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.dto.quote_dto import (
    QuoteActionResponse,
    QuoteTarget,
    ReviewAction,
    ReviewQuotesRequest,
)
from backend.features.woven_costing.models.access import USE_CASE_ROLES
from backend.features.woven_costing.models.costsheet import CostsheetHistory
from backend.features.woven_costing.models.costsheet_input import QuotePick
from backend.features.woven_costing.models.enums import (
    DyePlant,
    HistoryAction,
    QuoteRequestStatus,
    QuoteStatus,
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
from backend.features.woven_costing.repositories.quote_repository import (
    ChemicalQuoteRepository,
    ItemQuoteRepository,
    QuoteRequestRepository,
)


class ReviewQuotesService(BaseService[ReviewQuotesRequest, QuoteActionResponse]):
    exclusive = (
        ChemicalQuoteRepository,
        ItemQuoteRepository,
        QuoteRequestRepository,
        CostsheetRepository,
        DyeingJobRepository,
    )

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: ReviewQuotesRequest) -> QuoteActionResponse:
        access = AccessBusiness()
        user = self.current_user
        business = ChemicalQuoteBusiness()
        business.ensure_approver(access.has_any(user, USE_CASE_ROLES["UC-78"]))
        reason = business.ensure_reason(request.reason) if request.action == ReviewAction.RETURN else ""
        username, name, now = access.username(user), access.display_name(user), datetime.now(UTC)
        done, failed = [], []
        emails = EmailBusiness()
        by_creator: dict[str, list[dict[str, str]]] = {}
        answered: list[QuoteRequest] = []
        chemical = request.target == QuoteTarget.CHEMICAL
        repository = ChemicalQuoteRepository() if chemical else ItemQuoteRepository()
        ensure_unchanged(request.data_stamp, [repository.get(i) for i in request.quote_ids])
        for quote_id in request.quote_ids:
            quote = repository.get(quote_id)
            if quote is None:
                continue
            code = quote.quote_code if chemical else quote.item_quote_no  # type: ignore[union-attr]
            try:
                if request.action == ReviewAction.STOP:
                    business.ensure_status(code, quote.status, (QuoteStatus.APPROVED,))
                    update = {"status": QuoteStatus.STOPPED}
                else:
                    business.ensure_status(code, quote.status, (QuoteStatus.WAITING,))
                    update = ({"status": QuoteStatus.RETURNED, "return_reason": reason}
                              if request.action == ReviewAction.RETURN
                              else {"status": QuoteStatus.APPROVED, "approved_by": username, "approved_by_name": name,
                                    "approved_at": now, "return_reason": ""})  # fmt: skip
            except AppError as error:
                failed.append(f"{code}: {error}")
                continue
            saved = repository.update(quote.model_copy(update=update))  # type: ignore[arg-type]
            done.append(code)
            label = saved.sy_item or saved.item_code if chemical else saved.item_code  # type: ignore[union-attr]
            price = saved.result.price_vnd if chemical else saved.result.total  # type: ignore[union-attr]
            by_creator.setdefault(saved.created_by, []).append(
                emails.quote_row(code, saved.version, label, saved.customer_name, price, reason=reason))  # fmt: skip
            if request.action == ReviewAction.APPROVE and saved.request_no:
                pick = (QuotePickBusiness().pick(saved) if chemical  # type: ignore[arg-type]
                        else QuotePickBusiness().pick_item(saved))  # type: ignore[arg-type]  # fmt: skip
                answered += self._answer(saved.request_no, pick, username, name, now)
            if request.action == ReviewAction.RETURN and saved.request_no:
                self._back_to_work(saved.request_no)
        verb = {ReviewAction.APPROVE: "duyệt", ReviewAction.RETURN: "trả lại", ReviewAction.STOP: "ngưng dùng"}
        self.logger.info("UC-78 %s %s: %s", request.action.value, request.target.value, done)
        message = f"Đã {verb[request.action]} {len(done)} báo giá." if done else "Chưa có báo giá nào được xử lý."
        word = {ReviewAction.APPROVE: "đã được duyệt", ReviewAction.RETURN: "bị trả lại",
                ReviewAction.STOP: "bị ngưng dùng"}[request.action]  # fmt: skip
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        mailer = self._mailer or self.mailer
        outcomes = [
            notify(mailer, emails.resolve, emails.quotes_decided(rows, word, name, chemical), [creator], username, name)
            for creator, rows in by_creator.items()
        ]  # BR-148 E-10, one per creator
        outcomes += [notify(mailer, emails.resolve, emails.quote_request_answered(r), [r.created_by], username, name)
                     for r in answered]  # BR-148 E-08  # fmt: skip
        note, warning = outcome_texts(outcomes)
        return QuoteActionResponse(message=message, failed=failed, email_note=note, email_warning=warning)

    def _back_to_work(self, number: str) -> None:
        repository = QuoteRequestRepository()
        for found in repository.find_by(request_no=number):
            if found.status == QuoteRequestStatus.WAITING:
                repository.update(found.model_copy(update={"status": QuoteRequestStatus.WORKING}))

    def _answer(self, number: str, pick: QuotePick, username: str, name: str, now: datetime) -> list[QuoteRequest]:
        """BR-144: request -> "Đã có giá"; the price goes into the document while it is Nháp / Trả lại."""
        repository = QuoteRequestRepository()
        answered: list[QuoteRequest] = []
        for found in repository.find_by(request_no=number):
            if found.status not in (QuoteRequestStatus.NEW, QuoteRequestStatus.WORKING, QuoteRequestStatus.WAITING):
                continue
            applied = self._apply(found, pick, username, name)
            answered.append(repository.update(found.model_copy(update={
                "status": QuoteRequestStatus.DONE, "answer_code": pick.code, "answered_at": now, "applied": applied,
                "assignee": found.assignee or username, "assignee_name": found.assignee_name or name,
            })))  # fmt: skip
        return answered

    def _apply(self, request: QuoteRequest, pick: QuotePick, username: str, name: str) -> bool:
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
        job = DyeingJobBusiness().recalculate(job.model_copy(update={"lines": lines}), load_costing_data(""))
        jobs.update(job)
        return True
