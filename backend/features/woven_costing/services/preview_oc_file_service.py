"""UC-61 Kiểm tra file OC ngành, chưa lưu (extension 2026-12-02, BR-112, BR-114, BR-116, BR-118)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.department_builders import ReviewItemsBuilder, UnmatchedBuilder
from backend.features.woven_costing.builders.file_readers import OcFileReaderBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import OcFileRequest, OcFileResponse, SalesOptionDTO
from backend.features.woven_costing.models.department_review import DepartmentOcUpload
from backend.features.woven_costing.repositories.department_data import load_review_sources
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository


class PreviewOcFileService(BaseService[OcFileRequest, OcFileResponse]):
    def execute(self, request: OcFileRequest) -> OcFileResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-61")
        business = DepartmentReviewBusiness()
        department = request.department
        business.ensure_department(access.roles(user), department)
        reader = OcFileReaderBuilder(request.file)
        content = reader.build()
        business.ensure_oc_file(content, reader.has_oc_column)
        sources, norm_sets = load_review_sources(department)
        draft = DepartmentOcUpload(department=department, file_name=content.file_name, rows=content.rows)
        sources = business.prepare(sources.model_copy(update={"uploads": [draft, *sources.uploads]}), norm_sets)
        found = business.match_file(content, business.items(sources, department), sources,
                                    SalesRequestRepository().list_all(), department)  # fmt: skip
        users = business.sales_options(sources.sheets, sources.jobs)  # BR-118: no team SO
        self.logger.info("UC-61 %s %s: %s rows, %s matched, %s unmatched", department.value, content.file_name,
                         len(content.rows), len(found.matched), len(found.unmatched))  # fmt: skip
        return OcFileResponse(
            file_name=content.file_name,
            row_count=len(content.rows),
            skipped_count=content.skipped,
            matched=ReviewItemsBuilder(found.matched).build(),
            unmatched=UnmatchedBuilder(found.unmatched).build(),
            sales_users=[SalesOptionDTO(username=u, name=n) for u, n in users],
            message=(f"Đọc được {len(content.rows)} OC: ghép được {len(found.matched)} phiếu, "
                     f"{len(found.unmatched)} OC chưa có phiếu."),
        )  # fmt: skip
