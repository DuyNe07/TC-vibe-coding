"""UC-75 "Lưu" file báo giá hóa chất của ngành: the lines are stored Đã duyệt, source "File ban đầu" (phase 2,
2026-12-03, BR-137, BR-146)."""

from collections import Counter
from datetime import UTC, date, datetime

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import imported_values
from backend.features.woven_costing.builders.quote_file_builders import QuoteFileReaderBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.master_business import MasterBusiness
from backend.features.woven_costing.dto.quote_dto import QuoteFileRequest, QuoteFileResponse
from backend.features.woven_costing.models.chemical_quote import ChemicalQuote, ImportedQuote
from backend.features.woven_costing.models.enums import QuoteSource, QuoteStatus
from backend.features.woven_costing.repositories.master_repository import CustomerRepository
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, rate_on
from backend.features.woven_costing.repositories.quote_repository import ChemicalQuoteRepository


class ImportQuoteFileService(BaseService[QuoteFileRequest, QuoteFileResponse]):
    exclusive = (ChemicalQuoteRepository,)

    def execute(self, request: QuoteFileRequest) -> QuoteFileResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-75")
        MasterBusiness().ensure_file(request.file)
        today = date.today()
        prices = ChemicalPriceBusiness()
        price_list = prices.ensure_effective(prices.effective(price_lists(), today), today)
        rate = rate_on(today) or price_list.exchange_rate
        content = QuoteFileReaderBuilder(request.file).build()
        customers = sorted(c.name for c in CustomerRepository().list_all())
        username, name, now = access.username(user), access.display_name(user), datetime.now(UTC)

        def make(item: ImportedQuote, names: list[str], code: str, customer: str) -> ChemicalQuote:
            return ChemicalQuote(quote_code=code, customer_name=customer, status=QuoteStatus.APPROVED,
                                 source=QuoteSource.FILE, created_by=username, created_by_name=name,
                                 approved_by=username, approved_by_name=name, approved_at=now,
                                 **imported_values(item, names))  # type: ignore[arg-type]  # fmt: skip

        business = ChemicalQuoteBusiness()
        repository = ChemicalQuoteRepository()
        plan = business.plan_import(content, price_list, rate, norm_set_on(today).tables, customers,
                                    request.customer_map, repository.list_all(), make)  # fmt: skip
        business.ensure_customers_matched(plan.unmatched)  # BR-146
        repository.save_many(plan.quotes)
        # check after the write (2026-12-03 test: one write left 15 lines out): lines not found are written again
        stored = {q.id for q in repository.list_all()}
        missing = [q for q in plan.quotes if q.id not in stored]
        if missing:
            self.logger.warning("UC-75 %s lines not found after saving, written again", len(missing))
            for quote in missing:
                repository.add(quote)
        counts = Counter(q.kind.value for q in plan.quotes)
        incomplete = sum(1 for q in plan.quotes if q.result.incomplete)
        self.logger.info("UC-75 quote file %s: %s lines saved", content.file_name, len(plan.quotes))
        parts = ", ".join(f"{k} {v}" for k, v in counts.items())
        return QuoteFileResponse(
            counts=dict(counts), total=len(plan.quotes), incomplete=incomplete, skipped=plan.skipped,
            customers=customers, warnings=content.warnings,
            message=(f"Đã tải {len(plan.quotes)} dòng giá: {parts}; {len(plan.diffs)} dòng khác giá file; "
                     f"{incomplete} dòng Santa chưa đủ toa."),
        )  # fmt: skip
