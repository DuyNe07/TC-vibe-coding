"""Phase 2 (2026-12-03): what the quote services read together - the price lists, the quote versions in use, the norm
set and exchange rate of a day (pure data access, no decision)."""

from collections import defaultdict
from datetime import date
from decimal import Decimal

from backend.features.woven_costing.models.chemical_price import ChemicalPriceList
from backend.features.woven_costing.models.chemical_quote import ChemicalQuote
from backend.features.woven_costing.models.enums import QuoteStatus
from backend.features.woven_costing.models.item_quote import ItemQuote
from backend.features.woven_costing.models.norm_set import NormSet
from backend.features.woven_costing.repositories.master_repository import ExchangeRateRepository
from backend.features.woven_costing.repositories.norm_repository import NormSetRepository
from backend.features.woven_costing.repositories.quote_repository import (
    ChemicalPriceListRepository,
    ChemicalQuoteRepository,
    ItemQuoteRepository,
)


def price_lists() -> list[ChemicalPriceList]:
    return ChemicalPriceListRepository().ordered()


def norm_set_on(day: date) -> NormSet:
    """The norm set in force on ``day`` (the oldest one before the first set)."""
    repository = NormSetRepository()
    return repository.effective_on(day) or repository.list_with_seed()[-1]


def rate_on(day: date) -> Decimal | None:
    found = ExchangeRateRepository().for_month(day.month, day.year)
    return found.rate if found else None


def quote_versions() -> dict[str, list[ChemicalQuote]]:
    """Quote code -> its versions (oldest first)."""
    grouped: dict[str, list[ChemicalQuote]] = defaultdict(list)
    for quote in ChemicalQuoteRepository().list_all():
        grouped[quote.quote_code].append(quote)
    return {code: sorted(rows, key=lambda q: (q.version, q.created_at)) for code, rows in grouped.items()}


def quotes_in_use() -> dict[str, ChemicalQuote]:
    """Quote code -> the latest approved version (BR-137)."""
    found: dict[str, ChemicalQuote] = {}
    for code, rows in quote_versions().items():
        approved = [q for q in rows if q.status == QuoteStatus.APPROVED]
        if approved:
            found[code] = approved[-1]
    return found


def item_versions() -> dict[str, list[ItemQuote]]:
    grouped: dict[str, list[ItemQuote]] = defaultdict(list)
    for quote in ItemQuoteRepository().list_all():
        grouped[quote.item_quote_no].append(quote)
    return {no: sorted(rows, key=lambda q: (q.version, q.created_at)) for no, rows in grouped.items()}


def items_in_use() -> dict[str, ItemQuote]:
    found: dict[str, ItemQuote] = {}
    for number, rows in item_versions().items():
        approved = [q for q in rows if q.status == QuoteStatus.APPROVED]
        if approved:
            found[number] = approved[-1]
    return found
