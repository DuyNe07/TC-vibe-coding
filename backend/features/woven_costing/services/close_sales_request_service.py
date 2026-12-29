"""UC-64 "Đóng yêu cầu": the department closes a request itself (BR-115, e.g. the OC was cancelled)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import CloseRequestRequest, ReviewActionResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.enums import RequestStatus
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository


class CloseSalesRequestService(BaseService[CloseRequestRequest, ReviewActionResponse]):
    exclusive = (SalesRequestRepository,)

    def execute(self, request: CloseRequestRequest) -> ReviewActionResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-64")
        repository = SalesRequestRepository()
        found = repository.get(request.request_id)
        if found is None:
            raise CostsheetNotFoundError("Không tìm thấy yêu cầu.")
        DepartmentReviewBusiness().ensure_department(access.roles(user), found.department)
        repository.update(found.model_copy(update={"status": RequestStatus.CLOSED}))
        self.logger.info("UC-64 request %s closed", found.request_no)
        return ReviewActionResponse(message=f"Đã đóng yêu cầu {found.request_no}.")
