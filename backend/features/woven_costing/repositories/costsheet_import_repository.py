"""Persistence of 4.31 costsheets created from an Excel file (extension 2026-12-02)."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.costsheet_import import CostsheetImport


class CostsheetImportRepository(SqlRepository[CostsheetImport]):
    def of_costsheet(self, costsheet_id: str) -> CostsheetImport | None:
        """UC-71: only the version created from the file has one (a new version / a copy has none)."""
        return next(iter(self.find_by(costsheet_id=costsheet_id)), None)
