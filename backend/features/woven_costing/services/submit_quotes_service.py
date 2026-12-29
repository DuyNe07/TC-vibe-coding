"""UC-77 Gửi duyệt báo giá hóa chất / báo giá từng mặt hàng (phase 2, 2026-12-03, BR-138, BR-141, BR-144)."""

from typing import Any

from backend.core.base import BaseService
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_quote_business import EDITABLE, ChemicalQuoteBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.item_quote_business import ItemQuoteBusiness
from backend.features.woven_costing.dto.quote_dto import QuoteActionResponse, QuoteTarget, SubmitQuotesRequest
from backend.features.woven_costing.models.enums import QuoteRequestStatus, QuoteStatus, RoleCode
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts
from backend.features.woven_costing.repositories.quote_repository import (
    ChemicalQuoteRepository,
    ItemQuoteRepository,
    QuoteRequestRepository,
)


class SubmitQuotesService(BaseService[SubmitQuotesRequest, QuoteActionResponse]):
    exclusive = (ChemicalQuoteRepository, ItemQuoteRepository, QuoteRequestRepository)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: SubmitQuotesRequest) -> QuoteActionResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-77")
        sent: list[str] = []
        failed: list[str] = []
        numbers: list[str] = []
        rows: list[dict[str, str]] = []
        emails = EmailBusiness()
        if request.target == QuoteTarget.CHEMICAL:
            access.ensure_use_case(user, "UC-76")
            repository = ChemicalQuoteRepository()
            business = ChemicalQuoteBusiness()
            for quote_id in request.quote_ids:
                quote = repository.get(quote_id)
                if quote is None:
                    continue
                try:
                    business.ensure_submittable(quote)
                except AppError as error:
                    failed.append(f"{quote.quote_code}: {error}")
                    continue
                repository.update(quote.model_copy(update={"status": QuoteStatus.WAITING}))
                sent.append(quote.quote_code)
                numbers.append(quote.request_no)
                rows.append(emails.quote_row(quote.quote_code, quote.version, quote.sy_item or quote.item_code,
                                             quote.customer_name, quote.result.price_vnd, quote.created_by_name))  # fmt: skip
        else:
            access.ensure_use_case(user, "UC-82")
            items = ItemQuoteRepository()
            item_business = ItemQuoteBusiness()
            checker = ChemicalQuoteBusiness()
            for quote_id in request.quote_ids:
                quote = items.get(quote_id)
                if quote is None:
                    continue
                try:
                    checker.ensure_status(quote.item_quote_no, quote.status, EDITABLE)
                    item_business.ensure_complete(quote)
                except AppError as error:
                    failed.append(f"{quote.item_quote_no}: {error}")
                    continue
                items.update(quote.model_copy(update={"status": QuoteStatus.WAITING}))
                sent.append(quote.item_quote_no)
                numbers.append(quote.request_no)
                rows.append(emails.quote_row(quote.item_quote_no, quote.version, quote.item_code, quote.customer_name,
                                             quote.result.total, quote.created_by_name))  # fmt: skip
        self._requests_waiting([n for n in numbers if n])
        self.logger.info("UC-77 %s sent: %s", request.target.value, sent)
        message = f"Đã gửi duyệt {', '.join(sent)}." if sent else "Chưa gửi duyệt được báo giá nào."
        note = warning = ""
        if rows:  # BR-148 E-09: one e-mail for the whole action to every head of the TCDN plant
            name = access.display_name(user)
            notice = emails.quotes_waiting(rows, name, request.target == QuoteTarget.CHEMICAL)
            self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
            outcome = notify(self._mailer or self.mailer, emails.resolve, notice,
                             lambda book: emails.holders(book, (RoleCode.TRUONG_NGANH_TCDN.value,)),
                             access.username(user), name)  # fmt: skip
            note, warning = outcome_texts([outcome])
        return QuoteActionResponse(message=message, failed=failed, email_note=note, email_warning=warning)

    def _requests_waiting(self, numbers: list[str]) -> None:
        """BR-144: the request answered by a quote sent for approval becomes "Chờ duyệt"."""
        repository = QuoteRequestRepository()
        for number in numbers:
            for found in repository.find_by(request_no=number):
                if found.status in (QuoteRequestStatus.NEW, QuoteRequestStatus.WORKING):
                    repository.update(found.model_copy(update={"status": QuoteRequestStatus.WAITING}))
