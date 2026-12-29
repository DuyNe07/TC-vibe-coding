"""UC-21 Duyệt costsheet."""

from typing import Any

from backend.core.base import BaseService, ensure_unchanged
from backend.core.exceptions import AppError
from backend.features.woven_costing.builders.costsheet_response_builder import CostsheetResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.approval_business import ApprovalBusiness, failed_text
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.costsheet_dto import CostsheetActionRequest, CostsheetResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError, CostsheetValidationError
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.repositories.costing_data import load_costsheet_view
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class ApproveCostsheetService(BaseService[CostsheetActionRequest, CostsheetResponse]):
    exclusive = (CostsheetRepository,)

    def __init__(self, repository: CostsheetRepository | None = None, mailer: Any = None) -> None:
        self.repository = repository or CostsheetRepository()
        self._mailer = mailer

    def execute(self, request: CostsheetActionRequest) -> CostsheetResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-21")
        sheet = self.repository.get(request.costsheet_id)
        if sheet is None:
            raise CostsheetNotFoundError("Không tìm thấy costsheet.")
        ensure_unchanged(request.data_stamp, [sheet])
        workflow = WorkflowBusiness()
        workflow.ensure_pending(sheet)
        access.ensure_approve(user, sheet)
        workflow.ensure_transition(sheet, CostsheetStatus.DA_DUYET)
        who, name = access.username(user), access.display_name(user)
        approval = ApprovalBusiness()  # 2026-11-27: shared with UC-47 (approving many)
        try:
            confirmation = approval.confirm_low_gp(sheet, request.gp_warned, who, name, request.reason)  # BR-220
        except AppError as exc:
            raise CostsheetValidationError(failed_text(sheet.label, exc.message)) from exc
        sheet = approval.approved_sheet(sheet, who, name, confirmation)
        approved = sheet
        sheet, closing = approval.close_on_approval(sheet, self.repository.list_all(), who, name)  # BR-170 b
        business = CostsheetBusiness()
        self.repository.save_many([sheet, *business.superseded(sheet, self.repository.versions(sheet.costsheet_no))])
        history = CostsheetHistoryRepository()
        comment = approval.confirmation_comment(confirmation) if confirmation else request.reason or ""  # BR-221
        history.add(approval.approve_history(approved, who, name, comment))
        if closing is not None:
            history.add(closing)
        self.logger.info("UC-21 %s approved by %s (closed=%s)", sheet.label, who, closing is not None)
        emails = EmailBusiness()  # BR-148 E-02
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        outcome = notify(self._mailer or self.mailer, emails.resolve, emails.costsheet_decided(sheet, True, name),
                         [sheet.sales_username], who, name)  # fmt: skip
        note, warning = outcome_texts([outcome])
        view = load_costsheet_view(sheet)
        response = CostsheetResponseBuilder(
            sheet,
            view,
            actions=business.allowed_actions(sheet, user, view.versions, view.fabric_source),
            message=approval.approved_message(sheet),
        ).build()
        return response.model_copy(update={"email_note": note, "email_warning": warning})
