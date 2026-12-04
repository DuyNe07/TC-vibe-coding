"""UC-62 bảng các lần tải file OC của một ngành, and the match of one saved upload (Screen 9, "Từ file OC")."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.department_builders import (
    OcUploadsBuilder,
)
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import (
    OcUploadRequest,
    OcUploadsResponse,
)
from backend.features.woven_costing.repositories.department_repository import (
    DepartmentOcUploadRepository,
)


class ListOcUploadsService(BaseService[OcUploadRequest, OcUploadsResponse]):
    def execute(self, request: OcUploadRequest) -> OcUploadsResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-62")
        DepartmentReviewBusiness().ensure_department(access.roles(user), request.department)
        uploads = DepartmentOcUploadRepository().of_department(request.department)
        return OcUploadsResponse(uploads=OcUploadsBuilder(uploads).build())
