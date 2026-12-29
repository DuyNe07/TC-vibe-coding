"""UC-49 Rút lại costsheet đang chờ duyệt (2026-11-30)."""

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.costsheet_response_builder import CostsheetResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, CostsheetResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.costsheet import CostsheetHistory
from backend.features.woven_costing.models.enums import CostsheetStatus, HistoryAction
from backend.features.woven_costing.repositories.costing_data import load_costsheet_view
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)


class RecallCostsheetService(BaseService[CostsheetActionRequest, CostsheetResponse]):
    exclusive = (CostsheetRepository,)

    def __init__(self, repository: CostsheetRepository | None = None) -> None:
        self.repository = repository or CostsheetRepository()

    def execute(self, request: CostsheetActionRequest) -> CostsheetResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-49")
        sheet = self.repository.get(request.costsheet_id)
        if sheet is None:
            raise CostsheetNotFoundError("Không tìm thấy costsheet.")
        ensure_unchanged(request.data_stamp, [sheet])
        workflow = WorkflowBusiness()
        workflow.ensure_recall(sheet, access.can_edit(user, sheet))
        reason = workflow.recall_reason(request.reason)
        sheet = self.repository.update(sheet.model_copy(update={"status": CostsheetStatus.NHAP}))
        CostsheetHistoryRepository().add(
            CostsheetHistory(
                costsheet_no=sheet.costsheet_no,
                version=sheet.version,
                action=HistoryAction.RECALL,
                by=access.username(user),
                by_name=access.display_name(user),
                comment=reason,
            )  # fmt: skip
        )
        self.logger.info("UC-49 %s recalled", sheet.label)
        view = load_costsheet_view(sheet)
        business = CostsheetBusiness()
        return CostsheetResponseBuilder(
            sheet,
            view,
            actions=business.allowed_actions(sheet, user, view.versions, view.fabric_source),
            editable=business.is_editable(sheet, user),
            message=f"Đã rút costsheet {sheet.costsheet_no} v{sheet.version} về Nháp.",
        ).build()
