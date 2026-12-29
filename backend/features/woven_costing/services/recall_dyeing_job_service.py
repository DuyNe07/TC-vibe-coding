"""UC-50 Rút lại phiếu gia công nhuộm đang chờ duyệt (2026-11-30)."""

from backend.core.base import BaseService, ensure_unchanged
from backend.features.woven_costing.builders.dyeing_job_builders import DyeingJobResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.dyeing_job_business import DyeingJobBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.dyeing_job_dto import DyeingJobActionRequest, DyeingJobResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.enums import CostsheetStatus
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository


class RecallDyeingJobService(BaseService[DyeingJobActionRequest, DyeingJobResponse]):
    exclusive = (DyeingJobRepository,)

    def __init__(self, repository: DyeingJobRepository | None = None) -> None:
        self.repository = repository or DyeingJobRepository()

    def execute(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-50")
        job = self.repository.get(request.job_id)
        if job is None:
            raise CostsheetNotFoundError("Không tìm thấy phiếu gia công.")
        ensure_unchanged(request.data_stamp, [job])
        WorkflowBusiness().ensure_recall(job, access.can_edit(user, job))
        job = self.repository.update(job.model_copy(update={"status": CostsheetStatus.NHAP}))
        business = DyeingJobBusiness()
        self.logger.info("UC-50 dyeing job %s recalled", job.job_no)
        return DyeingJobResponseBuilder(job, business.allowed_actions(job, user), business.is_editable(job, user),
                                        f"Đã rút phiếu gia công {job.job_no} về Nháp.").build()  # fmt: skip
