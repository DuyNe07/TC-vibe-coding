"""UC-57 / UC-58 from the review table (2026-12-02, Screen 9 "Chờ kiểm" / "Đã kiểm"): many rows approved or rejected
at once (BR-113, BR-117: a rejected row needs its reason, otherwise nothing is saved)."""

from typing import Any

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.dto.department_dto import BulkReviewItemsRequest, BulkReviewResponse
from backend.features.woven_costing.models.department_review import DepartmentReview, ReviewItem
from backend.features.woven_costing.models.enums import CostsheetStatus, ReviewStatus
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.department_data import load_review_sources, save_review
from backend.features.woven_costing.repositories.department_repository import (
    DepartmentReviewRepository,
    SalesRequestRepository,
)
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class BulkReviewItemsService(BaseService[BulkReviewItemsRequest, BulkReviewResponse]):
    exclusive = (DepartmentReviewRepository, SalesRequestRepository, CostsheetRepository, DyeingJobRepository)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: BulkReviewItemsRequest) -> BulkReviewResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-57")
        if request.reject:
            access.ensure_use_case(user, "UC-58")
        business = DepartmentReviewBusiness()
        department = request.department
        business.ensure_department(access.roles(user), department)
        sources, norm_sets = load_review_sources(department)
        sources = business.prepare(sources, norm_sets)
        items = {(i.doc_id, i.line_no): i for i in business.items(sources, department)}
        rejected = {(t.doc_id, t.line_no): t.reason for t in request.reject}
        business.ensure_bulk_reasons([(n, t.reason) for n, t in enumerate(request.reject, start=1)])  # BR-117
        by, by_name = access.username(user), access.display_name(user)
        approved = refused = 0
        by_sales: dict[str, list[tuple[ReviewItem, str]]] = {}
        wanted = [(t.doc_id, t.line_no) for t in request.approve if (t.doc_id, t.line_no) not in rejected]
        for key in [*wanted, *rejected]:
            item = items.get(key)
            if item is None:
                continue  # no longer in the department list (status changed meanwhile)
            reason = (rejected.get(key) or "").strip()
            returned = bool(reason) and item.doc_status == CostsheetStatus.CHO_DUYET
            save_review(
                DepartmentReview(
                    department=department, doc_type=item.doc_type, doc_id=item.doc_id, doc_no=item.doc_no,
                    version=item.version, line_no=item.line_no, oc_no=item.oc_no,
                    result=ReviewStatus.REJECTED if reason else ReviewStatus.APPROVED, reason=reason, gaps=item.gaps,
                    source=request.source, submitted_at=item.submitted_at, doc_status=item.doc_status,
                    fingerprint=item.fingerprint, reviewed_by=by, reviewed_by_name=by_name,
                ),
                return_reason=business.return_reason(department, reason) if returned else "",
                by=by,
                by_name=by_name,
            )  # fmt: skip
            if reason:
                refused += 1
                by_sales.setdefault(item.sales_username, []).append((item, reason))
            else:
                approved += 1
        self.logger.info("UC-57/58 %s table: %s approved, %s rejected", department.value, approved, refused)
        emails = EmailBusiness()  # BR-148 E-05: one e-mail per creator
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        note, warning = outcome_texts(
            notify(self._mailer or self.mailer, emails.resolve, emails.department_rejected(department.value, rows),
                   [sales], by, by_name)
            for sales, rows in by_sales.items()
        )  # fmt: skip
        return BulkReviewResponse(approved=approved, rejected=refused,
                                  message=f"Đã duyệt {approved} phiếu, từ chối {refused} phiếu.", email_note=note,
                                  email_warning=warning)  # fmt: skip
