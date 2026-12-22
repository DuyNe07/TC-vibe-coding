"""UC-108 So sánh 2 bản báo cáo doanh thu (extension 2026-12-21, BR-204): two saved versions of the same department
x month (Kế hoạch lần n / Thực tế), totals and one row per OC, from the numbers stored in each version."""

from backend.core.base import BaseService
from backend.features.woven_costing.builders.revenue_builders import RevenueCompareBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueCompareRequest, RevenueCompareResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


class CompareRevenueReportsService(BaseService[RevenueCompareRequest, RevenueCompareResponse]):
    def execute(self, request: RevenueCompareRequest) -> RevenueCompareResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-108")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        department = request.department or next(iter(business.departments(roles)), None)
        if department is None:
            raise CostsheetNotFoundError("Tài khoản của bạn chưa có vai trò ngành.")
        business.ensure_department(roles, department)
        repository = RevenueReportRepository()
        month, year = request.month, request.year
        plans = repository.plans_of_month(department, month, year)
        actual = repository.of_month(department, month, year)
        versions = {v.label: v for v in [*plans, *([actual] if actual is not None else [])]}
        labels = list(versions)
        business.ensure_compare(len(labels), False, month, year)
        default_a = plans[0].label if plans else labels[0]
        default_b = actual.label if actual is not None and actual.label != default_a else labels[-1]
        a_label, b_label = request.a or default_a, request.b or default_b
        business.ensure_compare(len(labels), a_label == b_label, month, year)
        a, b = versions.get(a_label), versions.get(b_label)
        if a is None or b is None:
            raise CostsheetNotFoundError(f"Không tìm thấy bản {a_label if a is None else b_label}.")
        self.logger.info("UC-108 %s %02d/%s: %s vs %s", department.value, month, year, a_label, b_label)
        return RevenueCompareBuilder(department, month, year, labels, a_label, b_label,
                                     business.compare_totals(a.totals, b.totals),
                                     business.compare_lines(a.lines, b.lines)).build()  # fmt: skip
