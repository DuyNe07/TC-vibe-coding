"""UC-69 Kiểm tra file costsheet Excel (chưa lưu) (extension 2026-12-02, BR-127..BR-131)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.costsheet_excel_reader import CostsheetExcelReaderBuilder
from backend.features.woven_costing.builders.costsheet_import_builders import (
    CostsheetImportResponseBuilder,
    SheetChoiceResponseBuilder,
)
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_import_business import CostsheetImportBusiness
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.dto.costsheet_import_dto import CostsheetFileRequest, CostsheetImportResponse
from backend.features.woven_costing.models.costsheet_import import HeaderChoice
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.department_data import reference_rows
from backend.features.woven_costing.repositories.master_repository import CustomerRepository


class PreviewCostsheetImportService(BaseService[CostsheetFileRequest, CostsheetImportResponse]):
    def __init__(self, today: date | None = None) -> None:
        self.today = today or date.today()

    def execute(self, request: CostsheetFileRequest) -> CostsheetImportResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-69")
        team = access.ensure_team(user)
        business = CostsheetImportBusiness(draft=request.as_draft)
        grid = CostsheetExcelReaderBuilder(request.file, request.sheet_name).build()
        choice = business.sheet_choice(grid)
        if choice:
            self.logger.info(
                "UC-69 %s: %s costing sheets, sales choose", request.file.filename, len(grid.sheet_options)
            )
            return SheetChoiceResponseBuilder(grid, request.price_type, choice).build()
        imported, errors = business.read(grid)
        # BR-185 (2026-12-10): the price type follows the F&I cell of the file until sales choose another one
        price_type = business.file_price_type(imported) if request.auto_price_type else request.price_type
        data = load_costing_data(FabricBusiness().clean_code(imported.header.tcfno)[0])
        customers = [c.name for c in CustomerRepository().list_all() if c.active]
        outcome = business.prepare(imported, data, customers, reference_rows(),
                                   (access.username(user), access.display_name(user), team),
                                   price_type, self.today, request.customer_name,
                                   HeaderChoice(**request.choice.model_dump()))  # fmt: skip
        outcome = outcome.model_copy(update={"errors": list(dict.fromkeys(errors + outcome.errors))})
        if outcome.errors:
            outcome = outcome.model_copy(update={"sheet": None, "compare": [], "anomalies": []})
        self.logger.info("UC-69 %s (%s): %s errors, %s anomalies", request.file.filename, imported.template.value,
                         len(outcome.errors), len(outcome.anomalies))  # fmt: skip
        if outcome.errors:
            message = f"File có {len(outcome.errors)} lỗi, chưa tạo được phiếu. Sửa file rồi tải lại."
        elif outcome.needs:  # BR-242 (2026-12-30)
            message = f"File chưa ghi {business.needs_text(outcome.needs)}. Chọn ở trên rồi bấm Kiểm tra file."
        elif outcome.adjustments:
            message = (f"Tạo được phiếu nháp. Có {len(outcome.adjustments)} mục cần điều chỉnh trên phiếu trước khi "
                       "gửi duyệt.")  # fmt: skip
        elif outcome.sheet is not None and not outcome.sheet.customer_name:  # BR-161
            message = 'File đọc được. Chọn khách hàng rồi bấm "Tạo phiếu nháp".'
        else:
            message = f'File đọc được, {len(outcome.anomalies)} điểm bất thường. Bấm "Tạo phiếu nháp" để tạo phiếu.'
        return CostsheetImportResponseBuilder(request.file.filename, outcome, price_type, message,
                                              grid=grid).build()  # fmt: skip
