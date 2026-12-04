"""Chemical quotes of the TCDN dyeing plant (phase 2, 2026-12-03): prices BR-133..BR-136 and BR-147, quote codes
and versions BR-137, statuses BR-138, customer matching of the file BR-146."""

import re
import unicodedata
from collections.abc import Callable, Sequence
from datetime import datetime
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness, chemical_key
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.business.numbers import ONE, ZERO, div, num
from backend.features.woven_costing.constants import (
    MIN_RETURN_REASON,
    TCDN_CPB,
    TCDN_MERCERIZING,
    TCDN_STANDARD_PREFIX,
    TCDN_SUSE,
)
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.chemical_price import ChemicalPriceList
from backend.features.woven_costing.models.chemical_quote import (
    DEFAULT_BONDING_WIDTH,
    DEFAULT_DYE_WEIGHT,
    ChemicalQuote,
    ImportDiff,
    ImportedQuote,
    ImportPlan,
    LayerResult,
    QuoteFileContent,
    QuoteResult,
    RecipeLine,
    RecipeLineResult,
)
from backend.features.woven_costing.models.enums import (
    QUOTE_PREFIXES,
    DyeBath,
    QuoteKind,
    QuoteStatus,
)
from backend.features.woven_costing.models.norm_set import NormTables

YARD = Decimal("0.9144")  # m per yard
LOSS = Decimal("1.03")  # BR-133..BR-135: 3% chemical loss
INCH_M = Decimal("0.0254")
THOUSAND = Decimal(1000)
HUNDRED = Decimal(100)
DYE_LOSS = Decimal("1.1")  # BR-147: 10% loss of the dye bath
SUSE_ACID = "ACETIC ACID (CH3COOH) 98%"
SUSE_GRAMS_PER_L = Decimal("0.15")
SUSE_LIQUOR = Decimal(10)
BATHS = {  # BR-147: liquor ratio, pick-up
    DyeBath.HIGH_PRESSURE.value: (Decimal(10), ONE),
    DyeBath.KUSTER.value: (ONE, Decimal("0.6")),
}
EDITABLE = (QuoteStatus.DRAFT, QuoteStatus.RETURNED)
DIFF_TOLERANCE = Decimal("0.01")
ALL_CUSTOMER_WORDS = ("tatcakhachhang", "tatcakhang", "tatca", "all", "allcustomers")  # BR-146 (accents removed)
ACTION_SAVE, ACTION_SUBMIT, ACTION_COPY = "Lưu nháp", "Gửi duyệt", "Sao chép"
ACTION_APPROVE, ACTION_RETURN, ACTION_STOP = "Duyệt", "Trả lại", "Ngưng dùng"


def _plain(text: str) -> str:
    """Customer names compare without accents, case, spaces and dashes (BR-146)."""
    folded = unicodedata.normalize("NFD", text or "")
    folded = "".join(c for c in folded if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")
    return re.sub(r"[\s\-_.]+", "", folded).casefold()


class SantaRecipeRule(BaseBusinessRule[Check]):
    code = "BR-135"
    message = "Santa chưa có số yard vải cho 100 lít."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Santa {target.text}: chưa có số yard vải cho 100 lít."


class QuoteInputRule(BaseBusinessRule[Check]):
    """BR-133..BR-136 / BR-141 / BR-147: what a quote needs before it is sent for approval (target items = errors)."""

    code = "BR-141"
    message = "Báo giá chưa đủ thông tin."

    def is_satisfied_by(self, target: Check) -> bool:
        return not target.items

    def describe_violation(self, target: Check) -> str:
        return " ".join(target.items)


class ApproverRule(BaseBusinessRule[Check]):
    code = "BR-138"
    message = "Chỉ Trưởng ngành TCDN được duyệt báo giá."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class QuoteStatusRule(BaseBusinessRule[Check]):
    """Target text = quote code, other = status: the action is not allowed in this status."""

    code = "BR-138"
    message = "Báo giá không ở trạng thái cho phép thao tác này."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Báo giá {target.text} đang ở trạng thái {target.other}, không thực hiện được thao tác này."


class ReturnReasonRule(BaseBusinessRule[Check]):
    code = "BR-138"
    message = "Vui lòng nhập lý do trả lại."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class CustomerMatchRule(BaseBusinessRule[Check]):
    code = "BR-146"
    message = "Còn tên khách hàng chưa ghép được."

    def is_satisfied_by(self, target: Check) -> bool:
        return not target.items

    def describe_violation(self, target: Check) -> str:
        return f"Còn {len(target.items)} tên khách hàng chưa ghép được. Chọn khách hàng cho từng tên rồi lưu lại."


class ChemicalQuoteBusiness(BaseBusiness[ChemicalQuote]):
    def __init__(self) -> None:
        self.prices = ChemicalPriceBusiness()

    def rules(self) -> Sequence[BaseBusinessRule[ChemicalQuote]]:
        return ()

    # ---- BR-133..BR-136, BR-147 -------------------------------------------------------------------------------------
    def calculate(
        self,
        quote: ChemicalQuote,
        price_list: ChemicalPriceList | None,
        rate: Decimal | None,
        tables: NormTables | None = None,
    ) -> QuoteResult:
        """Price đ/m of the quote with the price list in force; None price when the recipe is not complete."""
        index = self.prices.index(price_list)
        result = QuoteResult(calculated=True, price_list_code=price_list.price_list_code if price_list else "",
                             exchange_rate=rate)  # fmt: skip
        if quote.kind == QuoteKind.FEATURE:
            price = quote.manual_price_vnd if num(quote.manual_price_vnd) > 0 else None
            if price is None:
                result.errors.append("Vui lòng nhập đơn giá tính năng đặc biệt.")
            return self._finish(result, price, rate)
        if quote.kind == QuoteKind.COATING:
            return self._coating(quote, index, result, rate)
        if quote.kind == QuoteKind.BONDING:
            return self._bonding(quote, index, result, rate)
        if quote.kind == QuoteKind.SANTA:
            return self._santa(quote, index, result, rate)
        return self._dye(quote, index, result, rate, tables)

    def _finish(self, result: QuoteResult, price: Decimal | None, rate: Decimal | None,
                incomplete: bool = False) -> QuoteResult:  # fmt: skip
        usd = div(price, rate) if price is not None and rate else None
        return result.model_copy(update={"price_vnd": price, "price_usd": usd, "incomplete": incomplete})

    def _layer(self, lines: list[RecipeLineResult]) -> LayerResult:
        return LayerResult(lines=lines, total=sum((x.amount for x in lines), ZERO))

    def _line(self, chemical: str, grams: Decimal, index: dict[str, Decimal], result: QuoteResult) -> RecipeLineResult:
        """One chemical: g / m x đ/kg / 1.000 (a chemical missing from the price list counts 0, BR-132)."""
        price = index.get(chemical_key(chemical))
        if price is None and chemical not in result.missing_chemicals:
            result.missing_chemicals.append(chemical)
        unit = div(num(price), THOUSAND)
        return RecipeLineResult(chemical=chemical, quantity=grams, unit_price=unit, amount=grams * unit,
                                missing=price is None)  # fmt: skip

    def _parts(self, lines: Sequence[RecipeLine]) -> list[RecipeLine]:
        return [ln for ln in lines if ln.chemical.strip() and num(ln.amount) > 0]

    def _coating(self, quote: ChemicalQuote, index: dict[str, Decimal], result: QuoteResult,
                 rate: Decimal | None) -> QuoteResult:  # fmt: skip
        """BR-133: every layer: g_i = parts_i / Σ parts x G/Y / 0,9144 x 1,03; price = Σ layers."""
        total = ZERO
        for number, layer in enumerate(quote.layers, start=1):
            lines = self._parts(layer.lines)
            if num(layer.glue_gy) <= 0:
                result.errors.append(f"Lớp {number}: G/Y keo phải lớn hơn 0.")
            if not lines:
                result.errors.append(f"Lớp {number}: chưa có hóa chất.")
            parts = sum((num(ln.amount) for ln in lines), ZERO)
            out = self._layer([
                self._line(ln.chemical, div(num(ln.amount), parts) * num(layer.glue_gy) / YARD * LOSS, index, result)
                for ln in lines
            ])  # fmt: skip
            result.layers.append(out)
            total += out.total
        if not quote.layers:
            result.errors.append("Lớp 1: chưa có hóa chất.")
        return self._finish(result, total if quote.layers else None, rate)

    def _bonding(self, quote: ChemicalQuote, index: dict[str, Decimal], result: QuoteResult,
                 rate: Decimal | None) -> QuoteResult:  # fmt: skip
        """BR-134: g/m glue = g/m2 x width (inch) x 0,0254; g_i = parts_i / Σ parts x g/m glue x 1,03."""
        width = quote.width_inch if num(quote.width_inch) > 0 else DEFAULT_BONDING_WIDTH
        glue = num(quote.glue_g_m2) * width * INCH_M
        if num(quote.glue_g_m2) <= 0:
            result.errors.append("Gam keo / m2 phải lớn hơn 0.")
        lines = self._parts(quote.layers[0].lines if quote.layers else [])
        if not lines:
            result.errors.append("Lớp 1: chưa có hóa chất.")
        parts = sum((num(ln.amount) for ln in lines), ZERO)
        out = self._layer([self._line(ln.chemical, div(num(ln.amount), parts) * glue * LOSS, index, result)
                           for ln in lines])  # fmt: skip
        result.layers.append(out)
        return self._finish(result, out.total, rate)

    def _santa(self, quote: ChemicalQuote, index: dict[str, Decimal], result: QuoteResult,
               rate: Decimal | None) -> QuoteResult:  # fmt: skip
        """BR-135: g_i = 100 x g/l_i / yards per 100 l / 0,9144 x 1,03; no yards -> "Chưa đủ toa"."""
        lines = self._parts(quote.layers[0].lines if quote.layers else [])
        yards = num(quote.yards_per_100l)
        out = self._layer([
            self._line(ln.chemical, div(HUNDRED * num(ln.amount), yards) / YARD * LOSS if yards > 0 else ZERO, index,
                       result)
            for ln in lines
        ])  # fmt: skip
        result.layers.append(out)
        if yards <= 0:
            return self._finish(result, None, rate, incomplete=True)
        if not lines:
            result.errors.append("Lớp 1: chưa có hóa chất.")
        return self._finish(result, out.total, rate)

    def _dye(self, quote: ChemicalQuote, index: dict[str, Decimal], result: QuoteResult, rate: Decimal | None,
             tables: NormTables | None) -> QuoteResult:  # fmt: skip
        """BR-147 special dye recipe (sheet Cation&AK), đ/m for a fabric of ``weight_g_m``."""
        weight = quote.weight_g_m if num(quote.weight_g_m) > 0 else DEFAULT_DYE_WEIGHT
        found: list[RecipeLineResult] = []
        for ln in [x for x in (quote.layers[0].lines if quote.layers else []) if x.chemical.strip()]:
            ratio, pickup = BATHS.get(ln.bath, BATHS[DyeBath.HIGH_PRESSURE.value])
            water = weight * ratio / THOUSAND * pickup
            percent = ln.bath == DyeBath.HIGH_PRESSURE.value and ln.unit.strip() == "%"
            amount = num(ln.amount) / HUNDRED * weight if percent else num(ln.amount) * water
            kg = amount / THOUSAND * DYE_LOSS
            price = index.get(chemical_key(ln.chemical))
            if price is None and ln.chemical not in result.missing_chemicals:
                result.missing_chemicals.append(ln.chemical)
            found.append(RecipeLineResult(chemical=ln.chemical, quantity=kg, unit_price=num(price),
                                          amount=kg * num(price), missing=price is None))  # fmt: skip
        out = self._layer(found)
        result.layers.append(out)
        if not out.lines:
            result.errors.append("Lớp 1: chưa có hóa chất.")
        result.extras.extend(self._dye_extras(quote, weight, index, tables, result))
        total = out.total + sum((x.amount for x in result.extras), ZERO)
        return self._finish(result, total, rate)

    def _dye_extras(self, quote: ChemicalQuote, weight: Decimal, index: dict[str, Decimal],
                    tables: NormTables | None, result: QuoteResult) -> list[RecipeLineResult]:  # fmt: skip
        """BR-147: CPB (4.5.11 by material) x times "CPB", Mercerzing x times, Suse acetic acid x times, counted in the
        standard process chain of "Nhuộm tiêu chuẩn-<NL>-<cấp màu>"."""
        if tables is None or not quote.standard_process:
            return []
        lookup = NormLookupBusiness(tables)
        row = lookup.tcdn_process(quote.standard_process)
        chain = row.process if row is not None else ""
        prefix = f"{TCDN_STANDARD_PREFIX}-"
        material = (
            quote.standard_process[len(prefix) :].rsplit("-", 1)[0] if quote.standard_process.startswith(prefix) else ""
        )
        extras: list[RecipeLineResult] = []
        times = chain.count(TCDN_CPB)
        cpb = lookup.tcdn_chemical(f"{TCDN_CPB} {material}")
        if times and cpb is not None:
            extras.append(RecipeLineResult(chemical=f"{TCDN_CPB} {material}", quantity=Decimal(times),
                                           unit_price=cpb.cost, amount=cpb.cost * times))  # fmt: skip
        times = chain.count(TCDN_MERCERIZING)
        merc = lookup.tcdn_chemical(TCDN_MERCERIZING)
        if times and merc is not None:
            extras.append(RecipeLineResult(chemical=TCDN_MERCERIZING, quantity=Decimal(times), unit_price=merc.cost,
                                           amount=merc.cost * times))  # fmt: skip
        times = chain.count(TCDN_SUSE)
        if times:
            acid = index.get(chemical_key(SUSE_ACID))
            if acid is None and SUSE_ACID not in result.missing_chemicals:
                result.missing_chemicals.append(SUSE_ACID)
            kg = weight * SUSE_LIQUOR / THOUSAND * SUSE_GRAMS_PER_L / THOUSAND
            extras.append(RecipeLineResult(chemical=f"{TCDN_SUSE} ({SUSE_ACID})", quantity=kg * times,
                                           unit_price=num(acid), amount=kg * num(acid) * times,
                                           missing=acid is None))  # fmt: skip
        return extras

    # ---- BR-137 codes and versions ----------------------------------------------------------------------------------
    def next_code(self, kind: QuoteKind, codes: Sequence[str]) -> str:
        prefix = QUOTE_PREFIXES[kind]
        numbers = [
            int(c.split("-", 1)[1]) for c in codes if c.startswith(f"{prefix}-") and c.split("-", 1)[1].isdigit()
        ]
        return f"{prefix}-{max(numbers, default=0) + 1:03d}"

    def latest(self, versions: Sequence[ChemicalQuote]) -> ChemicalQuote | None:
        return max(versions, key=lambda q: (q.version, q.created_at)) if versions else None

    def in_use(self, versions: Sequence[ChemicalQuote]) -> ChemicalQuote | None:
        """BR-137: the latest approved version (Sales use it until a newer one is approved)."""
        approved = [q for q in versions if q.status == QuoteStatus.APPROVED]
        return max(approved, key=lambda q: (q.version, q.created_at)) if approved else None

    def duplicate_of(self, quote: ChemicalQuote, others: Sequence[ChemicalQuote]) -> str:
        """BR-137 warning: another code in use with the same kind, SY name, customer, treatment and process."""

        def key(q: ChemicalQuote) -> tuple[str, ...]:
            return (q.kind.value, _plain(q.sy_item), _plain(q.customer_name), _plain(q.treatment), _plain(q.process),
                    _plain(q.item_code), _plain(q.color))  # fmt: skip

        mine = key(quote)
        return next((q.quote_code for q in others if q.quote_code != quote.quote_code
                     and q.status != QuoteStatus.STOPPED and key(q) == mine), "")  # fmt: skip

    # ---- BR-138 statuses --------------------------------------------------------------------------------------------
    def actions(self, status: QuoteStatus, latest: bool, can_edit: bool, can_approve: bool) -> list[str]:
        """Buttons of the open quote (Screens 13 / 14): only the latest version is worked on."""
        found: list[str] = []
        if can_edit and latest and status in (*EDITABLE, QuoteStatus.APPROVED):
            found += [ACTION_SAVE, ACTION_SUBMIT] if status in EDITABLE else [ACTION_SAVE]
        if can_approve and latest and status == QuoteStatus.WAITING:
            found += [ACTION_APPROVE, ACTION_RETURN]
        if can_approve and status == QuoteStatus.APPROVED:
            found.append(ACTION_STOP)
        if can_edit:
            found.append(ACTION_COPY)
        return found

    def new_version_needed(self, status: QuoteStatus) -> bool:
        """BR-137 / BR-141: saving an approved (or stopped) version creates the next version as a draft."""
        return status not in EDITABLE

    def submit_errors(self, quote: ChemicalQuote) -> list[str]:
        result = quote.result
        errors = list(result.errors)
        if quote.kind == QuoteKind.SANTA and result.incomplete:
            errors.append(SantaRecipeRule().describe_violation(Check(ok=False, text=quote.quote_code)))
        if result.missing_chemicals:
            errors.append(f"Còn hóa chất chưa có đơn giá: {', '.join(result.missing_chemicals)}.")
        if not quote.sy_item.strip() and quote.kind != QuoteKind.DYE:
            errors.append("Vui lòng nhập tên hàng SY.")
        if quote.kind == QuoteKind.DYE and not quote.item_code.strip():
            errors.append("Vui lòng nhập mã hàng.")
        return errors

    def ensure_submittable(self, quote: ChemicalQuote) -> None:
        self.ensure_status(quote.quote_code, quote.status, EDITABLE)
        errors = self.submit_errors(quote)
        QuoteInputRule().check(Check(ok=not errors, items=errors))

    def ensure_status(self, code: str, status: QuoteStatus, allowed: Sequence[QuoteStatus]) -> None:
        QuoteStatusRule().check(Check(ok=status in allowed, text=code, other=status.value))

    def ensure_approver(self, allowed: bool) -> None:
        ApproverRule().check(Check(ok=allowed))

    def ensure_reason(self, reason: str) -> str:
        text = (reason or "").strip()
        ReturnReasonRule().check(Check(ok=len(text) >= MIN_RETURN_REASON))
        return text

    def approved(self, quote: ChemicalQuote, username: str, name: str, now: datetime) -> ChemicalQuote:
        return quote.model_copy(update={"status": QuoteStatus.APPROVED, "approved_by": username,
                                        "approved_by_name": name, "approved_at": now, "return_reason": ""})  # fmt: skip

    # ---- UC-75 file of the plant -------------------------------------------------------------------------------------
    def resolve_names(self, item: ImportedQuote, index: dict[str, Decimal]) -> list[str]:
        """Every line: the first candidate name found in the price list (short name, then full name, like the
        IFNA(VLOOKUP(row 4), VLOOKUP(row 1)) of the file), else the full name."""
        names = []
        for layer in item.layers:
            for line in layer.lines:
                found = next((n for n in line.names if chemical_key(n) in index), None)
                names.append(found or (line.names[-1] if line.names else ""))
        return names

    def plan_import(
        self,
        content: QuoteFileContent,
        price_list: ChemicalPriceList | None,
        rate: Decimal | None,
        tables: NormTables | None,
        customers: Sequence[str],
        customer_map: dict[str, str],
        stored: Sequence[ChemicalQuote],
        make: Callable[[ImportedQuote, list[str], str, str], ChemicalQuote],
    ) -> ImportPlan:
        """BR-137 / BR-146: codes kept (codes already in the app skipped, a special-dye recipe already stored too),
        customers matched, prices of the app compared with the file. ``make(item, names, code, customer)`` builds the
        quote entity."""
        index = self.prices.index(price_list)
        plan = ImportPlan()
        existing = {q.quote_code for q in stored}
        recipes = {
            (_plain(q.item_code), _plain(q.color), _plain(q.recipe_no)) for q in stored if q.kind == QuoteKind.DYE
        }
        # a new code (missing / repeated in the file) comes after every code of the app AND of the file, so the codes
        # written further down the file are never taken (fix 2026-12-03: CT-325 twice shifted CT-326..CT-393)
        reserved = set(existing) | {i.code.strip() for i in content.quotes if i.code.strip()}
        used: set[str] = set()
        skipped = 0
        for item in content.quotes:
            if (
                item.kind == QuoteKind.DYE
                and (_plain(item.item_code), _plain(item.color), _plain(item.recipe_no)) in recipes
            ):
                skipped += 1
                continue
            written = item.customer.strip()
            customer, matched = self.match_customer(written, customers)
            if not matched:
                if written in customer_map:
                    customer = customer_map[written]
                elif written not in plan.unmatched:
                    plan.unmatched.append(written)
            code = item.code.strip()
            if code and code in existing:
                skipped += 1
                continue
            if not code or item.kind == QuoteKind.DYE or code in used:
                code = self.next_code(item.kind, sorted(reserved | used))
            used.add(code)
            reserved.add(code)
            quote = make(item, self.resolve_names(item, index), code, customer)
            quote = quote.model_copy(update={"result": self.calculate(quote, price_list, rate, tables)})
            plan.quotes.append(quote)
            diff = self.import_diff(quote)
            if diff is not None:
                plan.diffs.append(diff)
        return plan.model_copy(update={"skipped": skipped})

    def import_diff(self, quote: ChemicalQuote) -> ImportDiff | None:
        app, written = quote.result.price_vnd, quote.file_price_vnd
        if quote.result.incomplete:
            reason = "Chưa đủ toa (chưa có số yard vải cho 100 lít)"
        elif quote.result.missing_chemicals:
            reason = f"Hóa chất chưa có đơn giá: {', '.join(quote.result.missing_chemicals)}"
        elif app is not None and written is not None and abs(app - written) > DIFF_TOLERANCE:
            reason = "App tính đủ mọi hóa chất trong toa" if app > written else "Đơn giá hóa chất khác file"
        else:
            return None
        return ImportDiff(code=quote.quote_code, kind=quote.kind, sy_item=quote.sy_item or quote.item_code,
                          file_price=written, app_price=app, reason=reason)  # fmt: skip

    # ---- BR-146 customers -------------------------------------------------------------------------------------------
    def match_customer(self, written: str, customers: Sequence[str]) -> tuple[str, bool]:
        """(customer of the list, matched). Empty -> ("", True) = all customers; same name without case / spaces /
        dashes; else exactly one name containing the written one (or contained in it)."""
        text = _plain(written)
        if not text or text in ALL_CUSTOMER_WORDS:  # "TẤT CẢ KHÁCH HÀNG", "TAT CA K.HANG"… = all customers
            return "", True
        same = [c for c in customers if _plain(c) == text]
        if same:
            return same[0], True
        near = [c for c in customers if _plain(c) and (text in _plain(c) or _plain(c) in text)]
        return (near[0], True) if len(near) == 1 else ("", False)

    def ensure_customers_matched(self, unmatched: Sequence[str]) -> None:
        CustomerMatchRule().check(Check(ok=not unmatched, items=list(unmatched)))
