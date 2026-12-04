"""4.32 (phase 2, 2026-12-03): chemical price list uploaded by SO, one entity per upload (BR-132)."""

from datetime import date
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.enums import Currency
from backend.features.woven_costing.models.seed_quotes import SEED_CHEMICAL_BLENDS

ZERO = Decimal(0)


class ChemicalRow(BaseValueObject):
    """4.32a one chemical: price as written (base_price + currency) and in đ/kg."""

    name: str
    short_name: str = ""
    base_price: Decimal = ZERO
    currency: Currency = Currency.VND
    price_per_kg: Decimal = ZERO
    unit: str = "KG"
    supplier: str = ""
    month: str = ""


class BlendPart(BaseValueObject):
    chemical: str
    parts: Decimal = ZERO


class ChemicalBlend(BaseValueObject):
    """4.32b a chemical mixed from others (WP20 = 200 ET-2000 + 1.074 Toluene)."""

    name: str
    parts: list[BlendPart] = Field(default_factory=list)


def seed_blends() -> list[ChemicalBlend]:
    return [
        ChemicalBlend(name=name, parts=[BlendPart(chemical=c, parts=Decimal(p)) for c, p in parts])
        for name, parts in SEED_CHEMICAL_BLENDS
    ]


class ChemicalPriceList(BaseEntity):
    """4.32 one uploaded price list with its effective date and exchange rate."""

    price_list_code: str
    effective_from: date
    exchange_rate: Decimal
    file_name: str = ""
    note: str = Field(default="", max_length=300)
    uploaded_by: str = ""
    uploaded_by_name: str = ""
    rows: list[ChemicalRow] = Field(default_factory=list)
    blends: list[ChemicalBlend] = Field(default_factory=seed_blends)
