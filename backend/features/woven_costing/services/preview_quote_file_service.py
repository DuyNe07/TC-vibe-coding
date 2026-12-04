"""UC-75 "Kiểm tra" file báo giá hóa chất của ngành (chưa lưu) (phase 2, 2026-12-03, BR-133..BR-137, BR-146)."""

from collections import Counter
from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import imported_values
from backend.features.woven_costing.builders.quote_file_builders import QuoteFileReaderBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.master_business import MasterBusiness
from backend.features.woven_costing.dto.quote_dto import QuoteDiffDTO, QuoteFileRequest, QuoteFileResponse
from backend.features.woven_costing.models.chemical_quote import ChemicalQuote, ImportedQuote
from backend.features.woven_costing.models.enums import QuoteSource, QuoteStatus
from backend.features.woven_costing.repositories.master_repository import CustomerRepository
from backend.features.woven_costing.repositories.quote_data import norm_set_on, price_lists, rate_on
from backend.features.woven_costing.repositories.quote_repository import ChemicalQuoteRepository


class PreviewQuoteFileService(BaseService[QuoteFileRequest, QuoteFileResponse]):
    def execute(self, request: QuoteFileRequest) -> QuoteFileResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-75")
        MasterBusiness().ensure_file(request.file)
        today = date.today()
        prices = ChemicalPriceBusiness()
        price_list = prices.ensure_effective(prices.effective(price_lists(), today), today)
        rate = rate_on(today) or price_list.exchange_rate
        content = QuoteFileReaderBuilder(request.file).build()
        customers = sorted(c.name for c in CustomerRepository().list_all())

        def make(item: ImportedQuote, names: list[str], code: str, customer: str) -> ChemicalQuote:
            return ChemicalQuote(quote_code=code, customer_name=customer, status=QuoteStatus.APPROVED,
                                 source=QuoteSource.FILE, **imported_values(item, names))  # type: ignore[arg-type]  # fmt: skip

        plan = ChemicalQuoteBusiness().plan_import(content, price_list, rate, norm_set_on(today).tables, customers,
                                                   request.customer_map, ChemicalQuoteRepository().list_all(), make)  # fmt: skip
        counts = Counter(q.kind.value for q in plan.quotes)
        incomplete = sum(1 for q in plan.quotes if q.result.incomplete)
        return QuoteFileResponse(
            counts=dict(counts), total=len(plan.quotes),
            differences=[QuoteDiffDTO(**d.model_dump(), difference=(d.app_price - d.file_price)
                                      if d.app_price is not None and d.file_price is not None else None)
                         for d in plan.diffs],
            unmatched=plan.unmatched, customers=customers, incomplete=incomplete, skipped=plan.skipped,
            warnings=content.warnings,
            message=(f"File có {len(plan.quotes)} dòng giá mới: "
                     + ", ".join(f"{k} {v}" for k, v in counts.items())
                     + f"; {len(plan.diffs)} dòng khác giá file; {plan.skipped} mã đã có trên app được bỏ qua."),
        )  # fmt: skip
