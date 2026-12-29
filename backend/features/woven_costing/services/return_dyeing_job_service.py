"""UC-43 Trả lại phiếu gia công nhuộm (lý do bắt buộc; 2026-11-25)."""

from typing import Any

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.dyeing_job_builders import DyeingJobResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.dyeing_job_business import DyeingJobBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.dyeing_job_dto import DyeingJobActionRequest, DyeingJobResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class ReturnDyeingJobService(BaseService[DyeingJobActionRequest, DyeingJobResponse]):
    exclusive = (DyeingJobRepository,)

    def __init__(self, repository: DyeingJobRepository | None = None, mailer: Any = None) -> None:
        self.repository = repository or DyeingJobRepository()
        self._mailer = mailer

    def execute(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-22")
        job = self.repository.get(request.job_id)
        if job is None:
            raise CostsheetNotFoundError("Không tìm thấy phiếu gia công.")
        ensure_unchanged(request.data_stamp, [job])
        workflow = WorkflowBusiness()
        workflow.ensure_pending(job)
        access.ensure_approve(user, job)
        reason = request.reason.strip()
        workflow.ensure_return_reason(reason)
        workflow.ensure_transition(job, CostsheetStatus.TRA_LAI)
        job = self.repository.update(
            job.model_copy(update={"status": CostsheetStatus.TRA_LAI, "return_reason": reason})
        )
        business = DyeingJobBusiness()
        self.logger.info("UC-43 dyeing job %s returned", job.job_no)
        emails = EmailBusiness()  # BR-148 E-04 with the reason
        name = access.display_name(user)
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        outcome = notify(self._mailer or self.mailer, emails.resolve, emails.job_decided(job, False, name, reason),
                         [job.sales_username], access.username(user), name)  # fmt: skip
        note, warning = outcome_texts([outcome])
        response = DyeingJobResponseBuilder(job, business.allowed_actions(job, user), business.is_editable(job, user),
                                            f"Đã trả lại phiếu gia công {job.job_no}.").build()  # fmt: skip
        return response.model_copy(update={"email_note": note, "email_warning": warning})
