"""UC-65 "Lưu báo cáo": compute from the volume file and store the month (extension 2026-12-02, BR-120..BR-124)."""

from datetime import UTC, datetime
from typing import Any

from backend.core.base import BaseService
from backend.features.woven_costing.builders.file_readers import VolumeFileReaderBuilder
from backend.features.woven_costing.builders.revenue_builders import RevenueExcelBuilder, RevenueResponseBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.revenue_recipient_business import RevenueRecipientBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.revenue_dto import RevenueFileRequest, RevenueReportResponse
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.revenue_report import RevenueReport
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository
from backend.features.woven_costing.repositories.email_data import (
    address_book,
    deliver_quietly,
    outcome_texts,
    report_mail_count,
)
from backend.features.woven_costing.repositories.email_repository import RevenueRecipientRepository
from backend.features.woven_costing.repositories.master_repository import ExchangeRateRepository
from backend.features.woven_costing.repositories.revenue_data import report_rate, revenue_sources
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


class SaveRevenueReportService(BaseService[RevenueFileRequest, RevenueReportResponse]):
    exclusive = (RevenueReportRepository,)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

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
        sheets, jobs, sources, norm_sets = revenue_sources(department)
        sources = DepartmentReviewBusiness().prepare(sources, norm_sets)
        recipients = RevenueRecipientBusiness()  # BR-227: wrong people = nothing is stored
        people = recipients.lines(department.value, RevenueRecipientRepository().of(department.value), address_book(),
                                  access.username(user), access.display_name(user))  # fmt: skip
        picked = recipients.chosen(people, request.recipients)
        lines = business.lines(content.rows, department, sheets, jobs, sources)
        rate = ExchangeRateRepository().for_month(request.month, request.year)
        year_rate, rate_message = report_rate(request.year)  # BR-200
        values = {
            "file_name": content.file_name, "uploaded_by": access.username(user),
            "uploaded_by_name": access.display_name(user), "exchange_rate": rate.rate if rate else None,
            "lines": lines, "totals": business.totals(lines), "report_rate": year_rate,
            "saved_by_name": access.display_name(user), "saved_at": datetime.now(UTC),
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
        view = business.view(report, sheets, jobs, sources, SalesRequestRepository().list_all())
        emails = EmailBusiness()  # BR-155 E-12 on "Lưu báo cáo" only, F-14 attached
        sent_before = report_mail_count(emails.report_key(report))
        notice = emails.revenue_report(report, sent_before + 1 if sent_before else 0)
        if request.recipients is not None:
            notice = recipients.draft(notice)  # BR-229
        if request.recipients == []:
            note, warning = "Không gửi email.", ""
        else:
            self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
            note, warning = outcome_texts([deliver_quietly(self._mailer or self.mailer, lambda: (
                recipients.outgoing(notice, people, picked, access.username(user), access.display_name(user),
                                    {"department": department.value, "month": str(report.month),
                                     "year": str(report.year)}),
                [RevenueExcelBuilder(report, statuses=view.statuses).build()],
            ))])  # fmt: skip
        response = RevenueResponseBuilder(report, department, departments, request.month, request.year,
                                          repository.of_department(department), message, report.exchange_rate,
                                          view=view, versions=self._versions(repository, report),
                                          report_rate=year_rate, rate_message=rate_message).build()  # fmt: skip
        return response.model_copy(update={"email_note": note, "email_warning": warning})

    @staticmethod
    def _versions(repository: RevenueReportRepository, report: RevenueReport) -> list[RevenueReport]:
        return [report, *repository.plans_of_month(report.department, report.month, report.year)]
