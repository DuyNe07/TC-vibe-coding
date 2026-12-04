"""Sales side of phase 2 (2026-12-03): choosing a TCDN quote on a costsheet / dyeing job line (BR-142, BR-143,
BR-147) and the reason asked when Sales types another price."""

from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.numbers import ZERO, num
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.chemical_quote import ChemicalQuote
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costsheet_input import QuotePick, TcdnDyeingInput
from backend.features.woven_costing.models.enums import QuoteKind
from backend.features.woven_costing.models.item_quote import ItemQuote

STAGE_KINDS = (("coating", QuoteKind.COATING), ("santa", QuoteKind.SANTA), ("bonding", QuoteKind.BONDING))
TOLERANCE = Decimal("0.005")


def stage_kind(name: str) -> QuoteKind | None:
    """BR-142: stage Coating -> CT, Santa -> SA, Bonding -> BD."""
    text = (name or "").strip().casefold()
    return next((kind for prefix, kind in STAGE_KINDS if text.startswith(prefix)), None)


class PriceReasonRule(BaseBusinessRule[Check]):
    code = "BR-142"
    message = "Vui lòng nhập lý do sửa giá hóa chất."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class ExtraReasonRule(BaseBusinessRule[Check]):
    code = "BR-143"
    message = "Vui lòng nhập lý do sửa chi phí phát sinh."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class NoQuoteRule(BaseBusinessRule[Check]):
    """Target text = SY name (or fabric code for a special dye), other = "dye" for BR-147."""

    code = "BR-142"
    message = "Chưa có giá cho tên hàng này."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        if target.other == "dye":
            return (f"Chưa có giá thuốc nhuộm đặc biệt cho mã {target.text}. "
                    'Bấm "Yêu cầu báo giá" để gửi ngành TCDN.')  # fmt: skip
        return f'Chưa có giá cho tên hàng {target.text}. Bấm "Yêu cầu báo giá" để gửi ngành TCDN.'


def _changed(price: Decimal | None, pick: QuotePick) -> bool:
    return abs(num(price) - pick.price) > TOLERANCE


class QuotePickBusiness(BaseBusiness[TcdnDyeingInput]):
    def rules(self) -> Sequence[BaseBusinessRule[TcdnDyeingInput]]:
        return ()

    def pick(self, quote: ChemicalQuote) -> QuotePick:
        return QuotePick(code=quote.quote_code, price=num(quote.price_vnd), updated_on=quote.updated_on)

    def pick_item(self, quote: ItemQuote) -> QuotePick:
        return QuotePick(code=quote.item_quote_no, price=quote.result.total, updated_on=quote.quote_date,
                         items=quote.result.items)  # fmt: skip

    def items_changed(self, items: CostItems | None, pick: QuotePick) -> bool:
        if pick.items is None or items is None:
            return False
        mine, quoted = items.as_dict(), pick.items.as_dict()
        return any(abs(mine[k] - quoted[k]) > TOLERANCE for k in mine)

    def reason_errors(self, tcdn: TcdnDyeingInput) -> list[str]:
        """BR-142 / BR-143 / BR-147: a price that differs from the chosen quote needs a reason."""
        errors: list[str] = []
        lines: list[tuple[str, Decimal | None, QuotePick | None]] = [
            (s.name, s.chemical_price, s.quote) for s in tcdn.extra_stages
        ]
        lines += [(f.name, f.amount, f.quote) for f in tcdn.special_features]
        if tcdn.special_dye:
            lines.append((tcdn.special_dye, tcdn.special_dye_chemical_price, tcdn.special_dye_quote))
        for name, price, pick in lines:
            if pick is not None and _changed(price, pick) and not pick.reason:
                errors.append(f"{name}: {PriceReasonRule.message}")
        pick = tcdn.item_quote
        extra = tcdn.extra_cost.items if tcdn.extra_cost is not None else None
        if pick is not None and self.items_changed(extra, pick) and not tcdn.extra_cost_reason.strip():
            errors.append(ExtraReasonRule.message)
        return errors

    def job_reason_errors(self, quoted: CostItems, tcdn: TcdnDyeingInput, pick: QuotePick | None) -> list[str]:
        """BR-143 on a dyeing job line ("Báo giá riêng từng mặt hàng")."""
        errors = self.reason_errors(tcdn)
        if pick is not None and self.items_changed(quoted, pick) and not tcdn.extra_cost_reason.strip():
            errors.append(ExtraReasonRule.message)
        return list(dict.fromkeys(errors))

    def edits(self, tcdn: TcdnDyeingInput) -> list[str]:
        """BR-142: what the approver sees when Sales typed another price than the quote."""
        lines = [(s.chemical_price, s.quote) for s in tcdn.extra_stages] + [
            (f.amount, f.quote) for f in tcdn.special_features
        ]
        if tcdn.special_dye:
            lines.append((tcdn.special_dye_chemical_price, tcdn.special_dye_quote))
        return [
            f"Sửa giá hóa chất: {pick.code} {pick.price:,.0f} -> {num(price):,.0f} ({pick.reason})".replace(",", ".")
            for price, pick in lines
            if pick is not None and _changed(price, pick) and pick.reason
        ]

    def suggestions(self, remembered: str, fabric_sy: str, tcfno: str) -> list[str]:
        """BR-142: SY names in order: chosen before for this fabric, SY name of the fabric code, the fabric code."""
        return [s for s in dict.fromkeys(x.strip() for x in (remembered, fabric_sy, tcfno)) if s]

    def options(self, quotes: Sequence[ChemicalQuote], kind: QuoteKind, customer: str) -> list[ChemicalQuote]:
        """Usable lines of the kind for the customer of the document and for every customer."""
        wanted = (customer or "").strip().casefold()
        return [q for q in quotes if q.kind == kind and q.usable
                and (not q.customer_name or not wanted or q.customer_name.strip().casefold() == wanted)]  # fmt: skip

    def ensure_found(self, found: bool, text: str, dye: bool = False) -> None:
        NoQuoteRule().check(Check(ok=found, text=text, other="dye" if dye else ""))

    def total(self, items: CostItems | None) -> Decimal:
        return items.total if items is not None else ZERO
