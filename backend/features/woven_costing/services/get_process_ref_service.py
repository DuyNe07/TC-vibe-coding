"""UC-54 Xem Process reference của mã hàng (extension 2026-11-30, BR-107)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.process_ref_business import NO_REFERENCE, ProcessRefBusiness
from backend.features.woven_costing.dto.process_ref_dto import ProcessRefDTO, ProcessRefRequest, ProcessRefResponse
from backend.features.woven_costing.repositories.process_ref_repository import (
    ProcessRefRowRepository,
    ProcessRefUploadRepository,
)


class GetProcessRefService(BaseService[ProcessRefRequest, ProcessRefResponse]):
    def __init__(
        self, uploads: ProcessRefUploadRepository | None = None, rows: ProcessRefRowRepository | None = None
    ) -> None:
        self.uploads = uploads or ProcessRefUploadRepository()
        self.rows = rows or ProcessRefRowRepository()

    def execute(self, request: ProcessRefRequest) -> ProcessRefResponse:
        current = self.uploads.current()  # BR-107: the latest upload is the one in use
        rows = self.rows.of_upload(current.id) if current is not None else []
        found = ProcessRefBusiness().find(rows, request.code, request.oc_no, request.by_prefix)
        self.logger.info("UC-54 %s (OC %s): %s processes", request.code, request.oc_no or "-", len(found))
        return ProcessRefResponse(
            references=[ProcessRefDTO(**r.model_dump()) for r in found], message="" if found else NO_REFERENCE
        )
