"""UC-43 Gửi duyệt phiếu gia công nhuộm (the typed cells are saved first; 2026-11-25)."""

from typing import Any

from backend.core.base import BaseService, ensure_unchanged, stamp_of
from backend.core.exceptions import AppError
from backend.features.woven_costing.builders.dyeing_job_builders import DyeingJobResponseBuilder, apply_input
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.dyeing_job_business import DyeingJobBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.quote_pick_business import QuotePickBusiness
from backend.features.woven_costing.business.quote_request_business import QuoteRequestBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.dyeing_job_dto import DyeingJobActionRequest, DyeingJobResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError, CostsheetValidationError
from backend.features.woven_costing.models.access import SO_TEAM
from backend.features.woven_costing.models.enums import CostsheetStatus, DyePlant
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts, saved_address
from backend.features.woven_costing.repositories.quote_repository import QuoteRequestRepository


class SubmitDyeingJobService(BaseService[DyeingJobActionRequest, DyeingJobResponse]):
    exclusive = (DyeingJobRepository,)

    def __init__(self, repository: DyeingJobRepository | None = None, mailer: Any = None) -> None:
        self.repository = repository or DyeingJobRepository()
        self._mailer = mailer

    def execute(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-43")
        job = self.repository.get(request.job_id)
        if job is None:
            raise CostsheetNotFoundError("Không tìm thấy phiếu gia công.")
        ensure_unchanged(request.data_stamp, [job])
        access.ensure_owner(user, job)
        business = DyeingJobBusiness()
        business.ensure_editable(job)
        if request.input is not None:
            job = apply_input(job, request.input)
        business.check_lines(job.lines)
        job = self.repository.update(business.recalculate(job, load_costing_data("")))
        try:
            business.ensure_submittable(job)  # BR-98 (the typed cells stay saved)
            if job.dye_plant == DyePlant.TCDN:  # 2026-12-03 phase 2: BR-142 / BR-143 reasons, BR-144 open requests
                picks = QuotePickBusiness()
                errors = [f"Dòng {n}: {e}" for n, line in enumerate(job.lines, start=1)
                          for e in picks.job_reason_errors(line.quoted_items, line.tcdn_dyeing, line.item_quote)]  # fmt: skip
                errors += QuoteRequestBusiness().open_errors(QuoteRequestRepository().of_document(job.id), job.id)
                if errors:
                    raise CostsheetValidationError("Chưa gửi duyệt được:\n" + "\n".join(errors), details=errors)
        except AppError as refused:
            refused.data_stamp = stamp_of([job])
            raise
        WorkflowBusiness().ensure_transition(job, CostsheetStatus.CHO_DUYET)
        job = self.repository.update(job.model_copy(update={"status": CostsheetStatus.CHO_DUYET}))
        approver = "Phòng SO" if job.team == SO_TEAM else f"trưởng team {job.team}"  # BR-53
        self.logger.info("UC-43 dyeing job %s submitted", job.job_no)
        message = f"Đã gửi duyệt phiếu gia công {job.job_no}. Người duyệt: {approver} hoặc trưởng đơn vị."
        emails = EmailBusiness()  # BR-148 E-03
        team = job.team
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        outcome = notify(
            self._mailer or self.mailer,
            emails.resolve,
            emails.job_waiting(job, access.display_name(user), saved_address(access.username(user))),  # BR-192/193
            lambda book: emails.waiting_recipients(emails.job_approvers(book, team), book, access.username(user)),
            access.username(user),
            access.display_name(user),
            keep_actor=True,
        )  # BR-191: the submitter only when he asked for a copy
        note, warning = outcome_texts([outcome])
        response = DyeingJobResponseBuilder(job, business.allowed_actions(job, user), business.is_editable(job, user),
                                            message).build()  # fmt: skip
        return response.model_copy(update={"email_note": note, "email_warning": warning})
