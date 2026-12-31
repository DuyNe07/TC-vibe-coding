"""UC-103 Kiểm tra nhiều file costsheet Excel (chưa lưu) (extension 2026-12-10, BR-183..BR-186).

Every file is checked alone exactly like UC-69 (BR-127..BR-131, BR-160, BR-161), with the price type of its F&I cell
(BR-185); a file that cannot be read gets an error row and the other files go on."""

from datetime import date

from backend.core.base import BaseService, UploadedFileDTO
from backend.core.exceptions import AppError
from backend.features.woven_costing.builders.costsheet_batch_builders import BatchRowBuilder, FailedFileResponseBuilder
from backend.features.woven_costing.builders.costsheet_excel_reader import CostsheetExcelReaderBuilder
from backend.features.woven_costing.builders.costsheet_import_builders import (
    CostsheetImportResponseBuilder,
    SheetChoiceResponseBuilder,
)
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_batch_business import CostsheetBatchBusiness
from backend.features.woven_costing.business.costsheet_import_business import CostsheetImportBusiness
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.dto.costsheet_import_dto import (
    CostsheetBatchCheckResponse,
    CostsheetFilesRequest,
    CostsheetImportResponse,
    HeaderChoiceDTO,
)
from backend.features.woven_costing.models.costsheet_import import HeaderChoice
from backend.features.woven_costing.models.enums import BatchFileStatus, CostsheetStatus, PriceType
from backend.features.woven_costing.models.process_reference import ProcessRefRow
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.costsheet_import_repository import CostsheetImportRepository
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.department_data import reference_rows
from backend.features.woven_costing.repositories.master_repository import CustomerRepository

FAILED = (BatchFileStatus.ERROR, BatchFileStatus.REFUSED)


class CheckCostsheetFilesService(BaseService[CostsheetFilesRequest, CostsheetBatchCheckResponse]):
    def __init__(self, today: date | None = None) -> None:
        self.today = today or date.today()

    def execute(self, request: CostsheetFilesRequest) -> CostsheetBatchCheckResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-103")
        team = access.ensure_team(user)
        batch = CostsheetBatchBusiness()
        batch.ensure_count(len(request.files))  # BR-183
        customers = [c.name for c in CustomerRepository().list_all() if c.active]
        rows_ref = reference_rows()
        sales = (access.username(user), access.display_name(user), team)
        sheets = request.sheet_names + [""] * (len(request.files) - len(request.sheet_names))
        choices = request.choices + [HeaderChoiceDTO()] * (len(request.files) - len(request.choices))
        results = [self._check(f, s, customers, rows_ref, sales, c, request.as_draft)
                   for f, s, c in zip(request.files, sheets, choices, strict=False)]  # fmt: skip
        notes = batch.notes([f.filename for f in request.files], self._earlier())  # BR-186
        rows = []
        for number, (result, note) in enumerate(zip(results, notes, strict=True), 1):
            status = batch.status(result.errors, result.sheet_options, result.sheet_name, result.customer_name)
            if request.as_draft:
                status = batch.draft_status(status, len(result.needs), len(result.adjustments))
            error = batch.error_text(result.errors) if status in FAILED else ""
            rows.append(BatchRowBuilder(number, result, status, error, note,
                                        batch.ticked_by_default(status, note)).build())  # fmt: skip
        ready = sum(1 for r in rows if r.status == BatchFileStatus.READY)
        failed = sum(1 for r in rows if r.status in FAILED)
        self.logger.info("UC-103 %s files: %s ready, %s errors", len(rows), ready, failed)
        adjust = sum(1 for r in rows if r.status == BatchFileStatus.TO_ADJUST)
        message = (f"Đã kiểm tra {len(rows)} file: {ready} sẵn sàng, {len(rows) - ready - failed} cần chọn, "
                   f"{failed} lỗi.")  # fmt: skip
        if request.as_draft:  # BR-244
            message = (f"Đã kiểm tra {len(rows)} file: {ready} sẵn sàng, {adjust} cần điều chỉnh, "
                       f"{len(rows) - ready - failed - adjust} cần chọn, {failed} không tạo được.")  # fmt: skip
        return CostsheetBatchCheckResponse(rows=rows, message=message)

    def _check(self, file: UploadedFileDTO, sheet_name: str, customers: list[str], rows_ref: list[ProcessRefRow],
               sales: tuple[str, str, str], header: HeaderChoiceDTO,
               draft: bool) -> CostsheetImportResponse:  # fmt: skip
        """UC-69 for one file, the price type from its F&I cell (BR-185)."""
        business = CostsheetImportBusiness(draft)
        try:
            grid = CostsheetExcelReaderBuilder(file, sheet_name).build()
            choice = business.sheet_choice(grid)
            if choice:
                return SheetChoiceResponseBuilder(grid, PriceType.FOB, choice).build()
            imported, errors = business.read(grid)
            price_type = business.file_price_type(imported)
            data = load_costing_data(FabricBusiness().clean_code(imported.header.tcfno)[0])
            outcome = business.prepare(imported, data, customers, rows_ref, sales, price_type, self.today,
                                       choice=HeaderChoice(**header.model_dump()))  # fmt: skip
        except AppError as exc:
            return FailedFileResponseBuilder(file.filename, exc.message, PriceType.FOB).build()
        outcome = outcome.model_copy(update={"errors": list(dict.fromkeys(errors + outcome.errors))})
        if outcome.errors:
            outcome = outcome.model_copy(update={"sheet": None, "compare": [], "anomalies": []})
        return CostsheetImportResponseBuilder(file.filename, outcome, price_type, grid=grid).build()

    @staticmethod
    def _earlier() -> dict[str, tuple[str, date]]:
        """BR-186: file name -> (costsheet, upload day) of the files that made a costsheet not cancelled (4.31)."""
        alive = {s.id for s in CostsheetRepository().list_all() if s.status != CostsheetStatus.HUY}
        found: dict[str, tuple[str, date]] = {}
        for record in sorted(CostsheetImportRepository().list_all(), key=lambda r: r.created_at):
            if record.costsheet_id in alive:
                found[record.file_name] = (record.costsheet_no, record.created_at.astimezone().date())
        return found
