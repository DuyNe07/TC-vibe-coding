"""The year of one employee, as shown by the "Wrapped" pages."""

from datetime import date, datetime
from typing import Any

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.attendance.models.day_result import DayResult


class Wrapped(BaseEntity):
    """``id`` = "<year>-<employee code>": weaving again replaces the row instead of adding one."""

    employee_code: str
    year: int
    data_date: date | None = None  # the figures of HR it was made from
    # the last upload it knows: the files of an earlier month may arrive later and leave ``data_date`` as it was
    uploaded_at: datetime | None = None
    opened: bool = False  # the employee pressed the button; the others were woven along with somebody else's
    data: dict[str, Any] = Field(default_factory=dict)  # what wrapped/slides.js draws (shape: wrapped/mock.js)


class PersonYear(BaseValueObject):
    """What the rankings need to know about one employee. Times = minutes after midnight."""

    code: str
    name: str
    path: tuple[str, ...]  # from the biggest unit to the team
    days: list[DayResult]
    paired: list[DayResult]  # both punches, near the planned hours
    usual: list[DayResult]  # ordinary days of the shift they work most often
    typical_in: int | None = None  # medians of ``usual``
    typical_out: int | None = None
    mean_in: int | None = None
    mean_out: int | None = None
    before: float = 0  # median minutes at the machine before the shift starts
    after: float = 0  # median minutes after it ends
    full_days: int = 0
    due_days: int = 0  # working days without leave or holidays
    worked_days: int = 0
    hours: float = 0
    overtime: float = 0
    late_days: int = 0
    traits: dict[str, int] = Field(default_factory=dict)  # character -> days that showed it
    ranked: bool = False

    @property
    def hours_a_day(self) -> float:
        return self.hours / self.worked_days if self.worked_days else 0

    @property
    def full_share(self) -> float:
        return self.full_days / self.due_days if self.due_days else 0
