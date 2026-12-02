"""UC-53 (Màn hình 5, extension 2026-11-30): the saved process reference files, latest (in use) first."""

from backend.core.base import BaseService, EmptyRequest
from backend.features.woven_costing.dto.process_ref_dto import ProcessRefUploadDTO, ProcessRefUploadsResponse
from backend.features.woven_costing.repositories.process_ref_repository import ProcessRefUploadRepository


class ListProcessRefUploadsService(BaseService[EmptyRequest, ProcessRefUploadsResponse]):
    def __init__(self, uploads: ProcessRefUploadRepository | None = None) -> None:
        self.uploads = uploads or ProcessRefUploadRepository()

    def execute(self, request: EmptyRequest) -> ProcessRefUploadsResponse:
        return ProcessRefUploadsResponse(
            uploads=[
                ProcessRefUploadDTO(
                    file_name=u.file_name,
                    uploaded_by=u.uploaded_by,
                    uploaded_at=u.created_at,
                    row_count=u.row_count,
                    skipped_count=u.skipped_count,
                    article_count=u.article_count,
                )
                for u in self.uploads.latest_first()
            ]
        )
