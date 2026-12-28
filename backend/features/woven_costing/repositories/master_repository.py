"""Persistence of 4.4 exchange rates, 4.7 / 4.7a factors, 4.8 holidays, 4.9 customers, 4.41 report exchange rates."""

from decimal import Decimal

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.master import (
    Customer,
    CustomerFactorTable,
    ExchangeRate,
    FabricFactor,
    Holiday,
    NamedCustomerFactors,
    ReportExchangeRate,
    initial_fabric_factors,
)

FIRST_REPORT_RATE = ReportExchangeRate(year=2026, rate=Decimal(24200), updated_by="Hệ thống")  # 4.41 (2026-12-21)


class ExchangeRateRepository(SqlRepository[ExchangeRate]):
    def for_month(self, month: int, year: int) -> ExchangeRate | None:
        found = self.find_by(month=month, year=year)
        return found[0] if found else None

    def newest_first(self) -> list[ExchangeRate]:
        return sorted(self.list_all(), key=lambda r: (r.year, r.month), reverse=True)


class ReportExchangeRateRepository(SqlRepository[ReportExchangeRate]):
    """4.41 (2026-12-21, BR-200): the year 2026 = 24.200 is written the first time the table is read."""

    def list_with_seed(self) -> list[ReportExchangeRate]:
        rows = self.list_all()
        if not rows and not self.list_deleted():
            rows = [self.add(FIRST_REPORT_RATE.model_copy())]
        return sorted(rows, key=lambda r: r.year, reverse=True)

    def for_year(self, year: int) -> ReportExchangeRate | None:
        return next((r for r in self.list_with_seed() if r.year == year), None)


class FabricFactorRepository(SqlRepository[FabricFactor]):
    def list_with_seed(self) -> list[FabricFactor]:
        """4.7: the table starts with the initial data of the Excel files (ES17020213, ES17020413)."""
        rows = self.list_all()
        if not rows and not self.list_deleted():
            rows = self.save_many(initial_fabric_factors())
        return sorted(rows, key=lambda f: (f.tcfno, f.stage.value, f.cost_item.value, f.effective_from))


class HolidayRepository(SqlRepository[Holiday]):
    def by_date(self, day: object) -> Holiday | None:
        found = self.find_by(date=day)
        return found[0] if found else None


class CustomerRepository(SqlRepository[Customer]):
    def by_code(self, code: str) -> Customer | None:
        found = self.find_by(customer_code=code)
        return found[0] if found else None

    def sorted_by_name(self) -> list[Customer]:
        return sorted(self.list_all(), key=lambda c: c.name.casefold())


class CustomerFactorRepository(SqlRepository[CustomerFactorTable]):
    """4.7a (2026-12-25): starts empty, Phòng SO types the tables."""

    def with_names(self, customers: CustomerRepository | None = None) -> list[NamedCustomerFactors]:
        """Every table with the current name of its customer, sorted by customer then newest first."""
        tables = self.list_all()
        if not tables:
            return []
        names = {c.id: c.name for c in (customers or CustomerRepository()).list_all()}
        found = [NamedCustomerFactors(customer_name=names.get(t.customer_id, ""), table=t) for t in tables]
        found.sort(key=lambda f: f.table.effective_from, reverse=True)
        return sorted(found, key=lambda f: f.customer_name.casefold())
