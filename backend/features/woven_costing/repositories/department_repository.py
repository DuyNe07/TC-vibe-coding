"""Persistence of 4.27 department reviews, 4.28 sales requests and 4.29 OC uploads (extension 2026-12-02)."""

from backend.core.base import SqlRepository
from backend.features.woven_costing.models.department_review import (
    DepartmentOcUpload,
    DepartmentReview,
    SalesRequest,
)
from backend.features.woven_costing.models.enums import Department


class DepartmentReviewRepository(SqlRepository[DepartmentReview]):
    def of_department(self, department: Department) -> list[DepartmentReview]:
        return sorted(self.find_by(department=department.value), key=lambda r: r.created_at)

    def of_doc(self, doc_id: str) -> list[DepartmentReview]:
        return sorted(self.find_by(doc_id=doc_id), key=lambda r: r.created_at)


class SalesRequestRepository(SqlRepository[SalesRequest]):
    def latest_first(self) -> list[SalesRequest]:
        return sorted(self.list_all(), key=lambda r: r.created_at, reverse=True)

    def numbers(self) -> list[str]:
        return [r.request_no for r in self.list_all()]


class DepartmentOcUploadRepository(SqlRepository[DepartmentOcUpload]):
    def of_department(self, department: Department) -> list[DepartmentOcUpload]:
        """Latest first."""
        return sorted(self.find_by(department=department.value), key=lambda u: u.created_at, reverse=True)
