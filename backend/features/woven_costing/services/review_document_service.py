"""UC-57 Ngành duyệt / UC-58 Ngành từ chối one costsheet version or dyeing job line (extension 2026-12-02)."""

from typing import Any

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.dto.department_dto import ReviewActionRequest, ReviewActionResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.department_review import DepartmentReview
from backend.features.woven_costing.models.enums import CostsheetStatus, ReviewDocType, ReviewStatus
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.department_data import load_review_sources, save_review
from backend.features.woven_costing.repositories.department_repository import (
    DepartmentReviewRepository,
    SalesRequestRepository,
)
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class ReviewDocumentService(BaseService[ReviewActionRequest, ReviewActionResponse]):
    exclusive = (DepartmentReviewRepository, SalesRequestRepository, CostsheetRepository, DyeingJobRepository)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: ReviewActionRequest) -> ReviewActionResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-57" if request.approve else "UC-58")
        business = DepartmentReviewBusiness()
        department = request.department
        business.ensure_department(access.roles(user), department)
        reason = "" if request.approve else business.ensure_reason(request.target.reason)
        sources, norm_sets = load_review_sources(department)
        sources = business.prepare(sources, norm_sets)
        target = request.target
        item = next(
            (
                i
                for i in business.items(sources, department)
                if i.doc_id == target.doc_id and i.line_no == target.line_no and i.doc_type == target.doc_type
            ),
            None,
        )
        if item is None:
            raise CostsheetNotFoundError(
                "Không tìm thấy phiếu cần kiểm (phiếu đã đổi trạng thái hoặc không thuộc ngành)."
            )
        returned = not request.approve and item.doc_status == CostsheetStatus.CHO_DUYET
        save_review(
            DepartmentReview(
                department=department, doc_type=item.doc_type, doc_id=item.doc_id, doc_no=item.doc_no,
                version=item.version, line_no=item.line_no, oc_no=item.oc_no,
                result=ReviewStatus.APPROVED if request.approve else ReviewStatus.REJECTED, reason=reason,
                gaps=item.gaps, source=request.source, submitted_at=item.submitted_at, doc_status=item.doc_status,
                fingerprint=item.fingerprint, reviewed_by=access.username(user), reviewed_by_name=access.display_name(user),
            ),
            return_reason=business.return_reason(department, reason) if returned else "",
            by=access.username(user),
            by_name=access.display_name(user),
        )  # fmt: skip
        label = f"{item.doc_no} v{item.version}" if item.doc_type == ReviewDocType.COSTSHEET else item.doc_no
        if item.line_no:
            label += f" dòng {item.line_no}"
        self.logger.info("UC-%s %s %s: %s", "57" if request.approve else "58", department.value, label, reason or "ok")
        if request.approve:
            return ReviewActionResponse(message=f"Đã duyệt phần {department.value} của {label}.")
        emails = EmailBusiness()  # BR-148 E-05 (a document waiting for approval gets only this e-mail)
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        outcome = notify(self._mailer or self.mailer, emails.resolve,
                         emails.department_rejected(department.value, [(item, reason)]), [item.sales_username],
                         access.username(user), access.display_name(user))  # fmt: skip
        note, warning = outcome_texts([outcome])
        return ReviewActionResponse(message=f"Đã từ chối {label}, Sales đã nhận lý do.", email_note=note,
                                    email_warning=warning)  # fmt: skip
