"""UC-56 Danh sách chờ ngành kiểm (extension 2026-12-02, BR-110..BR-112, BR-115)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.department_builders import ReviewItemsBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import ReviewListRequest, ReviewListResponse
from backend.features.woven_costing.models.enums import RequestStatus, ReviewStatus
from backend.features.woven_costing.repositories.department_data import load_review_sources, refresh_requests


class ListDepartmentReviewsService(BaseService[ReviewListRequest, ReviewListResponse]):
    def execute(self, request: ReviewListRequest) -> ReviewListResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-56")
        business = DepartmentReviewBusiness()
        roles = access.roles(user)
        departments = business.departments(roles)
        department = request.department or (departments[0] if departments else None)
        if department is None:
            return ReviewListResponse()
        business.ensure_department(roles, department)
        sources, norm_sets = load_review_sources(department)
        sources = business.prepare(sources, norm_sets)
        items = business.items(sources, department)
        requests = refresh_requests(sources.sheets, sources.jobs, business.completion)  # BR-115
        shown = business.filter_items(items, request.status, request.keyword, request.customer_name,
                                      request.sales_username, request.date_from, request.date_to)  # fmt: skip
        self.logger.info("UC-56 %s: %s of %s items", department.value, len(shown), len(items))
        return ReviewListResponse(
            department=department,
            departments=departments,
            items=ReviewItemsBuilder(shown).build(),
            waiting_count=sum(1 for i in items if i.status == ReviewStatus.WAITING),
            rejected_count=sum(1 for i in items if i.status == ReviewStatus.REJECTED),
            done_request_count=sum(
                1 for r in requests if r.department == department and r.status == RequestStatus.DONE
            ),
        )
