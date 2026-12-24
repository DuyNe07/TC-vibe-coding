"""UC-109 Lọc bảng chờ duyệt (2026-12-24, BR-218)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.task_row_builder import ApprovalItemBuilder
from backend.features.woven_costing.business.approval_table_business import ApprovalTableBusiness
from backend.features.woven_costing.dto.list_dto import FilterApprovalsRequest, FilterApprovalsResponse


class FilterApprovalsService(BaseService[FilterApprovalsRequest, FilterApprovalsResponse]):
    """Works on the rows the user already received from UC-30: nothing is read again."""

    def execute(self, request: FilterApprovalsRequest) -> FilterApprovalsResponse:
        business = ApprovalTableBusiness()
        rows = [r for r in request.rows if business.matches(ApprovalItemBuilder(r).build(), request.wanted)]
        return FilterApprovalsResponse(rows=rows)
