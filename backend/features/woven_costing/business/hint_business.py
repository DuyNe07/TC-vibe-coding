"""BR-05 yarn ratio, BR-06 Se hint, BR-07..BR-09 Hồ hint: building the yarn lines of a costsheet; BR-86 Se lines
suggested from the yarn lines ticked Se, BR-83 fiber system suggestion of the Se lines (cone: cone_business, BR-100)."""

import re
from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.cone_business import CARBON, ConeBusiness
from backend.features.woven_costing.business.count_business import CountBusiness
from backend.features.woven_costing.constants import (
    CARBON_MARK,
    FILAMENT_WORDS,
    RATIO_TOLERANCE,
    SIZE_FILAMENT_WORDS,
    SIZE_NAME_WORDS,
    SPUN_SIZE_COUNT,
)
from backend.features.woven_costing.models.costsheet import FabricSnapshot
from backend.features.woven_costing.models.costsheet_input import TwistLine, YarnLine
from backend.features.woven_costing.models.enums import YarnDirection, YarnKind
from backend.features.woven_costing.models.fabric import FabricYarn
from backend.shared.utils import strip_accents

ONE = Decimal(1)
ZERO = Decimal(0)
TWIST_DIRECTION = {YarnDirection.WARP: "Dọc", YarnDirection.WEFT: "Ngang"}
WEFT_TWIST = "Ngang"
QTY_TOLERANCE = Decimal("0.0001")  # kg: a suggested quantity sent back through the screen is still "not edited"
HUNDRED = Decimal(100)
PLY_GAP = Decimal("1.1")  # BR-159 a: ratios "near-equal" = the biggest at most 1,1 x the smallest (gap under 10%)
PLY_JOINED = "Sợi ngang {names} được coi là se chung thành 1 sợi {count}. Sửa dòng Se / cone nếu không đúng."
PLY_CHECK = (
    "Kiểm tra se chung: sợi ngang {names} cùng chi số, cùng độ săn, tỷ lệ gần bằng nhau. "
    "Sửa dòng Se nếu các sợi này se chung."
)
REASON_NAME = "Tên vải có HO"
REASON_SPUN_COUNT = "Sợi spun chi số ≥ 50"
REASON_SPUN_PLAIN = "Sợi spun không se"
REASON_FILAMENT = "Filament SIM/NIM"
_HO = re.compile(r"(?<![A-Z])HO(?![A-Z])")
_FILAMENT_COUNT = re.compile(r"\d\s*D(?![A-Z])|\d\s*D/")
_SPUN_COUNT = re.compile(r"(\d+(?:\.\d+)?)\s*/")
_READY_TWISTED = re.compile(r"\bSE\s*SAN\b")  # "se sẵn" / "se sẳn" without accents
_ZERO_TWIST = re.compile(r"0+(?:[.,]0*)?\s*(?:T/M|$)", re.IGNORECASE)


class YarnRatioRule(BaseBusinessRule[Decimal]):
    """Target = total ratio of every yarn line (0..1)."""

    code = "BR-05"
    message = "Tỷ lệ sợi không đúng. Vui lòng kiểm tra lại mã vải với SO / PD."
    field = "yarn_lines"

    def is_satisfied_by(self, target: Decimal) -> bool:
        return abs(target - ONE) <= RATIO_TOLERANCE

    def describe_violation(self, target: Decimal) -> str:
        return f"Tỷ lệ sợi không đúng (tổng = {target * 100:.2f}%). Vui lòng kiểm tra lại mã vải với SO / PD."


class HintBusiness(BaseBusiness[Decimal]):
    def rules(self) -> Sequence[BaseBusinessRule[Decimal]]:
        return (YarnRatioRule(),)

    def twist_suggested(self, yarn: FabricYarn) -> bool:
        """BR-06: a yarn with a twist (T/M) is suggested as Se. Fix 2026-12-31: a twist of zero ("0.0000T/M" in the WFX
        files) is no twist, and a yarn bought already twisted ("se sẵn" in the name shown on the costsheet) is not twisted
        by the plant."""
        if _READY_TWISTED.search(strip_accents(yarn.raw_yarn_name or yarn.yarn_name).upper()):
            return False
        tpm = yarn.twist_tpm.strip()
        return bool(tpm) and not _ZERO_TWIST.match(tpm)

    def name_needs_size(self, fabric_name: str) -> bool:
        """BR-07: the fabric name has HO as a separate word, or SIMHO / HOSOI."""
        upper = strip_accents(fabric_name).upper()
        return bool(_HO.search(upper)) or any(word in upper for word in SIZE_NAME_WORDS)

    def is_filament(self, names: str) -> bool:
        """BR-08: filament when a number is followed by D (75D, 150D/48F) or the name has DTY, FDY, ATY, POY, NYLON."""
        return bool(_FILAMENT_COUNT.search(names)) or any(word in names for word in FILAMENT_WORDS)

    def spun_count(self, raw_yarn_name: str) -> Decimal | None:
        """BR-08: count = number before the first "/" of the raw yarn name (TC 50/1 -> 50)."""
        found = _SPUN_COUNT.search(raw_yarn_name.upper())
        return Decimal(found.group(1)) if found else None

    def warp_size_reasons(self, warp_yarns: list[FabricYarn]) -> list[str]:
        """BR-08 (a) spun count >= 50, (b) spun single yarn without twist, (c) filament SIM / NIM."""
        reasons: list[str] = []
        for yarn in warp_yarns:
            names = f"{yarn.yarn_name} {yarn.raw_yarn_name}".upper()
            if self.is_filament(names):
                if any(word in names for word in SIZE_FILAMENT_WORDS):
                    reasons.append(REASON_FILAMENT)
                continue
            count = self.spun_count(yarn.raw_yarn_name or yarn.yarn_name)
            if count is not None and count >= SPUN_SIZE_COUNT:
                reasons.append(REASON_SPUN_COUNT)
            if yarn.yarn_kind != YarnKind.TWISTED and not yarn.twist_tpm.strip():
                reasons.append(REASON_SPUN_PLAIN)
        return list(dict.fromkeys(reasons))

    def size_reason(self, snapshot: FabricSnapshot) -> str:
        """BR-07 + BR-08: why the app suggests Hồ ("" = no suggestion)."""
        reasons = [REASON_NAME] if self.name_needs_size(snapshot.fabric_name) else []
        warp = [y for y in snapshot.yarns if y.direction == YarnDirection.WARP]
        reasons += self.warp_size_reasons(warp)
        return "; ".join(dict.fromkeys(reasons))

    def build_yarn_lines(self, snapshot: FabricSnapshot, previous: list[YarnLine] | None = None) -> list[YarnLine]:
        """BR-05 ratio = rate x raw_rate / 10000, BR-06 Se hint, BR-09 Hồ on every warp line when suggested.

        Lines of ``previous`` with the same direction, sequence and yarn keep what sales typed (price, ticks)."""
        reason = self.size_reason(snapshot)
        kept = {(line.direction, line.seq, line.yarn_name): line for line in previous or []}
        lines = []
        for yarn in snapshot.yarns:
            name = yarn.raw_yarn_name or yarn.yarn_name
            base = YarnLine(
                direction=yarn.direction,
                seq=yarn.seq,
                yarn_name=name,
                source_yarn_name=yarn.yarn_name,
                yarn_kind=yarn.yarn_kind,
                twist_tpm=yarn.twist_tpm,
                ratio=yarn.ratio,
                raw_rate=yarn.raw_rate,
                is_twisted=self.twist_suggested(yarn),
                is_sized=bool(reason) and yarn.direction == YarnDirection.WARP,
                size_suggest_reason=reason if yarn.direction == YarnDirection.WARP else "",
            )
            old = kept.get((yarn.direction, yarn.seq, name))
            if old is not None:
                base = base.model_copy(
                    update={
                        "price_currency": old.price_currency,
                        "price_input": old.price_input,
                        "price_entered_on": old.price_entered_on,
                        "waste_rate": old.waste_rate,
                        "tax_rate": old.tax_rate,  # BR-160
                        "is_twisted": old.is_twisted,
                        "is_sized": old.is_sized and yarn.direction == YarnDirection.WARP,
                    }
                )
            lines.append(base)
        return lines

    def ratio_total(self, lines: list[YarnLine]) -> Decimal:
        return sum((line.ratio for line in lines), Decimal(0))

    def twist_count(self, line: YarnLine) -> str:
        """BR-86: count read from the yarn name; a spun part without ply ("60") takes the ply of the fabric yarn name
        ("TR 60/2 ... 800T/M" -> "60/2") like the sales Excel files (fix 2026-12-03, user choice 2a)."""
        counts = CountBusiness()
        own = counts.count_from_yarn_name(line.yarn_name or line.source_yarn_name)
        spec = counts.count_from_yarn_name(line.source_yarn_name)
        own_parts, spec_parts = own.split(" + "), spec.split(" + ")
        if not own or len(own_parts) != len(spec_parts):
            return own
        parts = [
            theirs if "/" not in mine and "D" not in mine and theirs.split("/")[0] == mine else mine
            for mine, theirs in zip(own_parts, spec_parts, strict=True)
        ]
        return " + ".join(parts)

    def is_carbon_yarn(self, line: YarnLine) -> bool:
        """BR-86 / BR-100 a: a carbon yarn by name. The main part of a fabric yarn already made of several yarns
        ("DTY 75D" of "WHITE C 20D + DTY 75D/36F/1") is not carbon (fix 2026-12-23)."""
        cones = ConeBusiness()
        if line.yarn_name and "+" in line.source_yarn_name:
            return cones.minor_kind(line.yarn_name) == CARBON
        return cones.minor_kind(f"{line.yarn_name} {line.source_yarn_name}") == CARBON

    def carbon_partners(
        self, ticked: list[tuple[YarnLine, str, int | None, Decimal]]
    ) -> tuple[dict[int, list[int]], set[int]]:
        """BR-86 (fix 2026-12-03, user choice 1a): a carbon yarn ticked Se (BR-100 a names) is twisted with the main
        yarn line of the same direction and twist whose length matches best (main kg × carbon count ÷ main count
        nearest the carbon kg, like BR-100 c). A carbon yarn that is part of a fabric yarn already made of several yarns
        stays with the main part of that same fabric yarn; a separate carbon yarn takes a main yarn without carbon
        first (fix 2026-12-23). Returns (main index -> carbon indexes, carbon indexes joined)."""
        counts = CountBusiness()

        def converted(count: str) -> Decimal | None:
            value = counts.formula(count).value
            return value if value and value > 0 else None

        carbon = {i for i, (line, *_) in enumerate(ticked) if self.is_carbon_yarn(line)}

        def same_yarn(i: int, c: int) -> bool:
            main, minor = ticked[i][0], ticked[c][0]
            return "+" in minor.source_yarn_name and main.source_yarn_name == minor.source_yarn_name

        partners: dict[int, list[int]] = {}
        joined: set[int] = set()
        for c in sorted(carbon):
            line, count, twist, qty = ticked[c]
            mains = [i for i, (other, _, t, _) in enumerate(ticked)
                     if i not in carbon and other.direction == line.direction and t == twist]  # fmt: skip
            if not mains:
                continue
            blended = {i for i in mains for k in carbon if same_yarn(i, k)}
            mains = [i for i in mains if same_yarn(i, c)] or [i for i in mains if i not in blended] or mains
            mine = converted(count)

            def distance(i: int, mine: Decimal | None = mine, qty: Decimal = qty) -> Decimal:
                theirs = converted(ticked[i][1])
                if mine is None or theirs is None:
                    return Decimal(10**9) - ticked[i][3]  # unreadable count: the biggest main yarn
                return abs(ticked[i][3] * mine / theirs - qty)

            best = min(mains, key=distance)
            partners.setdefault(best, []).append(c)
            joined.add(c)
        return partners, joined

    def ticked_lines(
        self, lines: list[YarnLine], estimates: dict[tuple[str, int], Decimal] | None = None
    ) -> list[tuple[YarnLine, str, int | None, Decimal]]:
        """The yarn lines ticked Se as (line, count read from the name, twist, estimated Se kg)."""
        counts = CountBusiness()
        return [
            (line, self.twist_count(line),
             counts.twist_from_text(line.twist_tpm) or counts.twist_in_name(line.source_yarn_name),
             (estimates or {}).get((line.direction.value, line.seq), Decimal(0)))
            for line in lines
            if line.is_twisted
        ]  # fmt: skip

    def weft_ply_groups(
        self, ticked: list[tuple[YarnLine, str, int | None, Decimal]]
    ) -> tuple[list[list[int]], list[list[int]]]:
        """BR-159 (2026-12-04): at least 2 Ngang lines ticked Se, each the whole fabric yarn row (raw rate 100%), with
        the same one-part count (not carbon / spandex) and twist and near-equal ratios are twisted together. Returns
        (groups joined into one "<count>/n" Se line, groups whose count already has "/k": only checked, BR-159 e)."""
        counts, cones = CountBusiness(), ConeBusiness()
        by_key: dict[tuple[str, int | None], list[int]] = {}
        for i, (line, count, twist, _) in enumerate(ticked):
            whole = line.raw_rate is not None and line.raw_rate >= HUNDRED
            several = "+" in f"{count} {line.yarn_name} {line.source_yarn_name}"  # "TENCEL 45 + P75": not one count
            if line.direction != YarnDirection.WEFT or not whole or not count or several:
                continue
            if cones.minor_kind(f"{line.yarn_name} {line.source_yarn_name}"):
                continue
            by_key.setdefault((counts.normalize(count), twist), []).append(i)
        joined: list[list[int]] = []
        checked: list[list[int]] = []
        for group in by_key.values():
            ratios = [ticked[i][0].ratio for i in group]
            if len(group) < 2 or min(ratios) <= 0 or max(ratios) > min(ratios) * PLY_GAP:
                continue
            plied = any(
                "/" in ticked[i][1] or "/" in counts.count_from_yarn_name(ticked[i][0].source_yarn_name) for i in group
            )  # the bought yarn or the fabric yarn name already says "/k" (DTY 75D/36F/2): only checked, BR-159 e
            (checked if plied else joined).append(group)
        return joined, checked

    def ply_warnings(self, lines: list[YarnLine], twist_lines: list[TwistLine]) -> list[str]:
        """BR-159 f, e: reminders (not blocking) while the Ngang Se lines are still the app suggestion."""
        suggested = [t for t in twist_lines if t.direction == WEFT_TWIST and t.suggested]
        if not suggested:
            return []
        ticked = self.ticked_lines(lines)
        joined, checked = self.weft_ply_groups(ticked)
        counts = CountBusiness()
        firsts = {counts.normalize(t.count.split("+")[0]) for t in suggested}
        messages = []
        for group in joined:
            count = f"{ticked[group[0]][1]}/{len(group)}"
            if counts.normalize(count) in firsts:
                names = ", ".join(ticked[i][0].yarn_name for i in group)
                messages.append(PLY_JOINED.format(names=names, count=count))
        messages += [PLY_CHECK.format(names=", ".join(ticked[i][0].yarn_name for i in group)) for group in checked]
        return messages

    def suggest_twist_lines(self, lines: list[YarnLine], estimates: dict[tuple[str, int], Decimal]) -> list[TwistLine]:
        """BR-86: one Se line per (direction, count, twist) of the yarn lines ticked Se. Direction Dọc / Ngang, twist =
        number before "T/M", count read from the yarn name ("" when not readable), fiber system by BR-83, quantity =
        estimated Se output (BR-19) of the yarn lines of the group (``estimates`` by (direction, seq)). A carbon yarn
        twisted with a main yarn adds its kg to that line, whose count gets " + CB" (fix 2026-12-03). Ngang yarns
        twisted together (BR-159, 2026-12-04) are one line "<count>/n" with their kg added."""
        counts = CountBusiness()
        ticked = self.ticked_lines(lines, estimates)
        partners, joined = self.carbon_partners(ticked)
        plies, _ = self.weft_ply_groups(ticked)
        heads = {group[0]: group for group in plies}
        members = {i for group in plies for i in group[1:]}
        groups: dict[tuple[str, str, int | None], Decimal] = {}
        for i, (line, count, twist, qty) in enumerate(ticked):
            if i in joined or i in members:
                continue
            ply = heads.get(i, [i])
            if len(ply) > 1:
                count = f"{count}/{len(ply)}"
                qty = sum((ticked[j][3] for j in ply), Decimal(0))
            carbons = [c for j in ply for c in partners.get(j, [])]
            if carbons:
                qty += sum((ticked[c][3] for c in carbons), Decimal(0))
                if CARBON_MARK not in [p.strip() for p in count.split("+")]:
                    count = f"{count} + {CARBON_MARK}" if count else CARBON_MARK
            key = (TWIST_DIRECTION[line.direction], count, twist)
            groups[key] = groups.get(key, Decimal(0)) + qty
        return [
            TwistLine(
                direction=direction,
                count=count,
                twist=twist,
                quantity_kg=quantity,
                fiber_system=counts.suggest_fiber(count),
                fiber_suggested=bool(count),
                suggested=True,
                suggestion_key=self.twist_key(direction, count, twist),
            )  # fmt: skip
            for (direction, count, twist), quantity in groups.items()
        ]

    def twist_key(self, direction: str, count: str, twist: int | None) -> str:
        """BR-86: one suggestion = one (direction, count, twist) group."""
        return f"{direction}|{count}|{'' if twist is None else twist}"

    def still_suggestion(self, line: TwistLine, offered: TwistLine | None) -> bool:
        """BR-86: a line is still the app suggestion when it says so and no cell differs from what was suggested."""
        if not line.suggested or offered is None:
            return False
        same_qty = abs((line.quantity_kg or ZERO) - (offered.quantity_kg or ZERO)) <= QTY_TOLERANCE
        return (
            same_qty
            and line.direction == offered.direction
            and line.count == offered.count
            and line.twist == offered.twist
            and line.fiber_system == offered.fiber_system
        )

    def merge_twist_lines(
        self, lines: list[TwistLine], offered: list[TwistLine], skips: list[str], fresh: list[TwistLine]
    ) -> tuple[list[TwistLine], list[str]]:
        """BR-86 (2026-11-23): lines still suggested are replaced by the ``fresh`` suggestion of the same group (or
        dropped when the group is gone); lines typed / edited by sales are kept; a suggestion sales deleted (offered
        last time, missing now) or edited is never suggested again (``skips``); new groups are appended.
        Returns (lines, skips)."""
        by_key = {o.suggestion_key: o for o in offered if o.suggestion_key}
        present = {line.suggestion_key for line in lines if line.suggestion_key}
        skipped = set(skips) | (set(by_key) - present)
        still = [self.still_suggestion(line, by_key.get(line.suggestion_key)) for line in lines]
        skipped |= {line.suggestion_key for line, s in zip(lines, still, strict=True) if not s and line.suggestion_key}
        # BR-159 g (2026-12-04): a suggestion with the direction, count and twist of a line sales typed / edited is not
        # added again (e.g. sales already wrote "75D/2" before the app suggested it)
        kept = {
            self.twist_key(line.direction, CountBusiness().normalize(line.count), line.twist)
            for line, s in zip(lines, still, strict=True)
            if not s
        }
        fresh_by_key = {
            f.suggestion_key: f
            for f in fresh
            if f.suggestion_key not in skipped
            and self.twist_key(f.direction, CountBusiness().normalize(f.count), f.twist) not in kept
        }
        merged: list[TwistLine] = []
        for line, is_suggestion in zip(lines, still, strict=True):
            if not is_suggestion:
                merged.append(line.model_copy(update={"suggested": False}) if line.suggested else line)
            elif line.suggestion_key in fresh_by_key:
                merged.append(fresh_by_key.pop(line.suggestion_key))
        merged += list(fresh_by_key.values())
        return merged, sorted(skipped)

    def fill_fiber_systems(self, lines: list[TwistLine]) -> list[TwistLine]:
        """BR-83: an empty fiber system, or one that is still the app suggestion, follows the count."""
        counts = CountBusiness()
        filled = []
        for line in lines:
            if line.fiber_system is None or line.fiber_suggested:
                suggested = counts.suggest_fiber(line.count)
                line = line.model_copy(
                    update={"fiber_system": suggested or line.fiber_system, "fiber_suggested": suggested is not None}
                )
            filled.append(line)
        return filled
