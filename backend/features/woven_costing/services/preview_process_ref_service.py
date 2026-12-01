"""UC-52 Kiểm tra file quy trình ngành (chưa lưu) (extension 2026-11-30)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.file_readers import ProcessRefFileReaderBuilder
from backend.features.woven_costing.builders.process_ref_builders import ProcessRefSummaryBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.master_business import MasterBusiness
from backend.features.woven_costing.business.process_ref_business import ProcessRefBusiness
from backend.features.woven_costing.dto.process_ref_dto import ProcessRefImportRequest, ProcessRefImportResponse


class PreviewProcessRefService(BaseService[ProcessRefImportRequest, ProcessRefImportResponse]):
    def execute(self, request: ProcessRefImportRequest) -> ProcessRefImportResponse:
        AccessBusiness().ensure_use_case(self.current_user, "UC-52")
        MasterBusiness().ensure_file(request.file)
        content = ProcessRefFileReaderBuilder(request.file).build()
        business = ProcessRefBusiness()
        business.ensure_file(content)
        result = ProcessRefSummaryBuilder(content, business.unmapped([r.process for r in content.rows])).build()
        self.logger.info("UC-52 %s: %s rows, %s skipped, %s articles", content.file_name, result.row_count,
                         result.skipped_count, result.article_count)  # fmt: skip
        message = (
            f"Đọc được {result.row_count} dòng ({result.article_count} mã hàng, {result.oc_count} OC) từ "
            f"{len(result.sheets)} sheet; bỏ qua {result.skipped_count} dòng thiếu mã hàng hoặc quy trình."
        )
        return result.model_copy(update={"message": message})
