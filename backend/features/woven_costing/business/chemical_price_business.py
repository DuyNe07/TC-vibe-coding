"""BR-132 chemical price list (phase 2, 2026-12-03): rows of F-16, currency rule, price lookup with blends."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.numbers import ZERO
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.chemical_price import ChemicalBlend, ChemicalPriceList, ChemicalRow
from backend.features.woven_costing.models.enums import Currency

USD_LIMIT = Decimal(500)  # BR-132: a price below 500 written without currency is USD (formula of column D)


def chemical_key(name: str) -> str:
    """Names compare without case and without extra spaces."""
    return " ".join(str(name or "").split()).casefold()


class PriceListDateRule(BaseBusinessRule[Check]):
    code = "BR-132"
    message = "Đã có bảng đơn giá hóa chất hiệu lực từ ngày này."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Đã có bảng đơn giá hóa chất hiệu lực từ {target.text}."


class PriceListMissingRule(BaseBusinessRule[Check]):
    code = "BR-132"
    message = "Chưa có bảng đơn giá hóa chất."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Chưa có bảng đơn giá hóa chất hiệu lực vào ngày {target.text}."


class PriceFileRule(BaseBusinessRule[Check]):
    """Target items = error lines of the file."""

    code = "BR-132"
    message = "File đơn giá hóa chất có lỗi."

    def is_satisfied_by(self, target: Check) -> bool:
        return not target.items

    def describe_violation(self, target: Check) -> str:
        return "\n".join(target.items[:20])


class ChemicalPriceBusiness(BaseBusiness[Check]):
    def rules(self) -> Sequence[BaseBusinessRule[Check]]:
        return (PriceFileRule(),)

    # ---- F-16 rows ------------------------------------------------------------------------------------------------
    def currency(self, written: str, base_price: Decimal) -> Currency | None:
        """BR-132: the column "Loại tiền"; empty -> USD below 500, VND otherwise; anything else -> None (error)."""
        text = (written or "").strip().upper()
        if not text:
            return Currency.USD if base_price < USD_LIMIT else Currency.VND
        return Currency(text) if text in (Currency.USD.value, Currency.VND.value) else None

    def rows(self, raw: Sequence[dict[str, object]], rate: Decimal) -> tuple[list[ChemicalRow], list[str], list[str]]:
        """F-16 raw rows (keys: no, name, short_name, price, currency, unit, supplier, month) -> rows, warnings,
        errors. Empty / 0 price -> skipped with a warning; first row of a duplicated name kept with a warning."""
        rows: list[ChemicalRow] = []
        warnings: list[str] = []
        errors: list[str] = []
        seen: dict[str, int] = {}
        counts: dict[str, list[int]] = {}
        for item in raw:
            number, name = int(str(item.get("no") or 0)), str(item.get("name") or "").strip()
            if not name:
                continue
            counts.setdefault(chemical_key(name), []).append(number)
            price = item.get("price")
            if price is None or price == "":
                warnings.append(f"Dòng {number}: {name} chưa có đơn giá, không lưu dòng này.")
                continue
            if not isinstance(price, Decimal):
                errors.append(f"Dòng {number}: đơn giá của {name} phải là số.")
                continue
            if price <= 0:
                warnings.append(f"Dòng {number}: {name} chưa có đơn giá, không lưu dòng này.")
                continue
            currency = self.currency(str(item.get("currency") or ""), price)
            if currency is None:
                errors.append(f"Dòng {number}: loại tiền phải là VND hoặc USD.")
                continue
            key = chemical_key(name)
            if key in seen:
                continue
            seen[key] = number
            rows.append(ChemicalRow(
                name=name, short_name=str(item.get("short_name") or "").strip(), base_price=price, currency=currency,
                price_per_kg=price * rate if currency == Currency.USD else price, unit=str(item.get("unit") or "KG"),
                supplier=str(item.get("supplier") or "").strip(), month=str(item.get("month") or "").strip(),
            ))  # fmt: skip
        for key, numbers in counts.items():
            if len(numbers) > 1 and key in seen:
                name = next(r.name for r in rows if chemical_key(r.name) == key)
                warnings.append(f"Hóa chất {name} có {len(numbers)} dòng, app dùng dòng {seen[key]}.")
        return rows, warnings, errors

    def ensure_file(self, errors: list[str]) -> None:
        PriceFileRule().check(Check(ok=not errors, items=errors))

    def ensure_unique_date(self, day: date, lists: Sequence[ChemicalPriceList]) -> None:
        PriceListDateRule().check(Check(ok=all(p.effective_from != day for p in lists), text=f"{day:%d/%m/%Y}"))

    def effective(self, lists: Sequence[ChemicalPriceList], day: date) -> ChemicalPriceList | None:
        """BR-132: the list with the latest effective date on or before ``day`` (else the oldest list)."""
        ordered = sorted(lists, key=lambda p: (p.effective_from, p.created_at))
        before = [p for p in ordered if p.effective_from <= day]
        return before[-1] if before else (ordered[0] if ordered else None)

    def ensure_effective(self, found: ChemicalPriceList | None, day: date) -> ChemicalPriceList:
        PriceListMissingRule().check(Check(ok=found is not None, text=f"{day:%d/%m/%Y}"))
        assert found is not None
        return found

    def next_code(self, day: date, lists: Sequence[ChemicalPriceList]) -> str:
        prefix = f"HC-{day:%Y%m%d}"
        used = [p for p in lists if p.price_list_code.startswith(prefix)]
        return f"{prefix}-{len(used) + 1:02d}"

    # ---- prices ---------------------------------------------------------------------------------------------------
    def index(self, price_list: ChemicalPriceList | None) -> dict[str, Decimal]:
        """Name (and short name) -> đ/kg, blends included (4.32b)."""
        if price_list is None:
            return {}
        prices: dict[str, Decimal] = {}
        for row in price_list.rows:
            prices.setdefault(chemical_key(row.name), row.price_per_kg)
            if row.short_name:
                prices.setdefault(chemical_key(row.short_name), row.price_per_kg)
        for blend in price_list.blends:  # 4.32b: a blend is always priced by its parts (cell DK2 of the file)
            value = self.blend_price(blend, prices)
            if value is not None:
                prices[chemical_key(blend.name)] = value
        return prices

    def blend_price(self, blend: ChemicalBlend, prices: dict[str, Decimal]) -> Decimal | None:
        total = sum((p.parts for p in blend.parts), ZERO)
        if total <= 0:
            return None
        values = [prices.get(chemical_key(p.chemical)) for p in blend.parts]
        if any(v is None for v in values):
            return None
        return sum((p.parts * (v or ZERO) for p, v in zip(blend.parts, values, strict=True)), ZERO) / total

    def unit_of(self, price_list: ChemicalPriceList | None, name: str) -> str:
        if price_list is None:
            return ""
        key = chemical_key(name)
        return next((r.unit for r in price_list.rows if chemical_key(r.name) == key), "KG")
