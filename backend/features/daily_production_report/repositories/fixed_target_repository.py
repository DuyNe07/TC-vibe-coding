"""Fixed targets with their effective dates (table <developer>__daily_production_report__fixed_target)."""

from datetime import date

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.enums import UnitCode
from backend.features.daily_production_report.models.fixed_target import FixedTarget


class FixedTargetRepository(SqlRepository[FixedTarget]):
    def find_row(self, unit_code: UnitCode, item_code: str, effective_from: date) -> FixedTarget | None:
        """BR-61: one row per (unit, item, effective date)."""
        found = self.find_by(unit_code=unit_code, item_code=item_code, effective_from=effective_from)
        return found[0] if found else None
