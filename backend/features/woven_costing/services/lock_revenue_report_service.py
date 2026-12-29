"""UC-67 Chốt tháng báo cáo doanh thu (extension 2026-12-02, BR-124). 2026-12-28 (BR-227, BR-229): with the people still
ticked in the window, the e-mail "BẢN CHÍNH THỨC" goes out after the month is locked."""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.revenue_builders import RevenueExcelBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.business.revenue_recipient_business import RevenueRecipientBusiness
from backend.features.woven_costing.business.revenue_report_business import RevenueReportBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.revenue_dto import RevenueReportRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.email import Outgoing, ReportRecipient
from backend.features.woven_costing.models.enums import ReportStatus
from backend.features.woven_costing.models.revenue_report import RevenueReport
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository
from backend.features.woven_costing.repositories.email_data import address_book, deliver_quietly, outcome_texts
from backend.features.woven_costing.repositories.email_repository import RevenueRecipientRepository
from backend.features.woven_costing.repositories.revenue_data import revenue_sources
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


class LockRevenueReportService(BaseService[RevenueReportRequest, MessageResponse]):
    exclusive = (RevenueReportRepository,)

    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: RevenueReportRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-67")
        business = RevenueReportBusiness()
        roles = access.roles(user)
        department = request.department or next(iter(business.departments(roles)), None)
        if department is None:
            raise CostsheetNotFoundError("Chưa có báo cáo để chốt.")
        business.ensure_department(roles, department)
        repository = RevenueReportRepository()
        report = repository.of_month(department, request.month, request.year)
        if report is None or not report.file_name:
            raise CostsheetNotFoundError(f"Chưa có báo cáo tháng {request.month:02d}/{request.year} để chốt.")
        business.ensure_draft(report)
        people: list[ReportRecipient] = []
        picked: list[ReportRecipient] = []
        if request.recipients:  # BR-227: wrong people = the month is not locked
            recipients = RevenueRecipientBusiness()
            people = recipients.lines(department.value, RevenueRecipientRepository().of(department.value),
                                      address_book(), access.username(user), access.display_name(user))  # fmt: skip
            picked = recipients.chosen(people, request.recipients)
        locked = repository.update(report.model_copy(update={
            "status": ReportStatus.LOCKED, "locked_by": access.username(user),
            "locked_by_name": access.display_name(user), "locked_at": datetime.now(UTC),
        }))  # fmt: skip
        self.logger.info("UC-67 %s %02d/%s locked", department.value, request.month, request.year)
        note, warning = ("Không gửi email.", "") if request.recipients == [] else ("", "")
        if picked:
            self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
            note, warning = outcome_texts([
                deliver_quietly(self._mailer or self.mailer, lambda: self._mail(locked, people, picked))
            ])  # fmt: skip
        return MessageResponse(
            message=f"Đã chốt báo cáo doanh thu {department.value} tháng {request.month:02d}/{request.year}.",
            email_note=note, email_warning=warning,
        )  # fmt: skip

    def _mail(self, report: RevenueReport, people: list[ReportRecipient],
              picked: list[ReportRecipient]) -> tuple[Outgoing, Sequence[FileDownloadDTO]]:  # fmt: skip
        """BR-229 the final version with F-14, the same file as "Xuất Excel"."""
        access = AccessBusiness()
        sheets, jobs, sources, norm_sets = revenue_sources(report.department)
        sources = DepartmentReviewBusiness().prepare(sources, norm_sets)
        view = RevenueReportBusiness().view(report, sheets, jobs, sources, SalesRequestRepository().list_all())
        recipients = RevenueRecipientBusiness()
        notice = recipients.official(EmailBusiness().revenue_report(report, 0), report)
        reference = {"department": report.department.value, "month": str(report.month), "year": str(report.year)}
        outgoing = recipients.outgoing(notice, people, picked, access.username(self.current_user),
                                       access.display_name(self.current_user), reference)  # fmt: skip
        return outgoing, [RevenueExcelBuilder(report, statuses=view.statuses).build()]
