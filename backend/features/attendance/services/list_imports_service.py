"""UC-03: history of the uploaded files."""

from backend.core.base import BaseService, EmptyRequest
from backend.features.attendance.constants import KIND_LABELS
from backend.features.attendance.dto.import_dto import ImportHistoryDTO, ImportHistoryResponse
from backend.features.attendance.repositories.import_batch_repository import ImportBatchRepository


class ListImportsService(BaseService[EmptyRequest, ImportHistoryResponse]):
    def __init__(self, batches: ImportBatchRepository | None = None) -> None:
        self.batches = batches or ImportBatchRepository()

    def execute(self, request: EmptyRequest) -> ImportHistoryResponse:
        batches = self.batches.newest_first()
        self.logger.info("%s uploads listed", len(batches))
        return ImportHistoryResponse(
            items=[
                ImportHistoryDTO(
                    uploaded_at=b.created_at, kind=KIND_LABELS[b.kind],
                    **b.model_dump(exclude={"id", "created_at", "updated_at", "kind"}),
                )
                for b in batches
            ]
        )  # fmt: skip
