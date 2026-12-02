"""Holiday (4.9)."""

from datetime import date

from pydantic import Field

from backend.core.base import BaseEntity


class Holiday(BaseEntity):
    holiday_date: date
    name: str = Field(min_length=1, max_length=100)
