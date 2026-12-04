"""UC-96 "Gửi lại" one row of Screen 17 (BR-157): same type and content, subject + "(gửi lại)", recipients again
through BR-149 (E-14: the same addresses), the attached file made again from the current data; a new row 4.38."""

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.dyeing_job_builders import DyeingJobExcelBuilder
from backend.features.woven_costing.builders.quote_file_builders import SalesQuoteBuilder
from backend.features.woven_costing.builders.revenue_builders import RevenueExcelBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.email_dto import ResendEmailRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError
from backend.features.woven_costing.models.email import EmailLog, EmailStatus
from backend.features.woven_costing.models.enums import ReportDepartment
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import address_book, deliver
from backend.features.woven_costing.repositories.email_repository import EmailLogRepository
from backend.features.woven_costing.repositories.quote_data import price_lists, quotes_in_use, rate_on
from backend.features.woven_costing.repositories.revenue_report_repository import RevenueReportRepository


def _quantity(text: str) -> Decimal | None:
    try:
        return Decimal(text) if text else None
    except InvalidOperation:
        return None


def attachment_again(log: EmailLog) -> list[FileDownloadDTO]:
    """The file of the first e-mail, made again from the current data (nothing when its source is gone)."""
    ref = log.attachment_ref
    if log.attachment_kind == "F-09":
        job = DyeingJobRepository().get(ref.get("job_id", ""))
        return [DyeingJobExcelBuilder(job).build()] if job else []
    if log.attachment_kind == "F-14":
        report = RevenueReportRepository().of_month(ReportDepartment(ref["department"]), int(ref["month"]),
                                                    int(ref["year"]))  # fmt: skip
        return [RevenueExcelBuilder(report).build()] if report else []
    if log.attachment_kind == "F-18":
        in_use = quotes_in_use()
        quotes = [in_use[c] for c in ref.get("codes", "").split(",") if c in in_use]
        today = date.today()
        price_list = ChemicalPriceBusiness().effective(price_lists(), today)
        rate = rate_on(today) or (price_list.exchange_rate if price_list else None)
        if not quotes or not rate:
            return []
        quantity = _quantity(ref.get("quantity", ""))
        info = {"Số đơn hàng": ref.get("order_no", ""), "Khách hàng": ref.get("customer", ""),
                "Mã hàng": ref.get("item_code", ""),
                "Sản lượng": f"{quantity or ''} {ref.get('unit', '')}".strip(), "Quy trình": ref.get("process", "")}  # fmt: skip
        name = f"bao-gia-cho-sales-{ref.get('order_no') or today.strftime('%Y%m%d')}.xlsx"
        return [SalesQuoteBuilder(info, quotes, rate, name).build()]
    return []


class ResendEmailService(BaseService[ResendEmailRequest, MessageResponse]):
    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: ResendEmailRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-96")
        log = EmailLogRepository().get(request.log_id)
        if log is None:
            raise CostsheetNotFoundError("Không tìm thấy email.")
        business = EmailBusiness()
        business.ensure_resend(access.roles(user), access.username(user), log)
        outgoing = business.resend(log, address_book(), access.username(user), access.display_name(user))
        outcome = deliver(self._mailer or self.mailer, outgoing, attachment_again(log), resend_of=log.id)
        self.logger.info("UC-96 e-mail %s sent again: %s", log.id, outcome.status)
        if outcome.status == EmailStatus.SENT:
            return MessageResponse(message=f"Đã gửi lại email cho {outcome.count} người.", email_note=outcome.note)
        if outcome.status == EmailStatus.NO_RECIPIENT:
            return MessageResponse(message="Không gửi lại được: không còn người nhận có email (xem cột Bỏ qua).")
        return MessageResponse(message="Chưa gửi lại được email.", email_warning=outcome.warning)
