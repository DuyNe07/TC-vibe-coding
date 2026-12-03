"""UC-64 Danh sách yêu cầu Sales (extension 2026-12-02, BR-115)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.department_builders import SalesRequestsBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import RequestListRequest, RequestListResponse, SalesOptionDTO
from backend.features.woven_costing.repositories.department_data import live_costsheets, refresh_requests
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository


class ListSalesRequestsService(BaseService[RequestListRequest, RequestListResponse]):
    def execute(self, request: RequestListRequest) -> RequestListResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-64")
        business = DepartmentReviewBusiness()
        roles = access.roles(user)
        departments = business.departments(roles)
        department = request.department or (departments[0] if departments else None)
        if department is None:
            return RequestListResponse()
        business.ensure_department(roles, department)
        sheets = live_costsheets()
        jobs = DyeingJobRepository().list_all()
        rows = [r for r in refresh_requests(sheets, jobs, business.completion) if r.department == department]
        if request.status is not None:
            rows = [r for r in rows if r.status == request.status]
        if request.sales_username:
            rows = [r for r in rows if r.sales_username == request.sales_username]
        if request.date_from:
            rows = [r for r in rows if r.created_at.date() >= request.date_from]
        if request.date_to:
            rows = [r for r in rows if r.created_at.date() <= request.date_to]
        users = business.sales_options(sheets, jobs)  # BR-118: no team SO
        self.logger.info("UC-64 %s: %s requests", department.value, len(rows))
        return RequestListResponse(
            department=department,
            departments=departments,
            requests=SalesRequestsBuilder(rows).build(),
            sales_users=[SalesOptionDTO(username=u, name=n) for u, n in users],
        )
