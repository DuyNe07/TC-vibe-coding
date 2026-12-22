"""Persistence of 4.30 monthly revenue reports (extension 2026-12-02; plan versions 2026-12-21, BR-203)."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.enums import ReportDepartment, ReportType
from backend.features.woven_costing.models.revenue_report import RevenueReport


class RevenueReportRepository(SqlRepository[RevenueReport]):
    def of_department(self, department: ReportDepartment) -> list[RevenueReport]:
        """The actual reports, latest month first."""
        rows = [r for r in self.find_by(department=department.value) if r.report_type == ReportType.ACTUAL]
        return sorted(rows, key=lambda r: (r.year, r.month), reverse=True)

    def of_month(self, department: ReportDepartment, month: int, year: int) -> RevenueReport | None:
        """The actual report of the month."""
        return next((r for r in self.of_department(department) if r.month == month and r.year == year), None)

    def plans_of_month(self, department: ReportDepartment, month: int, year: int) -> list[RevenueReport]:
        """BR-203: the plan versions of the month, first one first."""
        rows = [
            r for r in self.find_by(department=department.value)
            if r.report_type == ReportType.PLAN and r.month == month and r.year == year
        ]  # fmt: skip
        return sorted(rows, key=lambda r: r.plan_no)

    def version(self, department: ReportDepartment, month: int, year: int, kind: ReportType,
                plan_no: int | None = None) -> RevenueReport | None:  # fmt: skip
        """The actual report, or plan number ``plan_no`` (None = the latest plan)."""
        if kind == ReportType.ACTUAL:
            return self.of_month(department, month, year)
        plans = self.plans_of_month(department, month, year)
        if plan_no is None:
            return plans[-1] if plans else None
        return next((r for r in plans if r.plan_no == plan_no), None)
