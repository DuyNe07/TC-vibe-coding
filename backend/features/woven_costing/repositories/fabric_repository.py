"""Persistence of 4.1 / 4.2 fabrics and 4.3 import logs."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.fabric import Fabric, FabricImportLog
from backend.features.woven_costing.models.fabric_source import FabricSet, FabricSourceData


class FabricRepository(SqlRepository[Fabric]):
    """Table <developer>__woven_costing__fabric (one document per TCFNO, yarns inside)."""

    def by_tcfno(self, tcfno: str) -> Fabric | None:
        found = self.find_by(tcfno=tcfno.strip().upper())
        return found[0] if found else None

    def index_by_tcfno(self) -> dict[str, Fabric]:
        return {f.tcfno: f for f in self.list_all()}


class FabricSourceRepository(SqlRepository[FabricSourceData]):
    """Table <developer>__woven_costing__fabric_source (4.1a: one document per TCFNO × WFX / Peace, BR-230)."""

    def of_code(self, tcfno: str) -> list[FabricSourceData]:
        return self.find_by(tcfno=tcfno.strip().upper())


def load_fabric_set(tcfno: str) -> FabricSet | None:
    """The 4.1 row of a code with the data of its sources."""
    base = FabricRepository().by_tcfno(tcfno) if tcfno else None
    return FabricSet.of_rows(base, FabricSourceRepository().of_code(base.tcfno)) if base is not None else None


def load_fabric_sets() -> dict[str, FabricSet]:
    rows: dict[str, list[FabricSourceData]] = {}
    for row in FabricSourceRepository().list_all():
        rows.setdefault(row.tcfno, []).append(row)
    return {f.tcfno: FabricSet.of_rows(f, rows.get(f.tcfno, [])) for f in FabricRepository().list_all()}


class FabricImportLogRepository(SqlRepository[FabricImportLog]):
    def latest(self, limit: int) -> list[FabricImportLog]:
        return sorted(self.list_all(), key=lambda log: log.created_at, reverse=True)[:limit]
