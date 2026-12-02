"""Monthly plans of Nhuộm HCM (table <developer>__daily_production_report__dyeing_monthly_plan)."""

from backend.core.base import SqlRepository
from backend.features.daily_production_report.models.dyeing_monthly_plan import DyeingMonthlyPlan


class DyeingPlanRepository(SqlRepository[DyeingMonthlyPlan]):
    def by_month(self, month: str) -> DyeingMonthlyPlan | None:
        found = self.find_by(month=month)
        return found[0] if found else None
