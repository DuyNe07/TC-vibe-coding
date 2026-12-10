"""F-12 Xuất Excel danh sách kiểm của ngành + yêu cầu Sales (extension 2026-12-02, UC-64)."""

from datetime import date

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.department_builders import (
    DepartmentExportBuilder,
    ReviewItemsBuilder,
    SalesRequestsBuilder,
)
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.translation_business import TranslationBusiness
from backend.features.woven_costing.dto.department_dto import ReviewExportRequest
from backend.features.woven_costing.repositories.department_data import load_review_sources, refresh_requests
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository


class ExportDepartmentService(BaseService[ReviewExportRequest, FileDownloadDTO]):
    def __init__(self, today: date | None = None) -> None:
        self.today = today or date.today()

    def execute(self, request: ReviewExportRequest) -> FileDownloadDTO:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-64")
        business = DepartmentReviewBusiness()
        roles = access.roles(user)
        departments = business.departments(roles)
        department = request.review.department or (departments[0] if departments else None)
        if department is None:
            return self._in_my_language(DepartmentExportBuilder([], [], f"kiem-nganh-{self.today:%Y%m%d}.xlsx").build())
        business.ensure_department(roles, department)
        sources, norm_sets = load_review_sources(department)
        sources = business.prepare(sources, norm_sets)
        f = request.review
        items = business.filter_items(business.items(sources, department), f.status, f.keyword, f.customer_name,
                                      f.sales_username, f.date_from, f.date_to)  # fmt: skip
        r = request.requests
        rows = [
            x
            for x in refresh_requests(sources.sheets, sources.jobs, business.completion)
            if x.department == department
            and (r.status is None or x.status == r.status)
            and (not r.sales_username or x.sales_username == r.sales_username)
        ]
        self.logger.info("F-12 %s: %s rows, %s requests", department.value, len(items), len(rows))
        name = f"kiem-nganh-{department.name.lower()}-{self.today:%Y%m%d}.xlsx"
        return self._in_my_language(DepartmentExportBuilder(ReviewItemsBuilder(items).build(), SalesRequestsBuilder(rows).build(),
                                       name).build())  # fmt: skip

    def _in_my_language(self, file: FileDownloadDTO) -> FileDownloadDTO:
        """BR-179: the file in the language of the person who clicked (Tiếng Việt: unchanged)."""
        user = self.current_user
        language = UserLanguageRepository().language_of(user.username if user else None)
        translation = TranslationBusiness(language)
        return localize_workbook(file, translation.text) if translation.english else file
