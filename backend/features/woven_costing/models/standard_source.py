"""4.44 (2026-12-30, BR-239, BR-240): the source (WFX / Peace) every costsheet of a fabric code takes."""

import hashlib
from collections import Counter
from datetime import datetime
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.enums import (
    NO_DYEING_FORMS,
    NO_WEAVING_FORMS,
    FabricSource,
    SaleForm,
    StandardStatus,
    YarnDirection,
)
from backend.features.woven_costing.models.fabric import Fabric
from backend.features.woven_costing.models.fabric_source import DEFAULT_SOURCE, FabricSet, missing_of
from backend.features.woven_costing.models.yarn_names import YarnNames, yarn_counts

ZERO = Decimal(0)
HUNDRED = Decimal(100)
SAME_BELOW = Decimal(1)  # BR-239: yarn needs less than 1 % apart count as the same


class StandardChoice(BaseEntity):
    """4.44 one decision of SO / PD; the newest of a code counts, the older ones are its history."""

    tcfno: str
    source: FabricSource
    reason: str = Field(default="", max_length=500)
    gap_pct: Decimal | None = None
    data_mark: str = ""
    decided_by: str = ""
    decided_by_name: str = ""


class StandardSource(BaseValueObject):
    """The answer for one code; ``source`` None = nobody (and no rule) decided yet."""

    status: StandardStatus
    source: FabricSource | None = None
    gap_pct: Decimal | None = None
    decided_by_name: str = ""
    decided_at: datetime | None = None
    choice_id: str = ""

    @property
    def by_person(self) -> bool:
        return self.status in (StandardStatus.LOCKED, StandardStatus.REVIEW)


def yarn_need(fabric: Fabric, sale_form: SaleForm | None = None) -> Decimal:
    """Grams of yarn for 1 m sold before the losses that are the same for both sources: g/m mộc, stretched by the
    shrinkage of BR-13 when the fabric is dyed."""
    s = fabric.specs
    grams, greige, finished = s.greige_g_per_m or ZERO, s.greige_weft_density or ZERO, s.finished_weft_density or ZERO
    return grams if sale_form in NO_DYEING_FORMS or not greige or not finished else grams * finished / greige


def yarn_shares(fabric: Fabric, names: YarnNames) -> dict[tuple[YarnDirection, str], Decimal]:
    """Share of each yarn (a yarn written on several lines counts once)."""
    shares: dict[tuple[YarnDirection, str], Decimal] = {}
    for y in fabric.yarns:
        key = (y.direction, names.canon(y.raw_yarn_name or y.yarn_name))
        shares[key] = shares.get(key, ZERO) + y.ratio
    return shares


def _counts(fabric: Fabric, names: YarnNames) -> Counter[tuple[YarnDirection, tuple[str, ...]]]:
    seen = {(y.direction, names.canon(y.raw_yarn_name or y.yarn_name)): yarn_counts(y.raw_yarn_name or y.yarn_name)
            for y in fabric.yarns}  # fmt: skip
    return Counter((direction, counts) for (direction, _), counts in seen.items())


def gap_of(wfx: Fabric, peace: Fabric, names: YarnNames, sale_form: SaleForm | None = None) -> Decimal | None:
    """BR-239: % between the yarn needs of both sources, on the smaller one. When both have the same yarns, a yarn
    that takes more in one source and another one less counts too (the total alone would hide it)."""
    a, b = yarn_need(wfx, sale_form), yarn_need(peace, sale_form)
    if a <= 0 or b <= 0:
        return None
    apart = abs(a - b)
    mine, theirs = yarn_shares(wfx, names), yarn_shares(peace, names)
    if mine and set(mine) == set(theirs):
        moved = sum((abs(mine[k] * a - theirs[k] * b) for k in mine), ZERO) / 2
        apart = max(apart, moved)
    return (apart / min(a, b) * HUNDRED).quantize(Decimal("0.01"))


def yarns_differ(fabrics: FabricSet, names: YarnNames) -> bool:
    """BR-238: both sources are there and their yarns are not the same."""
    wfx, peace = fabrics.of(FabricSource.WFX), fabrics.of(FabricSource.PEACE)
    if fabrics.is_manual or wfx is None or peace is None or not wfx.yarns or not peace.yarns:
        return False
    return set(yarn_shares(wfx, names)) != set(yarn_shares(peace, names))


def data_mark(fabrics: FabricSet) -> str:
    """BR-240: changes when a number or a yarn of one source changes (not the name, dates or remarks)."""
    text = "|".join(
        f"{row.source}:{row.specs.model_dump_json()}:"
        + ";".join(f"{y.direction}{y.raw_yarn_name or y.yarn_name}{y.ratio.normalize()}" for y in row.yarns)
        for row in fabrics.sources
    )
    return hashlib.sha256(text.encode()).hexdigest()[:24]


def _by_rule(fabrics: FabricSet, names: YarnNames, sale_form: SaleForm | None) -> StandardSource:
    """BR-239 (a)..(đ) for a code of both sources."""
    wfx, peace = fabrics.of(FabricSource.WFX), fabrics.of(FabricSource.PEACE)
    assert wfx is not None and peace is not None
    lacking = bool(missing_of(wfx, sale_form)), bool(missing_of(peace, sale_form))
    if all(lacking):
        return StandardSource(status=StandardStatus.MISSING)
    if any(lacking):
        return StandardSource(status=StandardStatus.AUTO, source=FabricSource.PEACE if lacking[0] else FabricSource.WFX)
    gap = gap_of(wfx, peace, names, sale_form)
    close = gap is not None and gap < SAME_BELOW
    same = sale_form in NO_WEAVING_FORMS or set(yarn_shares(wfx, names)) == set(yarn_shares(peace, names))
    if same and close:
        return StandardSource(status=StandardStatus.AUTO, source=DEFAULT_SOURCE, gap_pct=gap)
    if close and _counts(wfx, names) == _counts(peace, names):
        return StandardSource(status=StandardStatus.NAMES, gap_pct=gap)
    return StandardSource(status=StandardStatus.OPEN, gap_pct=gap)


def standard_of(
    fabrics: FabricSet, choice: StandardChoice | None, names: YarnNames, sale_form: SaleForm | None = None
) -> StandardSource:
    """BR-239, BR-240. ``sale_form`` (on a costsheet) only matters when a source lacks numbers: a greige sale does not
    need the finished ones."""
    if fabrics.is_manual:
        return StandardSource(status=StandardStatus.AUTO, source=FabricSource.MANUAL)
    if not fabrics.has_both:
        return StandardSource(status=StandardStatus.AUTO, source=fabrics.names[0])
    ruled = _by_rule(fabrics, names, None)
    if choice is not None:
        changed = choice.data_mark != data_mark(fabrics)
        return StandardSource(status=StandardStatus.REVIEW if changed else StandardStatus.LOCKED, source=choice.source,
                              gap_pct=ruled.gap_pct, decided_by_name=choice.decided_by_name,
                              decided_at=choice.created_at, choice_id=choice.id)  # fmt: skip
    if sale_form is not None and any(missing_of(row) for row in fabrics.sources):
        return _by_rule(fabrics, names, sale_form)
    return ruled
