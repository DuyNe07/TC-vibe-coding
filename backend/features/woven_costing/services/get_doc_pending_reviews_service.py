"""UC-100 (extension 2026-12-08): the parts of one costsheet / dyeing job order waiting for the departments of the
user (BR-163), shown as the "Duyệt giá ngành" box on Screens 2 and 8. Approving / rejecting runs UC-57 / UC-58."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.department_builders import ReviewItemsBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import DocPendingReviewResponse, DocReviewRequest
from backend.features.woven_costing.models.enums import ReviewStatus
from backend.features.woven_costing.repositories.department_data import load_doc_review_sources


class GetDocPendingReviewsService(BaseService[DocReviewRequest, DocPendingReviewResponse]):
    def execute(self, request: DocReviewRequest) -> DocPendingReviewResponse:
        access = AccessBusiness()
        user = self.current_user
        business = DepartmentReviewBusiness()
        departments = business.departments(access.roles(user)) if user is not None else []
        if not departments:  # Sales and the other roles: no box (BR-163)
            return DocPendingReviewResponse()
        waiting = []
        for department in departments:
            sources, norm_sets = load_doc_review_sources(department, request.doc_type, request.doc_id)
            if not sources.sheets and not sources.jobs:
                return DocPendingReviewResponse()
            sources = business.prepare(sources, norm_sets)
            waiting += [i for i in business.items(sources, department) if i.status == ReviewStatus.WAITING]
        waiting.sort(key=lambda i: (i.department.value, i.line_no))
        self.logger.info("UC-100 %s: %s parts waiting for %s", request.doc_id, len(waiting),
                         ", ".join(d.value for d in departments))  # fmt: skip
        return DocPendingReviewResponse(items=ReviewItemsBuilder(waiting).build())
