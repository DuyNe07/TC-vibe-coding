"""UC-104 Tạo các costsheet nháp từ nhiều file (extension 2026-12-10, BR-187).

Every ticked file is checked again and saved exactly like UC-70 (Nháp v1, BR-41, 4.31 with the comparison); a file
that fails is reported on its own row and the other files are still created."""

from datetime import date

from backend.core.base import BaseService
from backend.core.exceptions import AppError
from backend.features.woven_costing.builders.costsheet_excel_reader import CostsheetExcelReaderBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_batch_business import CostsheetBatchBusiness
from backend.features.woven_costing.business.costsheet_import_business import CostsheetImportBusiness
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.costsheet_import_dto import (
    CostsheetBatchCreateRequest,
    CostsheetBatchCreateResponse,
    CostsheetBatchItemDTO,
    CostsheetBatchResultDTO,
)
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.costsheet import CostsheetHistory
from backend.features.woven_costing.models.costsheet_import import CostsheetImport, HeaderChoice
from backend.features.woven_costing.models.enums import HistoryAction
from backend.features.woven_costing.models.master import Customer
from backend.features.woven_costing.models.process_reference import ProcessRefRow
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.costsheet_import_repository import CostsheetImportRepository
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.department_data import reference_rows
from backend.features.woven_costing.repositories.master_repository import CustomerRepository

CHOOSE_CUSTOMER = "Vui lòng chọn khách hàng trước khi tạo phiếu."  # BR-161
NOT_TICKED = "Không tích chọn tạo."


class CreateCostsheetsFromFilesService(BaseService[CostsheetBatchCreateRequest, CostsheetBatchCreateResponse]):
    exclusive = (CostsheetRepository,)

    def __init__(self, repository: CostsheetRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or CostsheetRepository()
        self.today = today or date.today()

    def execute(self, request: CostsheetBatchCreateRequest) -> CostsheetBatchCreateResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-104")
        team = access.ensure_team(user)
        batch = CostsheetBatchBusiness()
        batch.ensure_count(len(request.items))  # BR-183
        customers = CustomerRepository().list_all()
        rows_ref = reference_rows()
        sales = (access.username(user), access.display_name(user), team)
        results = []
        for item in request.items:
            if not item.create:
                results.append(self._skipped(item, item.reason or NOT_TICKED))
                continue
            try:
                results.append(self._create(item, customers, rows_ref, sales))
            except AppError as exc:  # BR-187: this file only; the next files are still created
                results.append(self._skipped(item, exc.message))
        created = sum(1 for r in results if r.created)
        failed = sum(1 for item, r in zip(request.items, results, strict=True) if item.create and not r.created)
        self.logger.info("UC-104 %s files: %s created, %s failed", len(results), created, failed)
        return CostsheetBatchCreateResponse(rows=results, created=created, failed=failed,
                                            message=batch.created_message(created, failed,
                                                                          sum(1 for r in results if r.to_adjust)))  # fmt: skip

    @staticmethod
    def _skipped(item: CostsheetBatchItemDTO, reason: str) -> CostsheetBatchResultDTO:
        r = item.request
        return CostsheetBatchResultDTO(row_no=item.row_no, file_name=r.file.filename, customer_name=r.customer_name,
                                       price_type=r.price_type, reason=reason)  # fmt: skip

    def _create(self, item: CostsheetBatchItemDTO, customers: list[Customer], rows_ref: list[ProcessRefRow],
                sales: tuple[str, str, str]) -> CostsheetBatchResultDTO:  # fmt: skip
        """UC-70 for one file."""
        request = item.request
        business = CostsheetImportBusiness(draft=request.as_draft)
        grid = CostsheetExcelReaderBuilder(request.file, request.sheet_name).build()
        choice = business.sheet_choice(grid)
        if choice:
            raise WovenFileError(choice)
        imported, errors = business.read(grid)
        data = load_costing_data(FabricBusiness().clean_code(imported.header.tcfno)[0])
        outcome = business.prepare(imported, data, [c.name for c in customers if c.active], rows_ref, sales,
                                   request.price_type, self.today, request.customer_name,
                                   HeaderChoice(**request.choice.model_dump()))  # fmt: skip
        problems = list(dict.fromkeys(errors + outcome.errors))
        if outcome.needs and not problems:  # BR-242 (2026-12-30)
            raise WovenFileError(f"Vui lòng chọn {business.needs_text(outcome.needs)} trước khi tạo phiếu.")
        if problems or outcome.sheet is None:
            raise WovenFileError("; ".join(problems) or "File chưa tạo được phiếu.")
        if not outcome.sheet.customer_name:
            raise WovenFileError(CHOOSE_CUSTOMER)  # BR-161
        customer = next(c for c in customers if c.name == outcome.sheet.customer_name)
        number = WorkflowBusiness().costsheet_number(
            customer.customer_code, self.today.year, [c.costsheet_no for c in self.repository.list_all()]
        )
        sheet = outcome.sheet.model_copy(update={"costsheet_no": number})
        self.repository.add(sheet)
        username, name, _ = sales
        CostsheetHistoryRepository().add(
            CostsheetHistory(costsheet_no=number, version=1, action=HistoryAction.CREATE, by=username, by_name=name)
        )
        CostsheetImportRepository().add(
            CostsheetImport(
                costsheet_id=sheet.id,
                costsheet_no=number,
                version=1,
                file_name=request.file.filename,
                template=imported.template,
                uploaded_by=username,
                uploaded_by_name=name,
                price_type=request.price_type,
                po_no=imported.header.po_no,
                excel_exchange_rate=imported.header.exchange_rate,
                compare_rows=outcome.compare,
                anomalies=outcome.anomalies,
            )  # fmt: skip
        )
        self.logger.info("UC-104 created %s from %s", number, request.file.filename)
        return CostsheetBatchResultDTO(
            row_no=item.row_no, file_name=request.file.filename, tcfno=sheet.tcfno, customer_name=sheet.customer_name,
            template=imported.template, price_type=request.price_type, created=True, costsheet_id=sheet.id,
            costsheet_no=number, to_adjust=len(sheet.to_adjust),
        )  # fmt: skip
