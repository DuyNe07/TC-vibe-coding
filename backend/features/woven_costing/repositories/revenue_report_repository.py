"""Persistence of 4.30 monthly revenue reports (extension 2026-12-02)."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.enums import ReportDepartment
from backend.features.woven_costing.models.revenue_report import RevenueReport


class RevenueReportRepository(SqlRepository[RevenueReport]):
    def of_department(self, department: ReportDepartment) -> list[RevenueReport]:
        """Latest month first."""
        rows = self.find_by(department=department.value)
        return sorted(rows, key=lambda r: (r.year, r.month), reverse=True)

    def of_month(self, department: ReportDepartment, month: int, year: int) -> RevenueReport | None:
        return next((r for r in self.of_department(department) if r.month == month and r.year == year), None)
