"""Reads shared by the revenue report use cases (2026-12-21): the documents, the department review data (BR-197,
BR-198) and the report rate of the year (BR-200)."""

from decimal import Decimal

from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.department_review import ReviewSources
from backend.features.woven_costing.models.dyeing_job import DyeingJob
from backend.features.woven_costing.models.enums import Department, ReportDepartment
from backend.features.woven_costing.models.norm_set import NormSet
from backend.features.woven_costing.repositories.department_data import load_review_sources
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.master_repository import ReportExchangeRateRepository


def revenue_sources(
    department: ReportDepartment,
) -> tuple[list[Costsheet], list[DyeingJob], ReviewSources, list[NormSet]]:
    """Live costsheets, every dyeing job order (BR-120 picks the statuses), the review data of the department and the
    norm sets its documents use (the business layer prepares them)."""
    sources, norm_sets = load_review_sources(Department(department.value))
    return sources.sheets, DyeingJobRepository().list_all(), sources, norm_sets


def report_rate(year: int) -> tuple[Decimal | None, str]:
    """BR-200: (rate of the year, message when there is none)."""
    found = ReportExchangeRateRepository().for_year(year)
    if found is None:
        return None, f"Chưa có tỷ giá báo cáo ngành năm {year}. Phòng SO nhập ở màn hình Tỷ giá."
    return found.rate, ""
