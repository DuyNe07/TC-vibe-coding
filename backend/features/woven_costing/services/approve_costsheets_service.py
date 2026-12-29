"""UC-47 Duyệt nhiều costsheet một lần (2026-11-27, BR-102)."""

from typing import Any

from backend.core.base import BaseService
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.approval_business import ApprovalBusiness, failed_text
from backend.features.woven_costing.business.costsheet_business import CostsheetBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.list_dto import BulkApproveRequest, BulkApproveResponse
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class ApproveCostsheetsService(BaseService[BulkApproveRequest, BulkApproveResponse]):
    exclusive = (CostsheetRepository,)

    def __init__(self, repository: CostsheetRepository | None = None, mailer: Any = None) -> None:
        self.repository = repository or CostsheetRepository()
        self._mailer = mailer

    def execute(self, request: BulkApproveRequest) -> BulkApproveResponse:
        access, workflow, approval = AccessBusiness(), WorkflowBusiness(), ApprovalBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-21")
        who, name = access.username(user), access.display_name(user)
        approved: list[str] = []
        failed: list[str] = []
        decided: list[Costsheet] = []
        for costsheet_id in dict.fromkeys(request.ids):
            sheet = self.repository.get(costsheet_id)
            if sheet is None:
                failed.append(failed_text(costsheet_id, "Không tìm thấy costsheet."))
                continue
            try:  # BR-102: each costsheet is checked like UC-21; one refusal does not stop the others
                workflow.ensure_pending(sheet)
                access.ensure_approve(user, sheet)
                workflow.ensure_transition(sheet, CostsheetStatus.DA_DUYET)
                warned = None if request.warned_ids is None else sheet.id in request.warned_ids
                confirmation = approval.confirm_low_gp(sheet, warned, who, name, request.reason)  # BR-220
            except AppError as exc:
                failed.append(failed_text(sheet.label, exc.message))
                continue
            done = approval.approved_sheet(sheet, who, name, confirmation)
            done, closing = approval.close_on_approval(done, self.repository.list_all(), who, name)  # BR-170 b
            versions = self.repository.versions(done.costsheet_no)
            self.repository.save_many([done, *CostsheetBusiness().superseded(done, versions)])
            history = CostsheetHistoryRepository()
            comment = approval.confirmation_comment(confirmation) if confirmation else ""  # BR-221
            history.add(approval.approve_history(done, who, name, comment))
            if closing is not None:
                history.add(closing)
            approved.append(done.label)
            decided.append(done)
        self.logger.info("UC-47 %s approved %d costsheets, %d refused", who, len(approved), len(failed))
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        emails = EmailBusiness()  # BR-148 E-02, one e-mail per costsheet
        note, warning = outcome_texts(
            notify(self._mailer or self.mailer, emails.resolve, emails.costsheet_decided(done, True, name),
                   [done.sales_username], who, name)
            for done in decided
        )  # fmt: skip
        return BulkApproveResponse(
            approved=approved, failed=failed, message=approval.summary(len(approved), len(failed), "costsheet"),
            email_note=note, email_warning=warning,
        )  # fmt: skip
