"""UC-88 Danh sách yêu cầu báo giá cho ngành (Screen 15) / UC-89 Sales theo dõi yêu cầu của mình hoặc của 1 phiếu
(phase 2, 2026-12-03, BR-144, BR-145)."""

from collections import Counter

from backend.core.base import BaseService
from backend.features.woven_costing.builders.quote_builders import request_dto
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.dto.quote_dto import QuoteRequestListRequest, QuoteRequestListResponse
from backend.features.woven_costing.models.access import QUOTE_STAFF, USE_CASE_ROLES
from backend.features.woven_costing.repositories.quote_repository import QuoteRequestRepository


class ListQuoteRequestsService(BaseService[QuoteRequestListRequest, QuoteRequestListResponse]):
    def execute(self, request: QuoteRequestListRequest) -> QuoteRequestListResponse:
        access = AccessBusiness()
        user = self.current_user
        business = QuoteRequestBusiness()
        roles = access.roles(user)
        staff = access.has_any(user, QUOTE_STAFF)
        access.ensure_use_case(user, "UC-88" if staff else "UC-89")
        rows = QuoteRequestRepository().list_all()
        if request.doc_id:
            rows = [r for r in rows if r.doc_id == request.doc_id]
        elif staff:
            rows = [r for r in rows if business.visible(roles, r)]
        else:
            rows = [r for r in rows if r.created_by == access.username(user)]
        counts = Counter(r.status.value for r in rows)
        rows = [r for r in rows
                if (request.status is None or r.status == request.status)
                and (request.kind is None or r.kind == request.kind)
                and (not request.sales or request.sales.casefold() in f"{r.created_by} {r.created_by_name}".casefold())]  # fmt: skip
        rows.sort(key=lambda r: r.created_at, reverse=True)
        return QuoteRequestListResponse(rows=[request_dto(r) for r in rows], counts=dict(counts),
                                        can_answer=access.has_any(user, USE_CASE_ROLES["UC-88"]))  # fmt: skip
