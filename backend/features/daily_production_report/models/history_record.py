"""One unit-day read from a history file (5.2 - 5.5) and its decision (BR-74, BR-75)."""

from datetime import date
from decimal import Decimal

from backend.core.base import BaseValueObject
from backend.features.daily_production_report.models.enums import HistoryResult, UnitCode


class HistoryRecord(BaseValueObject):
    unit_code: UnitCode
    report_date: date | None = None
    values: dict[str, Decimal | None] = {}
    note: str = ""
    errors: tuple[str, ...] = ()  # problems found while reading the row (missing cell, not a number...)
    strict_integers: bool = True  # False for legacy files: decimals of integer cells are kept (AC-36)


class HistoryDecision(BaseValueObject):
    record: HistoryRecord
    result: HistoryResult
    reason: str = ""
