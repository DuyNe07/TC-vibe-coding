"""UC-46 Xuất bảng giá gia công nhuộm ra Excel (F-09, 2026-11-25)."""

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.dyeing_job_builders import DyeingJobExcelBuilder
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.dyeing_job_dto import GetDyeingJobRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class ExportDyeingJobService(BaseService[GetDyeingJobRequest, FileDownloadDTO]):
    def __init__(self, repository: DyeingJobRepository | None = None) -> None:
        self.repository = repository or DyeingJobRepository()

    def execute(self, request: GetDyeingJobRequest) -> FileDownloadDTO:
        job = self.repository.get(request.job_id)
        if job is None:
            raise CostsheetNotFoundError("Không tìm thấy phiếu gia công.")
        AccessBusiness().ensure_view(self.current_user, job)
        self.logger.info("UC-46 dyeing job %s exported", job.job_no)
        return self._in_my_language(DyeingJobExcelBuilder(job).build())

    def _in_my_language(self, file: FileDownloadDTO) -> FileDownloadDTO:
        """BR-179: the file in the language of the person who clicked (Tiếng Việt: unchanged)."""
        user = self.current_user
        language = UserLanguageRepository().language_of(user.username if user else None)
        translation = TranslationBusiness(language)
        return localize_workbook(file, translation.text) if translation.english else file
