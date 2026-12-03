"""UC-62 the match of one saved OC upload (Screen 9, "Từ file OC")."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.department_builders import (
    ReviewItemsBuilder,
    UnmatchedBuilder,
)
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import (
    OcFileResponse,
    OcUploadRequest,
    SalesOptionDTO,
)
from backend.features.woven_costing.models.department_review import OcFileContent
from backend.features.woven_costing.repositories.department_data import load_review_sources
from backend.features.woven_costing.repositories.department_repository import (
    DepartmentOcUploadRepository,
    SalesRequestRepository,
)


class GetOcUploadService(BaseService[OcUploadRequest, OcFileResponse]):
    """The matched / unmatched rows of a saved upload as they are now (statuses refreshed)."""

    def execute(self, request: OcUploadRequest) -> OcFileResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-62")
        business = DepartmentReviewBusiness()
        department = request.department
        business.ensure_department(access.roles(user), department)
        uploads = DepartmentOcUploadRepository().of_department(department)
        upload = next((u for u in uploads if u.id == request.upload_id), None) if request.upload_id else None
        upload = upload or (uploads[0] if uploads else None)
        if upload is None:
            return OcFileResponse()
        sources, norm_sets = load_review_sources(department)
        sources = business.prepare(sources, norm_sets)
        content = OcFileContent(file_name=upload.file_name, rows=upload.rows)
        found = business.match_file(content, business.items(sources, department), sources,
                                    SalesRequestRepository().list_all(), department)  # fmt: skip
        users = business.sales_options(sources.sheets, sources.jobs)  # BR-118: no team SO
        return OcFileResponse(
            upload_id=upload.id,
            file_name=upload.file_name,
            row_count=upload.row_count,
            matched=ReviewItemsBuilder(found.matched).build(),
            unmatched=UnmatchedBuilder(found.unmatched).build(),
            sales_users=[SalesOptionDTO(username=u, name=n) for u, n in users],
        )
