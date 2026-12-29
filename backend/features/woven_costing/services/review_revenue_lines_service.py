"""UC-105 (extension 2026-12-21, BR-197): the department approves / rejects documents straight on the revenue report.
Each document line is written once in 4.27 like UC-57 / UC-58 (BR-113: a sheet waiting for approval is returned to
sales); the amounts of the report do not change."""

from typing import Any

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueReviewRequest, RevenueReviewResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.department_review import DepartmentReview, ReviewItem
from backend.features.woven_costing.models.enums import CostsheetStatus, Department, ReviewSource, ReviewStatus
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.department_data import load_review_sources, save_review
from backend.features.woven_costing.repositories.department_repository import (
    DepartmentReviewRepository,
    SalesRequestRepository,
)
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class ReviewRevenueLinesService(BaseService[RevenueReviewRequest, RevenueReviewResponse]):
    exclusive = (DepartmentReviewRepository, SalesRequestRepository, CostsheetRepository, DyeingJobRepository)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: RevenueReviewRequest) -> RevenueReviewResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-105")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        report_department = request.department or next(iter(business.departments(roles)), None)
        if report_department is None:
            raise CostsheetNotFoundError("Tài khoản của bạn chưa có vai trò ngành.")
        business.ensure_department(roles, report_department)
        department = Department(report_department.value)
        reviews = DepartmentReviewBusiness()
        reviews.ensure_department(roles, department)
        sources, norm_sets = load_review_sources(department)
        items = business.review_items(reviews.prepare(sources, norm_sets), report_department)
        rows = [(r.oc_no, r.doc_id, r.line_no, r.approve, r.reject, r.reason) for r in request.rows]
        chosen = business.review_rows(rows, items, report_department)  # nothing saved when a row is wrong
        by, by_name = access.username(user), access.display_name(user)
        approved = refused = 0
        by_sales: dict[str, list[tuple[ReviewItem, str]]] = {}
        for item, reason in chosen:
            returned = bool(reason) and item.doc_status == CostsheetStatus.CHO_DUYET
            save_review(
                DepartmentReview(
                    department=department, doc_type=item.doc_type, doc_id=item.doc_id, doc_no=item.doc_no,
                    version=item.version, line_no=item.line_no, oc_no=item.oc_no,
                    result=ReviewStatus.REJECTED if reason else ReviewStatus.APPROVED, reason=reason, gaps=item.gaps,
                    source=ReviewSource.REPORT, submitted_at=item.submitted_at, doc_status=item.doc_status,
                    fingerprint=item.fingerprint, reviewed_by=by, reviewed_by_name=by_name,
                ),
                return_reason=reviews.return_reason(department, reason) if returned else "",
                by=by,
                by_name=by_name,
            )  # fmt: skip
            if reason:
                refused += 1
                by_sales.setdefault(item.sales_username, []).append((item, reason))
            else:
                approved += 1
        self.logger.info("UC-105 %s report: %s approved, %s rejected", department.value, approved, refused)
        emails = EmailBusiness()  # BR-148 E-05 like UC-58: one e-mail per creator
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        note, warning = outcome_texts(
            notify(self._mailer or self.mailer, emails.resolve, emails.department_rejected(department.value, found),
                   [sales], by, by_name)
            for sales, found in by_sales.items()
        )  # fmt: skip
        return RevenueReviewResponse(approved=approved, rejected=refused,
                                     message=f"Đã lưu kết quả kiểm: {approved} duyệt, {refused} từ chối.",
                                     email_note=note, email_warning=warning)  # fmt: skip
