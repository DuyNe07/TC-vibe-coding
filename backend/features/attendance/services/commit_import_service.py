"""UC-02: read the files and store them, and tell the other apps who works here. All files or none."""

from backend.core.base import BaseService, utc_now
from backend.core.people import EmployeeDirectory
from backend.features.attendance.builders.change_builder import ChangeBuilder
from backend.features.attendance.builders.employee_builder import employees_of
from backend.features.attendance.builders.file_builder import AttendanceFileBuilder
from backend.features.attendance.builders.import_result_builder import FileResultBuilder, ImportResultBuilder
from backend.features.attendance.business.day_business import DayBusiness
from backend.features.attendance.business.merge_business import MergeBusiness
from backend.features.attendance.dto.import_dto import ImportFilesRequest, ImportFilesResponse
from backend.features.attendance.models.import_batch import ImportBatch
from backend.features.attendance.repositories.import_batch_repository import ImportBatchRepository
from backend.features.attendance.repositories.timesheet_repository import TimesheetRepository


class CommitImportService(BaseService[ImportFilesRequest, ImportFilesResponse]):
    exclusive = (TimesheetRepository, ImportBatchRepository)  # two people uploading: one after the other

    def __init__(
        self, timesheets: TimesheetRepository | None = None, batches: ImportBatchRepository | None = None
    ) -> None:
        self.timesheets = timesheets or TimesheetRepository()
        self.batches = batches or ImportBatchRepository()
        self.merging, self.days = MergeBusiness(), DayBusiness()

    def execute(self, request: ImportFilesRequest) -> ImportFilesResponse:
        parsed = [AttendanceFileBuilder(file).build() for file in request.files]
        stored = self.timesheets.of_periods(self.merging.period_keys(parsed))
        steps = self.merging.merge_all(parsed, stored, request.data_date, utc_now())
        sheets = {key: sheet for step in steps for key, sheet in step.result.timesheets.items()}
        self.timesheets.save_many(sheets.values())
        who = self.current_user.display_name if self.current_user else ""
        self.batches.save_many(
            ImportBatch(
                filename=s.parsed.filename, kind=s.parsed.kind, data_date=s.data_date, first_day=s.parsed.first_day,
                last_day=s.parsed.last_day, employee_count=len(s.parsed.employees), new_days=s.result.new_days,
                changed_days=s.result.changed_days, older_days=s.result.older_days, uploaded_by=who,
            )
            for s in steps
        )  # fmt: skip
        codes = {s.employee_code for s in sheets.values()}
        EmployeeDirectory().publish(employees_of(self.timesheets.of_employee(c) for c in codes))  # for every app
        changes = [
            ChangeBuilder(c.employee_code, c.name, c.change, *self.days.change_entries(c.change)).build()
            for s in steps for c in s.result.changed
        ]  # fmt: skip
        self.logger.info("Stored %s files: %s timesheets, %s changed days", len(steps), len(sheets), len(changes))
        return ImportResultBuilder(
            [FileResultBuilder(s, self.merging.period_labels(s.parsed)).build() for s in steps],
            changes,
        ).build()
