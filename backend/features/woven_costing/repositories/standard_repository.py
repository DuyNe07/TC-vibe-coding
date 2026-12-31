"""Persistence of 4.43 (yarn names) and 4.44 (standard source) (2026-12-30)."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.enums import SaleForm
from backend.features.woven_costing.models.fabric_source import FabricSet
from backend.features.woven_costing.models.standard_source import StandardChoice, StandardSource, standard_of
from backend.features.woven_costing.models.yarn_names import YarnNamePair, YarnNames


class StandardSourceRepository(SqlRepository[StandardChoice]):
    """Table <developer>__woven_costing__standard_source (one document per decision, the newest counts)."""

    def history(self, tcfno: str) -> list[StandardChoice]:
        return sorted(self.find_by(tcfno=tcfno.strip().upper()), key=lambda c: c.created_at, reverse=True)

    def current(self, tcfno: str) -> StandardChoice | None:
        return next(iter(self.history(tcfno)), None)

    def latest(self) -> dict[str, StandardChoice]:
        return {c.tcfno: c for c in sorted(self.list_all(), key=lambda c: c.created_at)}


class YarnNameRepository(SqlRepository[YarnNamePair]):
    """Table <developer>__woven_costing__yarn_name."""

    def names(self) -> YarnNames:
        return YarnNames.of(self.list_all())


def load_standard(fabrics: FabricSet | None, sale_form: SaleForm | None) -> StandardSource | None:
    """BR-239 / BR-240 for one code."""
    if fabrics is None:
        return None
    choice = StandardSourceRepository().current(fabrics.base.tcfno) if fabrics.has_both else None
    return standard_of(fabrics, choice, YarnNameRepository().names(), sale_form)
