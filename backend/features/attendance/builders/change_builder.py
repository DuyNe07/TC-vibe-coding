"""DayChange -> a row of the "Điều chỉnh" tables."""

from backend.core.base import BaseBuilder
from backend.features.attendance.builders.text_builder import ChangeNoteBuilder, data_day, entries_text
from backend.features.attendance.constants import KIND_LABELS
from backend.features.attendance.dto.common_dto import ChangeDTO
from backend.features.attendance.models.day_result import CodeEntry
from backend.features.attendance.models.enums import FileKind
from backend.features.attendance.models.timesheet import DayChange


class ChangeBuilder(BaseBuilder[ChangeDTO]):
    def __init__(
        self, employee_code: str, name: str, change: DayChange, before: list[CodeEntry], after: list[CodeEntry]
    ) -> None:
        self.employee_code, self.name, self.change, self.before, self.after = employee_code, name, change, before, after

    def build(self) -> ChangeDTO:
        punches = self.change.source is FileKind.PUNCHES
        return ChangeDTO(
            employee_code=self.employee_code, name=self.name, day=self.change.day,
            source=KIND_LABELS[self.change.source],
            before=self.change.before if punches else entries_text(self.before),
            after=self.change.after if punches else entries_text(self.after),
            data_day=data_day(self.change.after_at), note=ChangeNoteBuilder(self.change, self.before, self.after).build(),
        )  # fmt: skip
