"""Fixed target / capacity / machine total with its effective date (4.4)."""

from datetime import date
from decimal import Decimal

from pydantic import Field

from backend.core.base import BaseEntity
from backend.features.daily_production_report.models.enums import UnitCode


class FixedTarget(BaseEntity):
    unit_code: UnitCode
    item_code: str = Field(min_length=1, max_length=50)
    value: Decimal = Field(ge=0)
    effective_from: date
    updated_by: str = ""
