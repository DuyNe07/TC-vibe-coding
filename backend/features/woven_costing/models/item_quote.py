"""4.34 (phase 2, 2026-12-03): item quote of the TCDN dyeing plant, the whole dyeing process of one item / OC priced
from the production time of each stage (BR-140, BR-141). One entity per version."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.enums import QuoteStatus

ZERO = Decimal(0)
DEFAULT_OUTPUT_M = Decimal(1000)


class StageChemical(BaseValueObject):
    """4.34b one chemical of a stage: kg used for the output of the stage."""

    chemical: str = ""
    concentration: str = ""
    amount: Decimal | None = None


class ItemStage(BaseValueObject):
    """4.34a one stage: 4.5.14 row (workshop + stage), minutes, output; loss / shrink division None = automatic."""

    workshop: str = ""
    stage: str = ""
    minutes: Decimal | None = None
    output_m: Decimal | None = DEFAULT_OUTPUT_M
    loss_rate: Decimal | None = None
    divide_shrink: bool | None = None
    quote_code: str = ""
    chemicals: list[StageChemical] = Field(default_factory=list)
    note: str = ""


class StageChemicalResult(BaseValueObject):
    chemical: str = ""
    per_m: Decimal = ZERO  # kg / m
    unit_price: Decimal = ZERO  # đ / kg
    unit: str = ""
    amount: Decimal = ZERO  # đ / m before shrink / loss
    missing: bool = False


class ItemStageResult(BaseValueObject):
    label: str = ""
    loss_rate: Decimal = ZERO
    divide_shrink: bool = True
    items: CostItems = Field(default_factory=CostItems)
    chemicals: list[StageChemicalResult] = Field(default_factory=list)
    total: Decimal = ZERO
    usd: Decimal | None = None


class ItemQuoteResult(BaseValueObject):
    """4.34c read only, stored with the version."""

    calculated: bool = False
    shrinkage: Decimal = ZERO
    stages: list[ItemStageResult] = Field(default_factory=list)
    items: CostItems = Field(default_factory=CostItems)
    total: Decimal = ZERO
    usd: Decimal | None = None
    norm_set_code: str = ""
    price_list_code: str = ""
    exchange_rate: Decimal | None = None
    missing_chemicals: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class ItemQuote(BaseEntity):
    """4.34 one version of an item quote."""

    item_quote_no: str
    version: int = 1
    item_code: str = ""
    oc_no: str = ""
    customer_name: str = ""
    sy_item: str = ""
    weft_density_greige: Decimal | None = None
    weft_density_finished: Decimal | None = None
    quote_date: date
    process_text: str = Field(default="", max_length=500)
    note: str = Field(default="", max_length=1000)
    stages: list[ItemStage] = Field(default_factory=list)
    result: ItemQuoteResult = Field(default_factory=ItemQuoteResult)
    status: QuoteStatus = QuoteStatus.DRAFT
    request_no: str = ""
    created_by: str = ""
    created_by_name: str = ""
    approved_by: str = ""
    approved_by_name: str = ""
    approved_at: datetime | None = None
    return_reason: str = ""

    @property
    def usable(self) -> bool:
        return self.status == QuoteStatus.APPROVED and self.result.calculated
