"""Persistence of 4.26 process reference uploads and their 4.25 rows (extension 2026-11-30)."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.process_reference import ProcessRefRow, ProcessRefUpload


class ProcessRefUploadRepository(SqlRepository[ProcessRefUpload]):
    def latest_first(self) -> list[ProcessRefUpload]:
        return sorted(self.list_all(), key=lambda u: u.created_at, reverse=True)

    def current(self) -> ProcessRefUpload | None:
        """The upload in use = the latest saved one."""
        uploads = self.latest_first()
        return uploads[0] if uploads else None


class ProcessRefRowRepository(SqlRepository[ProcessRefRow]):
    def of_upload(self, upload_id: str) -> list[ProcessRefRow]:
        return self.find_by(upload_id=upload_id)
