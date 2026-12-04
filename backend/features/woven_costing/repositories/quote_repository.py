"""Persistence of phase 2 (2026-12-03): chemical price lists 4.32, chemical quotes 4.33, SY memory (BR-142), item
quotes 4.34 and quote requests 4.35. Deleting = the delete flag of the framework."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.chemical_price import ChemicalPriceList
from backend.features.woven_costing.models.chemical_quote import ChemicalQuote, SyMemory
from backend.features.woven_costing.models.item_quote import ItemQuote
from backend.features.woven_costing.models.quote_request import QuoteRequest


class ChemicalPriceListRepository(SqlRepository[ChemicalPriceList]):
    def ordered(self) -> list[ChemicalPriceList]:
        """Latest effective date first."""
        return sorted(self.list_all(), key=lambda p: (p.effective_from, p.created_at), reverse=True)


class ChemicalQuoteRepository(SqlRepository[ChemicalQuote]):
    def versions(self, code: str) -> list[ChemicalQuote]:
        return sorted(self.find_by(quote_code=code), key=lambda q: q.version)


class SyMemoryRepository(SqlRepository[SyMemory]):
    def of(self, tcfno: str) -> SyMemory | None:
        rows = self.find_by(tcfno=tcfno.strip().upper())
        return max(rows, key=lambda r: r.updated_at) if rows else None


class ItemQuoteRepository(SqlRepository[ItemQuote]):
    def versions(self, number: str) -> list[ItemQuote]:
        return sorted(self.find_by(item_quote_no=number), key=lambda q: q.version)


class QuoteRequestRepository(SqlRepository[QuoteRequest]):
    def of_document(self, doc_id: str) -> list[QuoteRequest]:
        return self.find_by(doc_id=doc_id)
