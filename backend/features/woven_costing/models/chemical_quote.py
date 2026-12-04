"""4.33 (phase 2, 2026-12-03): chemical quote lines of the TCDN dyeing plant (Coating / Santa / Bonding / Tính năng
đặc biệt / Thuốc nhuộm đặc biệt), one entity per version of a quote code (BR-133..BR-139, BR-147)."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.enums import QuoteKind, QuoteSource, QuoteStatus

ZERO = Decimal(0)
DEFAULT_BONDING_WIDTH = Decimal(60)
DEFAULT_DYE_WEIGHT = Decimal(250)


class RecipeLine(BaseValueObject):
    """One chemical of a layer / recipe: ``amount`` = parts (Coating, Bonding), g/l (Santa) or the concentration of a
    special-dye line (``unit`` % or g/l, ``bath`` Nhuộm Cao áp / Nhuộm Kuster)."""

    chemical: str = ""
    amount: Decimal | None = None
    unit: str = ""
    bath: str = ""


class QuoteLayer(BaseValueObject):
    """4.33a one glue layer (Coating: ``glue_gy`` = gam keo / yard) or the single recipe of the other kinds."""

    glue_gy: Decimal | None = None
    lines: list[RecipeLine] = Field(default_factory=list)


class RecipeLineResult(BaseValueObject):
    chemical: str = ""
    quantity: Decimal = ZERO  # g / m (kg / m for a special dye)
    unit_price: Decimal = ZERO  # đ / g (đ / kg for a special dye)
    amount: Decimal = ZERO  # đ / m
    missing: bool = False  # not in the chemical price list (BR-132)


class LayerResult(BaseValueObject):
    lines: list[RecipeLineResult] = Field(default_factory=list)
    total: Decimal = ZERO


class QuoteResult(BaseValueObject):
    """Read only: price of the line (BR-133..BR-136, BR-147) and what it used."""

    calculated: bool = False
    layers: list[LayerResult] = Field(default_factory=list)
    extras: list[RecipeLineResult] = Field(default_factory=list)  # BR-147: CPB / Mercerzing / Suse
    price_vnd: Decimal | None = None  # None = "Chưa đủ toa" (BR-135) or nothing to price
    price_usd: Decimal | None = None
    incomplete: bool = False
    missing_chemicals: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    price_list_code: str = ""
    exchange_rate: Decimal | None = None


class ChemicalQuote(BaseEntity):
    """4.33 one version of a quote code."""

    quote_code: str
    kind: QuoteKind
    version: int = 1
    customer_name: str = ""  # "" = Tất cả khách hàng (BR-146)
    tc_item: str = ""
    sy_item: str = ""
    treatment: str = ""
    process: str = ""
    stage: str = ""
    machine: str = ""
    speed: str = ""
    viscosity: str = ""
    note: str = ""
    note2: str = ""
    width_inch: Decimal | None = None
    glue_g_m2: Decimal | None = None
    yards_per_100l: Decimal | None = None
    manual_price_vnd: Decimal | None = None
    # BR-147 special dye recipe
    item_code: str = ""
    color: str = ""
    recipe_no: str = ""
    standard_process: str = ""
    weight_g_m: Decimal | None = None
    layers: list[QuoteLayer] = Field(default_factory=list)
    result: QuoteResult = Field(default_factory=QuoteResult)
    file_price_vnd: Decimal | None = None  # price written in F-17 (UC-75 comparison)
    status: QuoteStatus = QuoteStatus.DRAFT
    updated_on: date | None = None
    source: QuoteSource = QuoteSource.APP
    request_no: str = ""
    created_by: str = ""
    created_by_name: str = ""
    approved_by: str = ""
    approved_by_name: str = ""
    approved_at: datetime | None = None
    return_reason: str = ""

    @property
    def price_vnd(self) -> Decimal | None:
        return self.result.price_vnd

    @property
    def usable(self) -> bool:
        """Sales may pick it (BR-138, BR-135)."""
        return self.status == QuoteStatus.APPROVED and self.result.price_vnd is not None and not self.result.incomplete


class ImportedLine(BaseValueObject):
    """F-17 one chemical of a recipe: candidate names (short name of row 4 first, full name of row 1, as the VLOOKUP
    of the file), amount, unit and bath (special dye)."""

    names: list[str] = Field(default_factory=list)
    amount: Decimal | None = None
    unit: str = ""
    bath: str = ""


class ImportedLayer(BaseValueObject):
    glue_gy: Decimal | None = None
    lines: list[ImportedLine] = Field(default_factory=list)


class ImportedQuote(BaseValueObject):
    """F-17 one quote code as written in the file (UC-75)."""

    kind: QuoteKind
    code: str = ""
    row: int = 0
    customer: str = ""
    tc_item: str = ""
    sy_item: str = ""
    treatment: str = ""
    process: str = ""
    stage: str = ""
    machine: str = ""
    speed: str = ""
    viscosity: str = ""
    note: str = ""
    note2: str = ""
    updated_on: date | None = None
    glue_g_m2: Decimal | None = None
    yards_per_100l: Decimal | None = None
    manual_price_vnd: Decimal | None = None
    item_code: str = ""
    color: str = ""
    recipe_no: str = ""
    standard_process: str = ""
    weight_g_m: Decimal | None = None
    file_price_vnd: Decimal | None = None
    layers: list[ImportedLayer] = Field(default_factory=list)


class QuoteFileContent(BaseValueObject):
    file_name: str = ""
    quotes: list[ImportedQuote] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ImportDiff(BaseValueObject):
    """UC-75: a code whose app price differs from the price written in the file."""

    code: str
    kind: QuoteKind
    sy_item: str = ""
    file_price: Decimal | None = None
    app_price: Decimal | None = None
    reason: str = ""


class ImportPlan(BaseValueObject):
    """UC-75 what "Lưu" would store."""

    quotes: list[ChemicalQuote] = Field(default_factory=list)
    skipped: int = 0
    unmatched: list[str] = Field(default_factory=list)
    diffs: list[ImportDiff] = Field(default_factory=list)


class SyMemory(BaseEntity):
    """BR-142: the SY name Sales last chose for a fabric code."""

    tcfno: str
    sy_item: str
