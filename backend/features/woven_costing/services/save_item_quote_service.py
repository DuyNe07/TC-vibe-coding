"""UC-82 Lưu nháp báo giá từng mặt hàng: new number, edit of a draft, or a new version of an approved quote (phase
2, 2026-12-03, BR-140, BR-141)."""

from datetime import date

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.quote_builders import ItemQuoteResponseBuilder, item_values
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.item_quote_business import ItemQuoteBusiness
from backend.features.woven_costing.dto.quote_dto import ItemQuoteRequest, ItemQuoteResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.access import USE_CASE_ROLES
from backend.features.woven_costing.models.enums import QuoteRequestStatus, QuoteStatus
from backend.features.woven_costing.models.item_quote import ItemQuote
from backend.features.woven_costing.repositories.quote_data import (
    item_versions,
    norm_set_on,
    price_lists,
    quotes_in_use,
    rate_on,
)
from backend.features.woven_costing.repositories.quote_repository import ItemQuoteRepository, QuoteRequestRepository


class SaveItemQuoteService(BaseService[ItemQuoteRequest, ItemQuoteResponse]):
    exclusive = (ItemQuoteRepository, QuoteRequestRepository)

    def execute(self, request: ItemQuoteRequest) -> ItemQuoteResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-82")
        repository = ItemQuoteRepository()
        business = ItemQuoteBusiness()
        statuses = ChemicalQuoteBusiness()
        today = date.today()
        day = request.quote.quote_date or today
        values = {**item_values(request.quote), "quote_date": day}
        stored = repository.get(request.quote.id) if request.quote.id else None
        if request.quote.id and stored is None:
            raise CostsheetNotFoundError("Không tìm thấy báo giá từng mặt hàng.")
        if stored is not None:
            ensure_unchanged(request.data_stamp, [stored])
            versions = repository.versions(stored.item_quote_no)
            if versions and versions[-1].id != stored.id:
                raise CostsheetNotFoundError(
                    f"{stored.item_quote_no} đã có phiên bản mới hơn. Mở phiên bản mới nhất để sửa."
                )
        username, name = access.username(user), access.display_name(user)
        if stored is None:
            number = business.next_number(day, list(item_versions()))
            quote = ItemQuote(item_quote_no=number, created_by=username, created_by_name=name, **values)  # type: ignore[arg-type]
        elif statuses.new_version_needed(stored.status):
            quote = ItemQuote(item_quote_no=stored.item_quote_no, version=stored.version + 1, created_by=username,
                              created_by_name=name, **values)  # type: ignore[arg-type]  # fmt: skip
        else:
            quote = stored.model_copy(update={**values, "status": QuoteStatus.DRAFT})
        prices = ChemicalPriceBusiness()
        price_list = prices.effective(price_lists(), day)
        rate = rate_on(day) or (price_list.exchange_rate if price_list else None)
        norms = norm_set_on(day)
        in_use = quotes_in_use()
        result = business.calculate(
            quote, norms.tables, norms.norm_set_code, price_list, rate,
            lambda code: in_use[code].result.price_vnd if code in in_use and in_use[code].usable else None,
        )  # fmt: skip
        quote = quote.model_copy(update={"result": result})
        quote = (
            repository.add(quote)
            if stored is None or statuses.new_version_needed(stored.status)
            else repository.update(quote)
        )
        if quote.request_no:  # BR-144: the request is being answered
            requests = QuoteRequestRepository()
            for found in requests.find_by(request_no=quote.request_no):
                if found.status == QuoteRequestStatus.NEW:
                    requests.update(found.model_copy(update={"status": QuoteRequestStatus.WORKING, "assignee": username,
                                                             "assignee_name": name}))  # fmt: skip
        actions = statuses.actions(quote.status, True, True, access.has_any(user, USE_CASE_ROLES["UC-78"]))
        self.logger.info("UC-82 item quote %s v%s saved", quote.item_quote_no, quote.version)
        return ItemQuoteResponseBuilder(quote, repository.versions(quote.item_quote_no), actions, True, [], [], [],
                                        f"Đã lưu báo giá {quote.item_quote_no} (Nháp).").build()  # fmt: skip
