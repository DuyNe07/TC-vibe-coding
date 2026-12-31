"""UC-01: read the files and show what they would change. Nothing is stored."""

from backend.core.base import BaseService, utc_now
from backend.features.attendance.builders.change_builder import ChangeBuilder
from backend.features.attendance.builders.file_builder import AttendanceFileBuilder
from backend.features.attendance.builders.import_result_builder import FileResultBuilder, ImportResultBuilder
from backend.features.attendance.business.day_business import DayBusiness
from backend.features.attendance.business.merge_business import MergeBusiness
from backend.features.attendance.dto.import_dto import FileResultDTO, ImportFilesRequest, ImportFilesResponse
from backend.features.attendance.exceptions import AttendanceFileError
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository


class PreviewImportService(BaseService[ImportFilesRequest, ImportFilesResponse]):
    def __init__(self, timesheets: TimesheetRepository | None = None) -> None:
        self.timesheets = timesheets or TimesheetRepository()
        self.merging, self.days = MergeBusiness(), DayBusiness()

    def execute(self, request: ImportFilesRequest) -> ImportFilesResponse:
        parsed, results = [], []
        for file in request.files:
            try:
                parsed.append(AttendanceFileBuilder(file).build())
            except AttendanceFileError as exc:  # one bad file does not hide the result of the others
                self.logger.warning("File %s refused: %s", file.filename, exc.message)
                results.append(FileResultDTO(filename=file.filename, error=exc.message))
        steps = self.merging.merge_all(
            parsed, self.timesheets.of_periods(self.merging.period_keys(parsed)), request.data_date, utc_now()
        )
        results = [FileResultBuilder(s, self.merging.period_labels(s.parsed)).build() for s in steps] + results
        changes = [
            ChangeBuilder(c.employee_code, c.name, c.change, *self.days.change_entries(c.change)).build()
            for s in steps for c in s.result.changed
        ]  # fmt: skip
        self.logger.info("Preview of %s files: %s changed days", len(request.files), len(changes))
        return ImportResultBuilder(results, changes).build()
