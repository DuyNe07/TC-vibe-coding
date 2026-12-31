"""4.43 (2026-12-30, BR-235, BR-236): two names of one yarn, and how yarn names are compared."""

import re
from collections.abc import Iterable
from datetime import datetime

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.woven_costing.models.enums import YarnPairStatus
from backend.shared.utils import strip_accents

# read before the spaces are dropped; digits glued to a count ("48F/1400T/M") are left alone
_TWIST = re.compile(r"(?<![\d/.,])\d+(?:[.,]\d+)?\s*T/M(?:\s*\([SZ]\))?")
_CARBON = re.compile(r"(WHITE|BLACK)(?:CACBON|CARBON)(?=\d)")  # spelled both ways in the files
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


def yarn_key(name: str) -> str:
    """Yarn names compared without accents, spaces and case (like BR-128 b)."""
    return "".join(strip_accents(name or "").split()).upper()


def yarn_core(name: str) -> str:
    """The yarn itself: ``yarn_key`` without the twist ("600T/M", "800 T/M (Z)") and the dashes. Counts, ply, blend and
    the other words stay, so 45/1 and 45/2 are never the same yarn. "WHITE CACBON" (Peace) = "WHITE C" (WFX), the same
    for BLACK (user decision 2026-12-30)."""
    return _CARBON.sub(r"\1C", yarn_key(_TWIST.sub(" ", strip_accents(name or "").upper())).replace("-", ""))


def yarn_counts(name: str) -> tuple[str, ...]:
    """BR-236: every number of the name but the twist (counts, filaments, ply, blend), in order."""
    return tuple(n.replace(",", ".") for n in _NUMBER.findall(_TWIST.sub(" ", strip_accents(name or "").upper())))


class YarnNamePair(BaseEntity):
    """4.43 two names of one yarn."""

    name_a: str = Field(max_length=200)
    name_b: str = Field(max_length=200)
    status: YarnPairStatus = YarnPairStatus.WAITING
    different_count: bool = False  # SO confirmed although the counts differ (BR-236)
    reason: str = Field(default="", max_length=500)
    tcfno: str = ""
    file_name: str = ""
    requested_by: str = ""
    requested_by_name: str = ""
    decided_by: str = ""
    decided_by_name: str = ""
    decided_at: datetime | None = None

    def joins(self, a: str, b: str) -> bool:
        return {yarn_core(self.name_a), yarn_core(self.name_b)} == {yarn_core(a), yarn_core(b)}


class YarnNames(BaseValueObject):
    """BR-235: the names SO joined ("Đang dùng"), followed from one to the next (A = B, B = C -> A = C)."""

    roots: dict[str, str] = Field(default_factory=dict)

    @classmethod
    def of(cls, pairs: Iterable[YarnNamePair]) -> "YarnNames":
        roots: dict[str, str] = {}

        def root(core: str) -> str:
            while roots.get(core, core) != core:
                core = roots[core]
            return core

        for pair in pairs:
            if pair.status == YarnPairStatus.ACTIVE:
                a, b = root(yarn_core(pair.name_a)), root(yarn_core(pair.name_b))
                if a != b:
                    roots[max(a, b)] = min(a, b)
        return cls(roots={core: root(core) for core in roots})

    def canon(self, name: str) -> str:
        core = yarn_core(name)
        return self.roots.get(core, core)
