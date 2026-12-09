"""Persistence of 4.39 dyeing job orders created from an Excel file (extension 2026-12-08)."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.dyeing_job_import import DyeingJobImport


class DyeingJobImportRepository(SqlRepository[DyeingJobImport]):
    def of_job(self, job_id: str) -> DyeingJobImport | None:
        """UC-99: only a job order created from a file has one (a copy has none)."""
        return next(iter(self.find_by(job_id=job_id)), None)
