"""UC-48 Duyệt nhiều phiếu gia công nhuộm một lần (2026-11-27, BR-102)."""

from typing import Any

from backend.core.base import BaseService
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.approval_business import ApprovalBusiness, failed_text
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.list_dto import BulkApproveRequest, BulkApproveResponse
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class ApproveDyeingJobsService(BaseService[BulkApproveRequest, BulkApproveResponse]):
    exclusive = (DyeingJobRepository,)

    def __init__(self, repository: DyeingJobRepository | None = None, mailer: Any = None) -> None:
        self.repository = repository or DyeingJobRepository()
        self._mailer = mailer

    def execute(self, request: BulkApproveRequest) -> BulkApproveResponse:
        access, workflow, approval = AccessBusiness(), WorkflowBusiness(), ApprovalBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-21")
        who, name = access.username(user), access.display_name(user)
        approved: list[str] = []
        failed: list[str] = []
        decided: list[DyeingJob] = []
        for job_id in dict.fromkeys(request.ids):
            job = self.repository.get(job_id)
            if job is None:
                failed.append(failed_text(job_id, "Không tìm thấy phiếu gia công."))
                continue
            try:  # BR-102 / BR-99: each order is checked like UC-43
                workflow.ensure_pending(job)
                access.ensure_approve(user, job)
                workflow.ensure_transition(job, CostsheetStatus.DA_DUYET)
                warned = None if request.warned_ids is None else job.id in request.warned_ids
                confirmation = approval.confirm_low_gp(job, warned, who, name, request.reason)  # BR-220, BR-221
            except AppError as exc:
                failed.append(failed_text(job.job_no, exc.message))
                continue
            done = self.repository.update(approval.approved_job(job, who, name, confirmation))
            approved.append(job.job_no)
            decided.append(done)
        self.logger.info("UC-48 %s approved %d dyeing jobs, %d refused", who, len(approved), len(failed))
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        emails = EmailBusiness()  # BR-148 E-04, one e-mail per order
        note, warning = outcome_texts(
            notify(self._mailer or self.mailer, emails.resolve, emails.job_decided(done, True, name),
                   [done.sales_username], who, name)
            for done in decided
        )  # fmt: skip
        return BulkApproveResponse(
            approved=approved, failed=failed, message=approval.summary(len(approved), len(failed), "phiếu gia công"),
            email_note=note, email_warning=warning,
        )  # fmt: skip
