"""UC-76 Lưu nháp dòng báo giá hóa chất: new code, edit of a draft, or a new version of an approved code (phase 2,
2026-12-03, BR-133..BR-138, BR-147)."""

from datetime import date

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.quote_builders import ChemicalQuoteResponseBuilder, quote_values
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.dto.quote_dto import ChemicalQuoteRequest, ChemicalQuoteResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.access import USE_CASE_ROLES
from backend.features.woven_costing.models.chemical_quote import ChemicalQuote
from backend.features.woven_costing.models.enums import QuoteRequestStatus, QuoteSource, QuoteStatus
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, quote_versions, rate_on
from backend.features.woven_costing.repositories.quote_repository import (
    ChemicalQuoteRepository,
    QuoteRequestRepository,
)


class SaveChemicalQuoteService(BaseService[ChemicalQuoteRequest, ChemicalQuoteResponse]):
    exclusive = (ChemicalQuoteRepository, QuoteRequestRepository)

    def execute(self, request: ChemicalQuoteRequest) -> ChemicalQuoteResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-76")
        business = ChemicalQuoteBusiness()
        repository = ChemicalQuoteRepository()
        values = quote_values(request.quote)
        today = date.today()
        values["updated_on"] = values.get("updated_on") or today
        stored = repository.get(request.quote.id) if request.quote.id else None
        if request.quote.id and stored is None:
            raise CostsheetNotFoundError("Không tìm thấy báo giá hóa chất.")
        if stored is not None:
            ensure_unchanged(request.data_stamp, [stored])
            versions = repository.versions(stored.quote_code)
            if versions and versions[-1].id != stored.id:
                raise CostsheetNotFoundError(
                    f"{stored.quote_code} đã có phiên bản mới hơn. Mở phiên bản mới nhất để sửa."
                )
            values["kind"] = stored.kind  # the kind of a code never changes
        prices = ChemicalPriceBusiness()
        price_list = prices.effective(price_lists(), today)
        rate = rate_on(today) or (price_list.exchange_rate if price_list else None)
        username, name = access.username(user), access.display_name(user)
        if stored is None:
            code = business.next_code(request.quote.kind, list(quote_versions()))
            quote = ChemicalQuote(quote_code=code, created_by=username, created_by_name=name,
                                  source=QuoteSource.REQUEST if values.get("request_no") else QuoteSource.APP,
                                  **values)  # type: ignore[arg-type]  # fmt: skip
        elif business.new_version_needed(stored.status):
            quote = ChemicalQuote(quote_code=stored.quote_code, version=stored.version + 1, created_by=username,
                                  created_by_name=name, source=stored.source, file_price_vnd=stored.file_price_vnd,
                                  **values)  # type: ignore[arg-type]  # fmt: skip
        else:
            quote = stored.model_copy(update={**values, "status": QuoteStatus.DRAFT})
        quote = quote.model_copy(
            update={"result": business.calculate(quote, price_list, rate, norm_set_on(today).tables)}
        )
        if stored is None or business.new_version_needed(stored.status):
            quote = repository.add(quote)
        else:
            quote = repository.update(quote)
        self._take_request(quote, username, name)
        versions = repository.versions(quote.quote_code)
        can_edit = access.has_any(user, USE_CASE_ROLES["UC-76"])
        actions = business.actions(quote.status, True, can_edit, access.has_any(user, USE_CASE_ROLES["UC-78"]))
        warnings = list(quote.result.errors)
        duplicate = business.duplicate_of(quote, [v[-1] for v in quote_versions().values()])
        if duplicate:
            warnings.append(f"Đã có {duplicate} cùng tên SY, khách hàng, gia công, quy trình.")
        self.logger.info("UC-76 chemical quote %s v%s saved", quote.quote_code, quote.version)
        return ChemicalQuoteResponseBuilder(quote, versions, actions, True, warnings,
                                            f"Đã lưu {quote.quote_code} (Nháp).").build()  # fmt: skip

    def _take_request(self, quote: ChemicalQuote, username: str, name: str) -> None:
        """BR-144: a request answered by this quote becomes "Đang báo giá" for the quoter."""
        if not quote.request_no:
            return
        repository = QuoteRequestRepository()
        for found in repository.find_by(request_no=quote.request_no):
            if found.status == QuoteRequestStatus.NEW:
                QuoteRequestBusiness().ensure_status(found, (QuoteRequestStatus.NEW,))
                repository.update(found.model_copy(update={"status": QuoteRequestStatus.WORKING, "assignee": username,
                                                           "assignee_name": name}))  # fmt: skip
