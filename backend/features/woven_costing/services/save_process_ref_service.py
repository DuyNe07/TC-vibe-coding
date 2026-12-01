"""UC-53 Lưu file quy trình ngành (extension 2026-11-30): the new upload becomes the one in use, older ones are kept."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.file_readers import ProcessRefFileReaderBuilder
from backend.features.woven_costing.builders.process_ref_builders import ProcessRefSummaryBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.master_business import MasterBusiness
from backend.features.woven_costing.business.process_ref_business import ProcessRefBusiness
from backend.features.woven_costing.dto.process_ref_dto import ProcessRefImportRequest, ProcessRefImportResponse
from backend.features.woven_costing.models.process_reference import ProcessRefRow, ProcessRefUpload
from backend.features.woven_costing.repositories.process_ref_repository import (
    ProcessRefRowRepository,
    ProcessRefUploadRepository,
)


class SaveProcessRefService(BaseService[ProcessRefImportRequest, ProcessRefImportResponse]):
    def __init__(
        self, uploads: ProcessRefUploadRepository | None = None, rows: ProcessRefRowRepository | None = None
    ) -> None:
        self.uploads = uploads or ProcessRefUploadRepository()
        self.rows = rows or ProcessRefRowRepository()

    def execute(self, request: ProcessRefImportRequest) -> ProcessRefImportResponse:
        access = AccessBusiness()
        access.ensure_use_case(self.current_user, "UC-53")
        MasterBusiness().ensure_file(request.file)
        content = ProcessRefFileReaderBuilder(request.file).build()
        business = ProcessRefBusiness()
        business.ensure_file(content)
        result = ProcessRefSummaryBuilder(content, business.unmapped([r.process for r in content.rows])).build()
        upload = self.uploads.add(
            ProcessRefUpload(
                file_name=content.file_name,
                uploaded_by=access.display_name(self.current_user),
                row_count=result.row_count,
                skipped_count=result.skipped_count,
                article_count=result.article_count,
                oc_count=result.oc_count,
            )
        )
        self.rows.save_many(ProcessRefRow(upload_id=upload.id, **r.model_dump()) for r in content.rows)
        self.logger.info("UC-53 saved %s: %s rows, %s articles", content.file_name, result.row_count,
                         result.article_count)  # fmt: skip
        message = f"Đã lưu quy trình ngành: {result.row_count} dòng, {result.article_count} mã hàng."
        return result.model_copy(update={"message": message})
