"""UC-97 Kiểm tra file phiếu gia công nhuộm (chưa lưu) (extension 2026-12-08, BR-161, BR-165..BR-168)."""

from datetime import date

from backend.core.base import BaseService
from backend.features.woven_costing.builders.dyeing_job_excel_reader import DyeingJobExcelReaderBuilder
from backend.features.woven_costing.builders.dyeing_job_import_builders import DyeingJobImportResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.dyeing_job_import_business import DyeingJobImportBusiness
from backend.features.woven_costing.dto.dyeing_job_import_dto import DyeingJobFileRequest, DyeingJobImportResponse
from backend.features.woven_costing.models.enums import RoleCode
from backend.features.woven_costing.repositories.costing_data import load_costing_data
from backend.features.woven_costing.repositories.email_data import role_in_use
from backend.features.woven_costing.repositories.master_repository import CustomerRepository


class PreviewDyeingJobImportService(BaseService[DyeingJobFileRequest, DyeingJobImportResponse]):
    def __init__(self, today: date | None = None) -> None:
        self.today = today or date.today()

    def execute(self, request: DyeingJobFileRequest) -> DyeingJobImportResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-97")
        team = access.ensure_job_team(user, role_in_use(RoleCode.GCN))  # BR-190, BR-210
        grid = DyeingJobExcelReaderBuilder(request.file).build()
        customers = [c.name for c in CustomerRepository().list_all() if c.active]
        outcome = DyeingJobImportBusiness().prepare(
            grid, customers, load_costing_data(""), (access.username(user), access.display_name(user), team),
            self.today, request.customer_name,
        )  # fmt: skip
        self.logger.info("UC-97 %s: %s lines, %s errors, %s anomalies", request.file.filename, len(outcome.lines),
                         len(outcome.errors), len(outcome.anomalies))  # fmt: skip
        if outcome.errors:
            message = f"File có {len(outcome.errors)} lỗi, chưa tạo được phiếu. Sửa file rồi tải lại."
        elif outcome.job is not None and not outcome.job.customer_name:  # BR-161
            message = 'File đọc được. Chọn khách hàng rồi bấm "Tạo phiếu gia công".'
        else:
            message = (f'File đọc được {len(outcome.lines)} dòng, {len(outcome.anomalies)} điểm bất thường. '
                       'Bấm "Tạo phiếu gia công" để tạo phiếu.')  # fmt: skip
        return DyeingJobImportResponseBuilder(request.file.filename, outcome, message).build()
