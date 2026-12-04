"""UC-59 Tìm phiếu theo Số OC (extension 2026-12-02, BR-114, BR-115, BR-118)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.department_builders import ReviewItemsBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.dto.department_dto import OcSearchRequest, OcSearchResponse
from backend.features.woven_costing.repositories.department_data import load_review_sources
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository


class SearchOcService(BaseService[OcSearchRequest, OcSearchResponse]):
    def execute(self, request: OcSearchRequest) -> OcSearchResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-59")
        business = DepartmentReviewBusiness()
        department = request.department
        business.ensure_department(access.roles(user), department)
        sources, norm_sets = load_review_sources(department)
        sources = business.prepare(sources, norm_sets)
        oc = request.oc_no.strip()
        found = business.match_items([oc], business.items(sources, department)).get("".join(oc.upper().split()), [])
        self.logger.info("UC-59 %s OC %s: %s documents", department.value, oc, len(found))
        if found:
            return OcSearchResponse(items=ReviewItemsBuilder(found).build(), message=f"Tìm thấy {len(found)} phiếu.")
        reason, username, name = business.unmatched_reason(oc, sources.sheets, sources.jobs)
        waiting = business.open_request(SalesRequestRepository().list_all(), department, oc)
        if waiting is not None:
            reason += f". OC đã có yêu cầu đang chờ Sales ({waiting.request_no})"
        return OcSearchResponse(message=f"{reason}.", sales_username=username, sales_name=name,
                                can_request=waiting is None)  # fmt: skip
