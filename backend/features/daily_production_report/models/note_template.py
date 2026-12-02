"""Ready-made English note sentence (4.8)."""

from pydantic import Field

from backend.core.base import BaseEntity
from backend.features.daily_production_report.models.enums import UnitCode


class NoteTemplate(BaseEntity):
    text: str = Field(min_length=1, max_length=300)
    unit_code: UnitCode | None = None  # None = every unit ("Tất cả")
    active: bool = True
