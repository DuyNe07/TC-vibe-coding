"""UC-99 Xem so sánh với file Excel của phiếu gia công (extension 2026-12-08, BR-168)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.dyeing_job_import_builders import DyeingJobImportViewBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.dto.dyeing_job_import_dto import (
    DyeingJobImportRequest,
    DyeingJobImportViewResponse,
)
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.dyeing_job_import_repository import DyeingJobImportRepository
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository


class GetDyeingJobImportService(BaseService[DyeingJobImportRequest, DyeingJobImportViewResponse]):
    def execute(self, request: DyeingJobImportRequest) -> DyeingJobImportViewResponse:
        job = DyeingJobRepository().get(request.job_id)
        if job is None:
            raise CostsheetNotFoundError("Không tìm thấy phiếu gia công.")
        AccessBusiness().ensure_view(self.current_user, job)
        return DyeingJobImportViewBuilder(DyeingJobImportRepository().of_job(job.id)).build()
