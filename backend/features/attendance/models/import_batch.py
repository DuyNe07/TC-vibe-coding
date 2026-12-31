"""One uploaded file (history of the uploads)."""

from datetime import date

from backend.core.base import BaseEntity
from backend.features.attendance.models.enums import FileKind


class ImportBatch(BaseEntity):
    filename: str
    kind: FileKind
    data_date: date  # HR closed the figures on this day
    first_day: date
    last_day: date
    employee_count: int
    new_days: int
    changed_days: int
    older_days: int
    uploaded_by: str = ""
