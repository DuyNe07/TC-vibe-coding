"""Numbers of one unit ready to be laid out in the report (BR-56)."""

from decimal import Decimal

from backend.core.base import BaseValueObject
from backend.features.daily_production_report.models.enums import UnitCode


class UnitReportData(BaseValueObject):
    unit_code: UnitCode
    state: str = ""  # "" = numbers shown; else "Not submitted" / "No production" / "No data"
    metrics: dict[str, Decimal | None] = {}


class ReportTexts(BaseValueObject):
    """Texts decided by the business layer (BR-55, BR-56, BR-57) for one report date."""

    subject: str
    intro: str = ""
    headings: dict[int, str] = {}
    notes: dict[int, str] = {}
    notes_edited: dict[int, bool] = {}
