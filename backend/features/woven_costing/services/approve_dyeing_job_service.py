"""UC-43 Duyệt phiếu gia công nhuộm (cả phiếu 1 lần; 2026-11-25)."""

from typing import Any

from backend.core.base import BaseService, ensure_unchanged
from backend.core.exceptions import AppError
from backend.features.woven_costing.builders.dyeing_job_builders import DyeingJobResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.approval_business import ApprovalBusiness, failed_text
from backend.features.woven_costing.business.dyeing_job_business import DyeingJobBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.dyeing_job_dto import DyeingJobActionRequest, DyeingJobResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError, CostsheetValidationError
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class ApproveDyeingJobService(BaseService[DyeingJobActionRequest, DyeingJobResponse]):
    exclusive = (DyeingJobRepository,)

    def __init__(self, repository: DyeingJobRepository | None = None, mailer: Any = None) -> None:
        self.repository = repository or DyeingJobRepository()
        self._mailer = mailer

    def execute(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-21")
        job = self.repository.get(request.job_id)
        if job is None:
            raise CostsheetNotFoundError("Không tìm thấy phiếu gia công.")
        ensure_unchanged(request.data_stamp, [job])
        workflow = WorkflowBusiness()
        workflow.ensure_pending(job)
        access.ensure_approve(user, job)
        workflow.ensure_transition(job, CostsheetStatus.DA_DUYET)
        approval, who, name = ApprovalBusiness(), access.username(user), access.display_name(user)  # = UC-48
        try:
            confirmation = approval.confirm_low_gp(job, request.gp_warned, who, name, request.reason)  # BR-220, BR-221
        except AppError as exc:
            raise CostsheetValidationError(failed_text(job.label, exc.message)) from exc
        approved = approval.approved_job(job, who, name, confirmation)
        job = self.repository.update(approved)
        business = DyeingJobBusiness()
        self.logger.info("UC-43 dyeing job %s approved", job.job_no)
        emails = EmailBusiness()  # BR-148 E-04
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        outcome = notify(self._mailer or self.mailer, emails.resolve, emails.job_decided(job, True, name),
                         [job.sales_username], who, name)  # fmt: skip
        note, warning = outcome_texts([outcome])
        response = DyeingJobResponseBuilder(job, business.allowed_actions(job, user), business.is_editable(job, user),
                                            f"Đã duyệt phiếu gia công {job.job_no}.").build()  # fmt: skip
        return response.model_copy(update={"email_note": note, "email_warning": warning})
