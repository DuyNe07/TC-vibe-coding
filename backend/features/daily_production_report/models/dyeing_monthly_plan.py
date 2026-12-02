"""Monthly targets of Nhuộm HCM (4.5)."""

from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity


class DyeingMonthlyPlan(BaseEntity):
    month: str = Field(pattern=r"^\d{4}-\d{2}$")
    dyeing_total_kg: Decimal
    presetting_total_kg: Decimal
    finishing_total_kg: Decimal
    inbound_total_kg: Decimal
    working_days: Decimal
    updated_by: str = ""
