"""History of the uploaded files."""

from datetime import datetime

from backend.core.base import SqlRepository
from backend.features.attendance.models.import_batch import ImportBatch


class ImportBatchRepository(SqlRepository[ImportBatch]):
    def newest_first(self) -> list[ImportBatch]:
        return sorted(self.list_all(), key=lambda b: b.created_at, reverse=True)

    def last_upload(self) -> datetime | None:
        """HR uploads for everybody at once: one date for the whole app."""
        return max((b.created_at for b in self.list_all()), default=None)
