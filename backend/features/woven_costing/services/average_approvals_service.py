"""UC-109 Số trung bình của nhóm phiếu đang tick (2026-12-24, BR-219)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.task_row_builder import ApprovalItemBuilder
from backend.features.woven_costing.business.approval_table_business import ApprovalTableBusiness
from backend.features.woven_costing.dto.list_dto import AverageApprovalsRequest, AverageApprovalsResponse


class AverageApprovalsService(BaseService[AverageApprovalsRequest, AverageApprovalsResponse]):
    def execute(self, request: AverageApprovalsRequest) -> AverageApprovalsResponse:
        business = ApprovalTableBusiness()
        average = business.average([ApprovalItemBuilder(r).build() for r in request.rows])
        return AverageApprovalsResponse(average=average, left_out_text=business.left_out_text(average))
