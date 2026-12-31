"""MergeResults -> what the upload screen shows."""

from backend.core.base import BaseBuilder
from backend.features.attendance.constants import CHANGES_SHOWN, KIND_LABELS
from backend.features.attendance.dto.common_dto import ChangeDTO
from backend.features.attendance.dto.import_dto import FileResultDTO, ImportFilesResponse
from backend.features.attendance.models.parsed_file import MergeStep


class FileResultBuilder(BaseBuilder[FileResultDTO]):
    def __init__(self, step: MergeStep, periods: list[str]) -> None:
        self.step, self.parsed, self.result, self.periods = step, step.parsed, step.result, periods

    def build(self) -> FileResultDTO:
        return FileResultDTO(
            filename=self.parsed.filename, kind=KIND_LABELS[self.parsed.kind], period=", ".join(self.periods),
            first_day=self.parsed.first_day, last_day=self.parsed.last_day, data_date=self.step.data_date,
            employee_count=len(self.parsed.employees), new_days=self.result.new_days,
            changed_days=self.result.changed_days, same_days=self.result.same_days, older_days=self.result.older_days, clashes=self.step.clashes,
        )  # fmt: skip


class ImportResultBuilder(BaseBuilder[ImportFilesResponse]):
    def __init__(self, files: list[FileResultDTO], changes: list[ChangeDTO]) -> None:
        self.files, self.changes = files, changes

    def build(self) -> ImportFilesResponse:
        return ImportFilesResponse(
            files=self.files, changes=self.changes[:CHANGES_SHOWN], change_count=len(self.changes)
        )
