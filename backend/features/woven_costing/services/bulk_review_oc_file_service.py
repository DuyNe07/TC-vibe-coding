"""UC-63 Duyệt hàng loạt từ file OC (extension 2026-12-02, BR-113, BR-117): rejected rows with their reason, every
other matched row still waiting is approved."""

from typing import Any

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.dto.department_dto import BulkReviewRequest, BulkReviewResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.department_review import DepartmentReview, OcFileContent, ReviewItem
from backend.features.woven_costing.models.enums import CostsheetStatus, ReviewSource, ReviewStatus
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.department_data import load_review_sources, save_review
from backend.features.woven_costing.repositories.department_repository import (
    DepartmentOcUploadRepository,
    DepartmentReviewRepository,
    SalesRequestRepository,
)
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class BulkReviewOcFileService(BaseService[BulkReviewRequest, BulkReviewResponse]):
    exclusive = (DepartmentReviewRepository, SalesRequestRepository, CostsheetRepository, DyeingJobRepository)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: BulkReviewRequest) -> BulkReviewResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-63")
        business = DepartmentReviewBusiness()
        department = request.department
        business.ensure_department(access.roles(user), department)
        upload = DepartmentOcUploadRepository().get(request.upload_id)
        if upload is None or upload.department != department:
            raise CostsheetNotFoundError("Không tìm thấy file OC đã lưu.")
        sources, norm_sets = load_review_sources(department)
        sources = business.prepare(sources, norm_sets)
        content = OcFileContent(file_name=upload.file_name, rows=upload.rows)
        matched = business.match_file(content, business.items(sources, department), sources,
                                      SalesRequestRepository().list_all(), department).matched  # fmt: skip
        position = {(i.doc_id, i.line_no): n for n, i in enumerate(matched, start=1)}
        rejected = {(t.doc_id, t.line_no): t.reason for t in request.rejected}
        business.ensure_bulk_reasons(sorted((position.get(k, 0), v) for k, v in rejected.items()))  # BR-117
        by, by_name = access.username(user), access.display_name(user)
        approved = refused = 0
        by_sales: dict[str, list[tuple[ReviewItem, str]]] = {}
        for item in matched:
            key = (item.doc_id, item.line_no)
            reason = (rejected.get(key) or "").strip()
            if key not in rejected and item.status != ReviewStatus.WAITING:
                continue  # already checked before: unchanged
            returned = bool(reason) and item.doc_status == CostsheetStatus.CHO_DUYET
            save_review(
                DepartmentReview(
                    department=department, doc_type=item.doc_type, doc_id=item.doc_id, doc_no=item.doc_no,
                    version=item.version, line_no=item.line_no, oc_no=item.oc_no,
                    result=ReviewStatus.REJECTED if reason else ReviewStatus.APPROVED, reason=reason, gaps=item.gaps,
                    source=ReviewSource.FILE, submitted_at=item.submitted_at, doc_status=item.doc_status,
                    fingerprint=item.fingerprint, upload_id=upload.id, reviewed_by=by, reviewed_by_name=by_name,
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
        self.logger.info("UC-63 %s %s: %s approved, %s rejected", department.value, upload.file_name, approved, refused)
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
