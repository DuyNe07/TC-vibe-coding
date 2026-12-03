"""UC-65 "Lưu báo cáo": compute from the volume file and store the month (extension 2026-12-02, BR-120..BR-124)."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.file_readers import VolumeFileReaderBuilder
from backend.features.woven_costing.builders.revenue_builders import RevenueResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueFileRequest, RevenueReportResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.revenue_report import RevenueReport
from backend.features.woven_costing.repositories.department_data import live_costsheets
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.master_repository import ExchangeRateRepository
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


class SaveRevenueReportService(BaseService[RevenueFileRequest, RevenueReportResponse]):
    def execute(self, request: RevenueFileRequest) -> RevenueReportResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-65")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        departments = business.departments(roles)
        department = request.department or (departments[0] if departments else None)
        if department is None:
            raise CostsheetNotFoundError("Tài khoản của bạn chưa có vai trò ngành.")
        business.ensure_department(roles, department)
        repository = RevenueReportRepository()
        old = repository.of_month(department, request.month, request.year)
        business.ensure_draft(old)  # BR-124
        reader = VolumeFileReaderBuilder(request.file)
        content = reader.build()
        business.ensure_file(content, reader.has_columns)
        lines = business.lines(content.rows, department, live_costsheets(), DyeingJobRepository().list_all())
        rate = ExchangeRateRepository().for_month(request.month, request.year)
        values = {
            "file_name": content.file_name, "uploaded_by": access.username(user),
            "uploaded_by_name": access.display_name(user), "exchange_rate": rate.rate if rate else None,
            "lines": lines, "totals": business.totals(lines),
        }  # fmt: skip
        if old is None:
            report = repository.add(RevenueReport(department=department, month=request.month, year=request.year,
                                                  **values))  # fmt: skip
        else:
            report = repository.update(old.model_copy(update=values))  # the draft of the month is replaced
        missing = sum(1 for x in lines if not x.priced)
        self.logger.info("UC-65 %s %02d/%s saved: %s OC", department.value, request.month, request.year, len(lines))
        message = (f"Đã lưu báo cáo doanh thu {department.value} tháng {request.month:02d}/{request.year}: "
                   f"{len(lines)} OC, ghép được {len(lines) - missing}, {missing} OC chưa có đơn giá.")  # fmt: skip
        return RevenueResponseBuilder(report, department, departments, request.month, request.year,
                                      repository.of_department(department), message,
                                      report.exchange_rate).build()  # fmt: skip
