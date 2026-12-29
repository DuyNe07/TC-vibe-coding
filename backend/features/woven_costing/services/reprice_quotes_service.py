"""UC-79 tick các dòng cần cập nhật -> phiên bản mới Chờ duyệt với giá theo bảng đơn giá mới (phase 2, 2026-12-03,
BR-139). The approved version stays in use until the new one is approved (BR-137)."""

from datetime import date
from typing import Any

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.item_quote_business import ItemQuoteBusiness
from backend.features.woven_costing.dto.quote_dto import QuoteActionResponse, QuoteTarget, RepriceRequest
from backend.features.woven_costing.models.enums import QuoteStatus, RoleCode
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, quotes_in_use, rate_on
from backend.features.woven_costing.repositories.quote_repository import ChemicalQuoteRepository, ItemQuoteRepository


class RepriceQuotesService(BaseService[RepriceRequest, QuoteActionResponse]):
    exclusive = (ChemicalQuoteRepository, ItemQuoteRepository)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: RepriceRequest) -> QuoteActionResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-79")
        today = date.today()
        prices = ChemicalPriceBusiness()
        price_list = prices.ensure_effective(prices.effective(price_lists(), today), today)
        rate = rate_on(today) or price_list.exchange_rate
        norms = norm_set_on(today)
        username, name = access.username(user), access.display_name(user)
        created: list[str] = []
        failed: list[str] = []
        rows: list[dict[str, str]] = []
        emails = EmailBusiness()
        base = {"status": QuoteStatus.WAITING, "created_by": username, "created_by_name": name, "approved_by": "",
                "approved_by_name": "", "approved_at": None, "return_reason": "", "request_no": ""}  # fmt: skip
        if request.target == QuoteTarget.CHEMICAL:
            business = ChemicalQuoteBusiness()
            repository = ChemicalQuoteRepository()
            for quote_id in request.quote_ids:
                quote = repository.get(quote_id)
                if quote is None or quote.status != QuoteStatus.APPROVED:
                    continue
                versions = repository.versions(quote.quote_code)
                if versions[-1].id != quote.id:
                    failed.append(f"{quote.quote_code}: đã có phiên bản mới hơn.")
                    continue
                result = business.calculate(quote, price_list, rate, norms.tables)
                data = quote.model_dump(exclude={"id", "created_at", "updated_at"}) | base | {
                    "version": quote.version + 1, "result": result, "updated_on": today}  # fmt: skip
                new = repository.add(type(quote)(**data))
                created.append(quote.quote_code)
                rows.append(emails.quote_row(new.quote_code, new.version, new.sy_item or new.item_code,
                                             new.customer_name, new.result.price_vnd, name))  # fmt: skip
        else:
            access.ensure_use_case(user, "UC-83")
            in_use = quotes_in_use()
            items = ItemQuoteRepository()
            for quote_id in request.quote_ids:
                quote = items.get(quote_id)
                if quote is None or quote.status != QuoteStatus.APPROVED:
                    continue
                versions = items.versions(quote.item_quote_no)
                if versions[-1].id != quote.id:
                    failed.append(f"{quote.item_quote_no}: đã có phiên bản mới hơn.")
                    continue
                result = ItemQuoteBusiness().calculate(
                    quote, norms.tables, norms.norm_set_code, price_list, rate,
                    lambda code: in_use[code].result.price_vnd if code in in_use and in_use[code].usable else None,
                )  # fmt: skip
                data = quote.model_dump(exclude={"id", "created_at", "updated_at"}) | base | {
                    "version": quote.version + 1, "result": result, "quote_date": today}  # fmt: skip
                new_item = items.add(type(quote)(**data))
                created.append(quote.item_quote_no)
                rows.append(emails.quote_row(new_item.item_quote_no, new_item.version, new_item.item_code,
                                             new_item.customer_name, new_item.result.total, name))  # fmt: skip
        self.logger.info("UC-79 repriced %s", created)
        note = warning = ""
        if rows:  # BR-148 E-09 (UC-79): the new versions wait for the heads of the TCDN plant
            notice = emails.quotes_waiting(rows, name, request.target == QuoteTarget.CHEMICAL)
            self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
            outcome = notify(self._mailer or self.mailer, emails.resolve, notice,
                             lambda book: emails.holders(book, (RoleCode.TRUONG_NGANH_TCDN.value,)), username, name)  # fmt: skip
            note, warning = outcome_texts([outcome])
        return QuoteActionResponse(message=f"Đã tạo {len(created)} phiên bản mới chờ duyệt.", failed=failed,
                                   email_note=note, email_warning=warning)  # fmt: skip
