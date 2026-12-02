"""A threshold breached by one metric (BR-30)."""

from decimal import Decimal

from backend.core.base import BaseValueObject
from backend.features.daily_production_report.models.enums import Comparison


class ThresholdSetting(BaseValueObject):
    """Value in force of one threshold (stored or default)."""

    key: str
    value: Decimal
    active: bool = True


class Breach(BaseValueObject):
    rule_code: str
    metric: str
    label: str
    value: Decimal
    threshold: Decimal
    comparison: Comparison
    value_unit: str
    decimals: int
    message: str
