"""F-10 file content -> UC-52 / UC-53 answer (extension 2026-11-30)."""

from backend.core.base import BaseBuilder
from backend.features.woven_costing.dto.process_ref_dto import ProcessRefImportResponse, ProcessRefRowDTO
from backend.features.woven_costing.models.process_reference import ProcessRefFileContent

PREVIEW_ROWS = 20


class ProcessRefSummaryBuilder(BaseBuilder[ProcessRefImportResponse]):
    """Counts (rows, skipped, articles, OCs), the plant stage names not mapped (BR-108) and the first 20 rows."""

    def __init__(self, content: ProcessRefFileContent, unmapped: list[str], message: str = "") -> None:
        self.content = content
        self.unmapped = unmapped
        self.message = message

    def build(self) -> ProcessRefImportResponse:
        rows = self.content.rows
        return ProcessRefImportResponse(
            sheets=self.content.sheets,
            row_count=len(rows),
            skipped_count=self.content.skipped,
            article_count=len({"".join(r.article.upper().split()) for r in rows}),
            oc_count=len({r.oc_no.strip().upper() for r in rows if r.oc_no.strip()}),
            unmapped=self.unmapped,
            rows=[ProcessRefRowDTO(**r.model_dump()) for r in rows[:PREVIEW_ROWS]],
            message=self.message,
        )
