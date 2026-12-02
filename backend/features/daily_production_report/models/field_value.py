"""Targets of the cell rules BR-13..BR-17 and the date rule BR-04."""

from datetime import date
from decimal import Decimal

from backend.core.base import BaseValueObject
from backend.features.daily_production_report.models.catalog import UnitField
from backend.features.daily_production_report.models.enums import UnitCode


class FieldValue(BaseValueObject):
    field: UnitField
    value: Decimal | None = None
    machine_total: Decimal | None = None
    strict_integer: bool = True


class EntryValues(BaseValueObject):
    unit_code: UnitCode
    values: dict[str, Decimal | None]


class DateCheck(BaseValueObject):
    report_date: date
    today: date
