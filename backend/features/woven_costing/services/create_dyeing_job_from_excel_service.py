"""UC-98 Tạo phiếu gia công nhuộm từ file (extension 2026-12-08): the file is checked again, the job order is saved
like UC-40 (Nháp, BR-96) and 4.39 keeps the comparison and the anomalies (BR-168)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.dyeing_job_excel_reader import DyeingJobExcelReaderBuilder
from backend.features.woven_costing.builders.dyeing_job_import_builders import DyeingJobImportResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.dyeing_job_business import DyeingJobBusiness
from backend.features.woven_costing.business.dyeing_job_import_business import DyeingJobImportBusiness
from backend.features.woven_costing.dto.dyeing_job_import_dto import DyeingJobFileRequest, DyeingJobImportResponse
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.dyeing_job_import import DyeingJobImport
from backend.features.woven_costing.models.enums import RoleCode
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.dyeing_job_import_repository import DyeingJobImportRepository
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import role_in_use
from backend.features.woven_costing.repositories.master_repository import CustomerRepository

CHOOSE_CUSTOMER = "Vui lòng chọn khách hàng trước khi tạo phiếu."  # BR-161


class CreateDyeingJobFromExcelService(BaseService[DyeingJobFileRequest, DyeingJobImportResponse]):
    exclusive = (DyeingJobRepository,)

    def __init__(self, repository: DyeingJobRepository | None = None, today: date | None = None) -> None:
        self.repository = repository or DyeingJobRepository()
        self.today = today or date.today()

    def execute(self, request: DyeingJobFileRequest) -> DyeingJobImportResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-98")
        team = access.ensure_job_team(user, role_in_use(RoleCode.GCN))  # BR-190, BR-210
        grid = DyeingJobExcelReaderBuilder(request.file).build()
        customers = CustomerRepository().list_all()
        username, name = access.username(user), access.display_name(user)
        outcome = DyeingJobImportBusiness().prepare(
            grid, [c.name for c in customers if c.active], load_costing_data(""), (username, name, team), self.today,
            request.customer_name,
        )  # fmt: skip
        if outcome.errors or outcome.job is None:
            raise WovenFileError("File chưa tạo được phiếu:\n- " + "\n- ".join(outcome.errors))
        if not outcome.job.customer_name:
            raise WovenFileError(CHOOSE_CUSTOMER)
        customer = next(c for c in customers if c.name == outcome.job.customer_name)
        number = DyeingJobBusiness().job_number(customer.customer_code, self.today.year, self.repository.numbers())
        job = self.repository.add(outcome.job.model_copy(update={"job_no": number}))
        DyeingJobImportRepository().add(
            DyeingJobImport(
                job_id=job.id,
                job_no=number,
                file_name=request.file.filename,
                uploaded_by=username,
                uploaded_by_name=name,
                job_form=outcome.header.job_form,
                excel_exchange_rate=outcome.header.exchange_rate,
                compare_rows=outcome.compare,
                anomalies=outcome.anomalies,
            )  # fmt: skip
        )
        self.logger.info("UC-98 created %s from %s (%s lines)", number, request.file.filename, len(job.lines))
        message = f"Đã tạo phiếu gia công {number} (Nháp) từ file {request.file.filename}."
        return DyeingJobImportResponseBuilder(request.file.filename, outcome, message, job.id, number).build()
