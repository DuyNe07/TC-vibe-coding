"""Value objects describing the fixed catalogue: units, number cells, targets, thresholds, derived rows."""

from decimal import Decimal

from backend.core.base import BaseValueObject
from backend.features.daily_production_report.models.enums import Comparison, UnitCode


class UnitInfo(BaseValueObject):
    """One unit of section 3."""

    code: UnitCode
    name: str
    mail_name: str
    section: int
    sheet_name: str  # sheet of the history template (5.2)


class UnitField(BaseValueObject):
    """One number cell of a unit (4.2a)."""

    field: str
    label: str
    group: str = ""  # XM1 VL: "Chuyền cũ" / "Chuyền mới" / "Chung"
    unit: str = ""  # kg, mét, máy, $, giờ, %, pcs, người, yds
    decimals: int = 0
    is_percent: bool = False
    required: bool = True
    target_item: str | None = None  # fixed target (4.4) shown as target of the cell
    max_item: str | None = None  # BR-15: total machines of the cell
    positive: bool = False  # BR-17: must be > 0
    max_value: Decimal | None = None  # BR-17: working hours <= 24


class TargetItem(BaseValueObject):
    """One fixed target (4.4) with its initial value (effective from 2026-01-01)."""

    unit_code: UnitCode
    item_code: str
    label: str
    default: Decimal


class DerivedRow(BaseValueObject):
    """A calculated, read-only row of the entry table (4.2b)."""

    label: str
    group: str = ""
    unit: str = ""
    actual_key: str | None = None
    target_key: str | None = None
    percent_key: str | None = None


class ThresholdMetric(BaseValueObject):
    """One metric checked by a threshold for one unit."""

    unit_code: UnitCode
    metric: str
    label: str


class ThresholdDef(BaseValueObject):
    """One note threshold (BR-31..BR-46). ``key`` is unique (BR-44 and BR-46 have two values)."""

    key: str
    rule_code: str
    unit_name: str
    indicator: str
    comparison: Comparison
    default: Decimal
    value_unit: str = "%"
    decimals: int = 1
    metrics: tuple[ThresholdMetric, ...]

    @property
    def is_percent(self) -> bool:
        return self.value_unit == "%"
