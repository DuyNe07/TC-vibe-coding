"""BR-231 source of a new costsheet, BR-232 change of source (2026-12-30)."""

import re
from collections.abc import Sequence

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.costsheet_input import YarnLine
from backend.features.woven_costing.models.enums import (
    NO_WEAVING_FORMS,
    FabricSource,
    SaleForm,
)
from backend.features.woven_costing.models.fabric import Fabric, FabricYarn
from backend.features.woven_costing.models.fabric_source import (
    DEFAULT_SOURCE,
    FILE_SOURCES,
    FabricChoice,
    FabricSet,
    missing_of,
    other_source,
)
from backend.shared.utils import strip_accents

# read before the spaces are dropped; digits glued to a count ("48F/1400T/M") are left alone
_TWIST = re.compile(r"(?<![\d/.,])\d+(?:[.,]\d+)?\s*T/M(?:\s*\([SZ]\))?")

_CARBON = re.compile(r"(WHITE|BLACK)(?:CACBON|CARBON)(?=\d)")  # spelled both ways in the files


class SourceStatusRule(BaseBusinessRule[bool]):
    code = "BR-232"
    message = "Phiếu không ở trạng thái Nháp / Trả lại nên không đổi nguồn được."

    def is_satisfied_by(self, target: bool) -> bool:
        return target


class OtherSourceRule(BaseBusinessRule[Check]):
    """Target text = "<code>|<the only source>"; ok = the code has the wanted source."""

    code = "BR-232"
    message = "Mã vải chỉ có ở một nguồn, không có nguồn khác để đổi."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        code, _, source = target.text.partition("|")
        return f"Mã vải {code} chỉ có ở {source}, không có nguồn khác để đổi."


class FabricSourceBusiness(BaseBusiness[bool]):
    def rules(self) -> Sequence[BaseBusinessRule[bool]]:
        return (SourceStatusRule(),)

    def choose(
        self, fabrics: FabricSet, sale_form: SaleForm | None = None, wanted: FabricSource = DEFAULT_SOURCE
    ) -> FabricChoice:
        """BR-231: the whole data of one source, never specs of one with yarns of the other."""
        if fabrics.is_manual:
            return FabricChoice(fabric=fabrics.base)
        wanted = wanted if wanted in FILE_SOURCES else DEFAULT_SOURCE
        other = other_source(wanted)
        mine, theirs = fabrics.of(wanted), fabrics.of(other)
        code = fabrics.base.tcfno
        if mine is None:
            assert theirs is not None  # a code that is not "Nhập tay" has at least one source
            return FabricChoice(fabric=theirs, note=f"Đang dùng {other} vì {wanted} không có mã {code}.")
        if wanted == DEFAULT_SOURCE and theirs is not None:
            lacking = missing_of(mine, sale_form)
            if lacking and not missing_of(theirs, sale_form):
                return FabricChoice(fabric=theirs, note=f"Đang dùng {other} vì {wanted} thiếu {', '.join(lacking)}.")
        return FabricChoice(fabric=mine, note="" if wanted == DEFAULT_SOURCE else self.picked_note(wanted))

    def picked_note(self, source: FabricSource) -> str:
        return "" if source == DEFAULT_SOURCE else f"Sales chọn dùng {source}."

    def ensure_status(self, editable: bool) -> None:
        """BR-232: only draft / returned costsheets."""
        SourceStatusRule().check(editable)

    def ensure_can_change(self, fabrics: FabricSet | None, target: FabricSource, code: str) -> Fabric:
        """BR-232: the code has the wanted source."""
        found = fabrics.of(target) if fabrics is not None else None
        only = str(fabrics.base.source) if fabrics is not None else "-"
        if fabrics is not None and fabrics.names:
            only = str(fabrics.names[0])
        OtherSourceRule().check(Check(ok=found is not None and target in FILE_SOURCES, text=f"{code}|{only}"))
        assert found is not None  # guarded by the rule above
        return found

    def carried_lines(self, yarns: list[FabricYarn], lines: list[YarnLine]) -> list[YarnLine]:
        """BR-232: the lines of the old source placed on the yarns of the new one with the same direction and name (the
        order may differ), so ``build_yarn_lines`` keeps their price, tax, waste and ticks. Exact names are placed first,
        then names that differ only by the twist, spaces or dashes (2026-12-30: Peace writes "- 600T/M" on the raw yarn,
        WFX does not). A yarn on more lines in the new source takes the line of the same yarn again."""
        left = list(lines)
        placed: dict[int, YarnLine] = {}
        for pool, same_name in ((left, _key), (left, _core), (lines, _core)):
            for i, yarn in enumerate(yarns):
                name = yarn.raw_yarn_name or yarn.yarn_name
                same = [x for x in pool if x.direction == yarn.direction and same_name(x.yarn_name) == same_name(name)]
                if i in placed or not same_name(name) or not same:
                    continue
                line = next((x for x in same if _key(x.source_yarn_name) == _key(yarn.yarn_name)), same[0])
                if pool is left:
                    left.remove(line)
                placed[i] = line.model_copy(update={"seq": yarn.seq, "yarn_name": name})
        return [placed[i] for i in sorted(placed)]

    def unpriced(self, lines: list[YarnLine], sale_form: SaleForm | None) -> list[YarnLine]:
        """BR-232: yarns the sale form charges and that have no price yet."""
        if sale_form in NO_WEAVING_FORMS or sale_form == SaleForm.WEAVING_JOB:
            return []
        return [line for line in lines if line.ratio > 0 and not line.price_input]


def _core(name: str) -> str:
    """The yarn itself: ``_key`` without the twist ("600T/M", "800 T/M (Z)") and the dashes. Counts, ply, blend and the
    other words stay, so 45/1 and 45/2 are never the same yarn. "WHITE CACBON" (Peace) = "WHITE C" (WFX), the same for
    BLACK (user decision 2026-12-30)."""
    return _CARBON.sub(r"\1C", _key(_TWIST.sub(" ", strip_accents(name or "").upper())).replace("-", ""))


def _key(name: str) -> str:
    """Yarn names compared without accents, spaces and case (like BR-128 b)."""
    return "".join(strip_accents(name or "").split()).upper()
