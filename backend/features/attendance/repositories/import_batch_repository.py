"""History of the uploaded files."""

from datetime import date, datetime

from backend.core.base import SqlRepository
from backend.features.attendance.models.import_batch import ImportBatch


class ImportBatchRepository(SqlRepository[ImportBatch]):
    def newest_first(self) -> list[ImportBatch]:
        return sorted(self.list_all(), key=lambda b: b.created_at, reverse=True)

    def last_upload(self) -> datetime | None:
        return max((b.created_at for b in self.list_all()), default=None)

    def last_data_date(self) -> date | None:
        """The newest "Ngày HR chốt số liệu", not the day of the upload. One date for everybody."""
        return max((b.data_date for b in self.list_all()), default=None)
