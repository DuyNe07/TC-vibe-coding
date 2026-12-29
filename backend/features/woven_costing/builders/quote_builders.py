"""Phase 2 (2026-12-03): models <-> DTOs of the chemical price list, chemical quotes, item quotes and quote requests."""

from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBuilder, stamp_of
from backend.features.woven_costing.dto.costsheet_dto import QuoteItemsDTO, QuotePickDTO
from backend.features.woven_costing.dto.quote_dto import (
    BlendDTO,
    BlendPartDTO,
    ChemicalQuoteDTO,
    ChemicalQuoteInputDTO,
    ChemicalQuoteResponse,
    ChemicalRowDTO,
    ItemQuoteDTO,
    ItemQuoteInputDTO,
    ItemQuoteResponse,
    ItemQuoteResultDTO,
    PriceListResponse,
    PriceListSummaryDTO,
    QuoteOptionDTO,
    QuoteRequestDTO,
    QuoteResultDTO,
    StageOptionDTO,
)
from backend.features.woven_costing.models.chemical_price import (
    BlendPart,
    ChemicalBlend,
    ChemicalPriceList,
)
from backend.features.woven_costing.models.chemical_quote import (
    ChemicalQuote,
    ImportedQuote,
    QuoteLayer,
    RecipeLine,
)
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costsheet_input import QuotePick
from backend.features.woven_costing.models.enums import Currency, QuoteStatus
from backend.features.woven_costing.models.item_quote import ItemQuote, ItemStage, StageChemical
from backend.features.woven_costing.models.quote_request import QuoteRequest

INPUT_FIELDS = (
    "kind", "customer_name", "tc_item", "sy_item", "treatment", "process", "stage", "machine", "speed", "viscosity",
    "note", "note2", "width_inch", "glue_g_m2", "yards_per_100l", "manual_price_vnd", "item_code", "color",
    "recipe_no", "standard_process", "weight_g_m", "updated_on", "request_no",
)  # fmt: skip


def summary(price_list: ChemicalPriceList) -> PriceListSummaryDTO:
    return PriceListSummaryDTO(
        id=price_list.id, price_list_code=price_list.price_list_code, effective_from=price_list.effective_from,
        exchange_rate=price_list.exchange_rate, file_name=price_list.file_name,
        uploaded_by_name=price_list.uploaded_by_name, row_count=len(price_list.rows),
        usd_count=sum(1 for r in price_list.rows if r.currency == Currency.USD),
    )  # fmt: skip


def items_dto(items: CostItems | None) -> QuoteItemsDTO | None:
    return QuoteItemsDTO(**items.as_dict()) if items is not None else None


def pick_dto(pick: QuotePick) -> QuotePickDTO:
    return QuotePickDTO(code=pick.code, price=pick.price, updated_on=pick.updated_on, reason=pick.reason,
                        items=items_dto(pick.items))  # fmt: skip


def blends_from_dto(rows: Sequence[BlendDTO]) -> list[ChemicalBlend]:
    out = []
    for b in rows:
        parts = [BlendPart(chemical=p.chemical.strip(), parts=p.parts or Decimal(0)) for p in b.parts
                 if p.chemical.strip() and (p.parts or 0) > 0]  # fmt: skip
        if b.name.strip() and parts:
            out.append(ChemicalBlend(name=b.name.strip(), parts=parts))
    return out


class PriceListResponseBuilder(BaseBuilder[PriceListResponse]):
    def __init__(self, lists: Sequence[ChemicalPriceList], current: ChemicalPriceList | None,
                 blend_prices: dict[str, Decimal | None], can_edit: bool, default_rate: Decimal | None) -> None:  # fmt: skip
        self.lists = lists
        self.current = current
        self.blend_prices = blend_prices
        self.can_edit = can_edit
        self.default_rate = default_rate

    def build(self) -> PriceListResponse:
        c = self.current
        return PriceListResponse(
            lists=[summary(p) for p in self.lists],
            current=summary(c) if c else None,
            rows=[ChemicalRowDTO(**r.model_dump()) for r in (c.rows if c else [])],
            blends=[BlendDTO(name=b.name, parts=[BlendPartDTO(chemical=p.chemical, parts=p.parts) for p in b.parts],
                             price_per_kg=self.blend_prices.get(b.name)) for b in (c.blends if c else [])],
            can_edit=self.can_edit,
            default_rate=self.default_rate,
            data_stamp=stamp_of([c]),
        )  # fmt: skip


def layers_from_dto(dto: ChemicalQuoteInputDTO) -> list[QuoteLayer]:
    layers = []
    for layer in dto.layers:
        lines = [RecipeLine(chemical=ln.chemical.strip(), amount=ln.amount, unit=ln.unit.strip(), bath=ln.bath.strip())
                 for ln in layer.lines if ln.chemical.strip() or ln.amount]  # fmt: skip
        layers.append(QuoteLayer(glue_gy=layer.glue_gy, lines=lines))
    return layers


def quote_values(dto: ChemicalQuoteInputDTO) -> dict[str, object]:
    """The typed fields of UC-76 (texts stripped)."""
    values: dict[str, object] = {}
    for field in INPUT_FIELDS:
        value = getattr(dto, field)
        values[field] = value.strip() if isinstance(value, str) else value
    values["layers"] = layers_from_dto(dto)
    return values


def quote_dto(quote: ChemicalQuote, in_use: bool = False) -> ChemicalQuoteDTO:
    data = quote.model_dump(include=set(INPUT_FIELDS) | {
        "quote_code", "version", "status", "source", "file_price_vnd", "created_by_name", "approved_by_name",
        "approved_at", "return_reason", "layers"})  # fmt: skip
    stored_id = quote.id if quote.quote_code else None  # a line not saved yet has no code and no id
    return ChemicalQuoteDTO(**data, id=stored_id, result=QuoteResultDTO(**quote.result.model_dump()), in_use=in_use)


def imported_values(item: ImportedQuote, names: list[str]) -> dict[str, object]:
    """F-17 quote -> fields of a ChemicalQuote; ``names`` = resolved chemical name of every line, in order."""
    layers, k = [], 0
    for layer in item.layers:
        lines = []
        for line in layer.lines:
            lines.append(RecipeLine(chemical=names[k], amount=line.amount, unit=line.unit, bath=line.bath))
            k += 1
        layers.append(QuoteLayer(glue_gy=layer.glue_gy, lines=lines))
    return {
        "kind": item.kind, "tc_item": item.tc_item, "sy_item": item.sy_item, "treatment": item.treatment,
        "process": item.process, "stage": item.stage, "machine": item.machine, "speed": item.speed,
        "viscosity": item.viscosity, "note": item.note, "note2": item.note2, "updated_on": item.updated_on,
        "glue_g_m2": item.glue_g_m2, "yards_per_100l": item.yards_per_100l, "manual_price_vnd": item.manual_price_vnd,
        "item_code": item.item_code, "color": item.color, "recipe_no": item.recipe_no,
        "standard_process": item.standard_process, "weight_g_m": item.weight_g_m, "file_price_vnd": item.file_price_vnd,
        "layers": layers,
    }  # fmt: skip


class ChemicalQuoteResponseBuilder(BaseBuilder[ChemicalQuoteResponse]):
    def __init__(self, quote: ChemicalQuote, versions: Sequence[ChemicalQuote], actions: list[str], editable: bool,
                 warnings: list[str] | None = None, message: str = "") -> None:  # fmt: skip
        self.quote = quote
        self.versions = versions
        self.actions = actions
        self.editable = editable
        self.warnings = warnings or []
        self.message = message

    def build(self) -> ChemicalQuoteResponse:
        approved = [v for v in self.versions if v.status == QuoteStatus.APPROVED]
        in_use = approved[-1].id if approved else ""
        return ChemicalQuoteResponse(
            quote=quote_dto(self.quote, self.quote.id == in_use), data_stamp=stamp_of([self.quote]),
            versions=[quote_dto(v, v.id == in_use) for v in self.versions],
            actions=list(self.actions), editable=self.editable, warnings=self.warnings, message=self.message,
        )  # fmt: skip


# ---- item quotes ---------------------------------------------------------------------------------------------------
ITEM_FIELDS = ("item_code", "oc_no", "customer_name", "sy_item", "weft_density_greige", "weft_density_finished",
               "process_text", "note", "request_no")  # fmt: skip


def item_values(dto: ItemQuoteInputDTO) -> dict[str, object]:
    values: dict[str, object] = {}
    for field in ITEM_FIELDS:
        value = getattr(dto, field)
        values[field] = value.strip() if isinstance(value, str) else value
    values["stages"] = [
        ItemStage(workshop=s.workshop.strip(), stage=s.stage.strip(), minutes=s.minutes, output_m=s.output_m,
                  loss_rate=s.loss_rate, divide_shrink=s.divide_shrink, quote_code=s.quote_code.strip(),
                  note=s.note.strip(),
                  chemicals=[StageChemical(chemical=c.chemical.strip(), concentration=c.concentration.strip(),
                                           amount=c.amount) for c in s.chemicals if c.chemical.strip()])
        for s in dto.stages if s.stage.strip()
    ]  # fmt: skip
    return values


def item_dto(quote: ItemQuote, in_use: bool = False) -> ItemQuoteDTO:
    data = quote.model_dump(include=set(ITEM_FIELDS) | {
        "item_quote_no", "version", "status", "quote_date", "created_by_name", "approved_by_name", "approved_at",
        "return_reason", "stages"})  # fmt: skip
    result = quote.result.model_dump()
    stored_id = quote.id if quote.item_quote_no else None  # a quote not saved yet has no number and no id
    return ItemQuoteDTO(**data, id=stored_id, result=ItemQuoteResultDTO(**result), in_use=in_use)


class ItemQuoteResponseBuilder(BaseBuilder[ItemQuoteResponse]):
    def __init__(self, quote: ItemQuote, versions: Sequence[ItemQuote], actions: list[str], editable: bool,
                 options: list[StageOptionDTO], chemical_names: list[str], quote_codes: list[str],
                 message: str = "") -> None:  # fmt: skip
        self.quote = quote
        self.versions = versions
        self.actions = actions
        self.editable = editable
        self.options = options
        self.chemical_names = chemical_names
        self.quote_codes = quote_codes
        self.message = message

    def build(self) -> ItemQuoteResponse:
        approved = [v for v in self.versions if v.status == QuoteStatus.APPROVED]
        in_use = approved[-1].id if approved else ""
        return ItemQuoteResponse(
            quote=item_dto(self.quote, self.quote.id == in_use), data_stamp=stamp_of([self.quote]),
            versions=[item_dto(v, v.id == in_use) for v in self.versions],
            actions=list(self.actions), editable=self.editable, stage_options=self.options,
            chemical_names=self.chemical_names, quote_codes=self.quote_codes, message=self.message,
        )  # fmt: skip


# ---- picker / requests -----------------------------------------------------------------------------------------------
def option_dto(quote: ChemicalQuote) -> QuoteOptionDTO:
    return QuoteOptionDTO(
        code=quote.quote_code, sy_item=quote.sy_item, customer_name=quote.customer_name, treatment=quote.treatment,
        process=quote.process, item_code=quote.item_code, color=quote.color, recipe_no=quote.recipe_no,
        price=quote.result.price_vnd or Decimal(0), updated_on=quote.updated_on,
    )  # fmt: skip


def item_option_dto(quote: ItemQuote) -> QuoteOptionDTO:
    return QuoteOptionDTO(code=quote.item_quote_no, item_code=quote.item_code, customer_name=quote.customer_name,
                          oc_no=quote.oc_no, sy_item=quote.sy_item, process=quote.process_text,
                          price=quote.result.total, updated_on=quote.quote_date,
                          items=items_dto(quote.result.items))  # fmt: skip


def request_dto(request: QuoteRequest) -> QuoteRequestDTO:
    return QuoteRequestDTO(**request.model_dump(exclude={"assignee", "target_index", "updated_at"}))
