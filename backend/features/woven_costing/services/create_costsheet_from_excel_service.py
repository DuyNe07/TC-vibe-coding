"""UC-70 Tạo costsheet nháp từ file Excel (extension 2026-12-02): the file is checked again, the costsheet is saved
like UC-15 (Nháp v1, BR-41) and 4.31 keeps the comparison and the anomalies (BR-130, BR-131)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.costsheet_excel_reader import CostsheetExcelReaderBuilder
from backend.features.woven_costing.builders.costsheet_import_builders import CostsheetImportResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.costsheet_import_business import CostsheetImportBusiness
from backend.features.woven_costing.business.fabric_business import FabricBusiness
from backend.features.woven_costing.business.workflow_business import WorkflowBusiness
from backend.features.woven_costing.dto.costsheet_import_dto import CostsheetFileRequest, CostsheetImportResponse
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.costsheet import CostsheetHistory
from backend.features.woven_costing.models.costsheet_import import CostsheetImport, HeaderChoice
from backend.features.woven_costing.models.enums import HistoryAction
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.costsheet_import_repository import CostsheetImportRepository
from backend.features.woven_costing.repositories.costsheet_repository import (
    CostsheetHistoryRepository,
    CostsheetRepository,
)
from backend.features.woven_costing.repositories.department_data import reference_rows
from backend.features.woven_costing.repositories.master_repository import CustomerRepository

CHOOSE_CUSTOMER = "Vui lòng chọn khách hàng trước khi tạo phiếu."  # BR-161


class CreateCostsheetFromExcelService(BaseService[CostsheetFileRequest, CostsheetImportResponse]):
    exclusive = (CostsheetRepository,)

    def __init__(self, repository: CostsheetRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or CostsheetRepository()
        self.today = today or date.today()

    def execute(self, request: CostsheetFileRequest) -> CostsheetImportResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-70")
        team = access.ensure_team(user)
        business = CostsheetImportBusiness(draft=request.as_draft)
        grid = CostsheetExcelReaderBuilder(request.file, request.sheet_name).build()
        imported, errors = business.read(grid)
        data = load_costing_data(FabricBusiness().clean_code(imported.header.tcfno)[0])
        customers = CustomerRepository().list_all()
        outcome = business.prepare(imported, data, [c.name for c in customers if c.active], reference_rows(),
                                   (access.username(user), access.display_name(user), team),
                                   request.price_type, self.today, request.customer_name,
                                   HeaderChoice(**request.choice.model_dump()))  # fmt: skip
        problems = list(dict.fromkeys(errors + outcome.errors))
        if outcome.needs and not problems:  # BR-242 (2026-12-30)
            raise WovenFileError(f"Vui lòng chọn {business.needs_text(outcome.needs)} trước khi tạo phiếu.")
        if problems or outcome.sheet is None:
            raise WovenFileError("File chưa tạo được phiếu:\n- " + "\n- ".join(problems))
        if not outcome.sheet.customer_name:
            raise WovenFileError(CHOOSE_CUSTOMER)  # BR-161
        customer = next(c for c in customers if c.name == outcome.sheet.customer_name)
        number = WorkflowBusiness().costsheet_number(
            customer.customer_code, self.today.year, [c.costsheet_no for c in self.repository.list_all()]
        )
        sheet = outcome.sheet.model_copy(update={"costsheet_no": number})
        self.repository.add(sheet)
        username, name = access.username(user), access.display_name(user)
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
        self.logger.info(
            "UC-70 created %s from %s (%s anomalies)", number, request.file.filename, len(outcome.anomalies)
        )
        message = f"Đã tạo costsheet {number} (Nháp) từ file {request.file.filename}."
        if sheet.to_adjust:
            message += f" Còn {len(sheet.to_adjust)} mục cần điều chỉnh."
        return CostsheetImportResponseBuilder(request.file.filename, outcome, request.price_type, message,
                                              sheet.id, number, grid).build()  # fmt: skip
