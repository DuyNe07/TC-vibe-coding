"""Item quotes of the TCDN dyeing plant (phase 2, 2026-12-03): BR-140 calculation (as the costsheet: loss of the
4.5.10 row, no shrink division for "Phụ trợ"), BR-141 numbers, versions and checks."""

from collections.abc import Callable, Sequence
from datetime import date
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness, chemical_key
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.business.numbers import ONE, ZERO, div, num, same_text
from backend.features.woven_costing.constants import TCDN_AUX_WORKSHOP
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.chemical_price import ChemicalPriceList
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.item_quote import (
    ItemQuote,
    ItemQuoteResult,
    ItemStage,
    ItemStageResult,
    StageChemicalResult,
)
from backend.features.woven_costing.models.norm_set import NormTables, TcdnMinuteRate

SIX = ("labor", "depreciation", "power", "fuel", "material", "overhead")


class ItemQuoteInputRule(BaseBusinessRule[Check]):
    code = "BR-140"
    message = "Báo giá từng mặt hàng chưa đủ thông tin."

    def is_satisfied_by(self, target: Check) -> bool:
        return not target.items

    def describe_violation(self, target: Check) -> str:
        return " ".join(target.items)


class ItemQuoteBusiness(BaseBusiness[ItemQuote]):
    def rules(self) -> Sequence[BaseBusinessRule[ItemQuote]]:
        return ()

    def shrinkage(self, quote: ItemQuote) -> Decimal:
        """BR-140: co = 1 - weft density greige / finished (< 0 -> 0)."""
        finished = num(quote.weft_density_finished)
        if finished <= 0:
            return ZERO
        return max(ONE - div(num(quote.weft_density_greige), finished), ZERO)

    def rate_row(self, tables: NormTables, stage: ItemStage) -> TcdnMinuteRate | None:
        return next((r for r in tables.tcdn_minute_rates
                     if same_text(r.workshop, stage.workshop) and same_text(r.stage, stage.stage)), None)  # fmt: skip

    def default_loss(self, tables: NormTables, row: TcdnMinuteRate | None) -> Decimal:
        """BR-140: loss of the "công đoạn costsheet" row of 4.5.10 (no row -> 0)."""
        if row is None or not row.costsheet_stage:
            return ZERO
        found = NormLookupBusiness(tables).tcdn_process(row.costsheet_stage)
        return found.loss_rate if found is not None else ZERO

    def default_divide(self, row: TcdnMinuteRate | None, stage: ItemStage) -> bool:
        workshop = row.workshop if row is not None else stage.workshop
        return not same_text(workshop, TCDN_AUX_WORKSHOP)

    def stage_defaults(self, tables: NormTables) -> list[tuple[TcdnMinuteRate, Decimal, bool]]:
        """Screen 14: every 4.5.14 stage with its default loss and shrink division (BR-140)."""
        return [
            (row, self.default_loss(tables, row), self.default_divide(row, ItemStage()))
            for row in tables.tcdn_minute_rates
        ]

    def calculate(
        self,
        quote: ItemQuote,
        tables: NormTables,
        norm_set_code: str,
        price_list: ChemicalPriceList | None,
        rate: Decimal | None,
        quote_price: Callable[[str], Decimal | None],
    ) -> ItemQuoteResult:
        """BR-140. ``quote_price(code)`` = đ/m of an approved chemical quote line (None when not usable)."""
        prices = ChemicalPriceBusiness()
        index = prices.index(price_list)
        co = self.shrinkage(quote)
        result = ItemQuoteResult(calculated=True, shrinkage=co, norm_set_code=norm_set_code,
                                 price_list_code=price_list.price_list_code if price_list else "",
                                 exchange_rate=rate)  # fmt: skip
        if num(quote.weft_density_finished) <= 0:
            result.errors.append("Mật độ ngang thành phẩm phải lớn hơn 0.")
        total_items = CostItems()
        for number, stage in enumerate(quote.stages, start=1):
            row = self.rate_row(tables, stage)
            if row is None:
                result.errors.append(f"Công đoạn {stage.stage} chưa có đơn giá theo phút trong bộ định mức.")
            minutes, output = num(stage.minutes), num(stage.output_m)
            if minutes <= 0 or output <= 0:
                result.errors.append(f"Dòng {number}: thời gian và sản lượng phải lớn hơn 0.")
            loss = stage.loss_rate if stage.loss_rate is not None else self.default_loss(tables, row)
            divide = stage.divide_shrink if stage.divide_shrink is not None else self.default_divide(row, stage)
            scale = div(div(ONE, ONE - co if divide else ONE), ONE - loss)
            base = div(minutes, output)
            rates = row.rates if row is not None else CostItems()
            items = CostItems(**{f: getattr(rates, f) * base * scale for f in SIX})
            chemicals: list[StageChemicalResult] = []
            if stage.quote_code.strip():
                price = quote_price(stage.quote_code.strip())
                if price is None:
                    result.errors.append(f"Mã {stage.quote_code} chưa có giá đã duyệt.")
                chemical = div(num(price), ONE - loss)
            else:
                for c in [x for x in stage.chemicals if x.chemical.strip()]:
                    unit = index.get(chemical_key(c.chemical))
                    if unit is None and c.chemical not in result.missing_chemicals:
                        result.missing_chemicals.append(c.chemical)
                    per_m = div(num(c.amount), output)
                    chemicals.append(StageChemicalResult(chemical=c.chemical, per_m=per_m, unit_price=num(unit),
                                                         unit=prices.unit_of(price_list, c.chemical),
                                                         amount=per_m * num(unit), missing=unit is None))  # fmt: skip
                chemical = sum((c.amount for c in chemicals), ZERO) * scale
            items = items.model_copy(update={"chemical": chemical})
            total = items.total
            result.stages.append(ItemStageResult(label=row.label if row else stage.stage, loss_rate=loss,
                                                 divide_shrink=divide, items=items, chemicals=chemicals, total=total,
                                                 usd=div(total, rate) if rate else None))  # fmt: skip
            total_items = total_items.plus(items)
        total = total_items.total
        return result.model_copy(update={"items": total_items, "total": total,
                                         "usd": div(total, rate) if rate else None})  # fmt: skip

    def submit_errors(self, quote: ItemQuote) -> list[str]:
        """BR-141: at least one stage, no chemical priced 0, every quote code approved, the BR-140 errors."""
        errors = list(quote.result.errors)
        if not quote.stages:
            errors.insert(0, "Báo giá chưa có công đoạn nào.")
        if quote.result.missing_chemicals:
            errors.append(f"Còn hóa chất chưa có đơn giá: {', '.join(quote.result.missing_chemicals)}.")
        if not quote.item_code.strip():
            errors.append("Vui lòng nhập mã hàng.")
        return errors

    def ensure_complete(self, quote: ItemQuote) -> None:
        errors = self.submit_errors(quote)
        ItemQuoteInputRule().check(Check(ok=not errors, items=errors))

    def next_number(self, day: date, numbers: Sequence[str]) -> str:
        """BR-141: BGMH-YYYY-NNNNN, sequence of the year."""
        prefix = f"BGMH-{day:%Y}-"
        used = [int(n[len(prefix) :]) for n in numbers if n.startswith(prefix) and n[len(prefix) :].isdigit()]
        return f"{prefix}{max(used, default=0) + 1:05d}"
