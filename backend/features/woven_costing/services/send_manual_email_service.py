"""UC-94 "Gửi email" (BR-156): the file F-18 (báo giá cho Sales) or F-09 (phiếu gia công) to people the sender
chooses. The e-mail is the use case itself: when it can not be sent the sender sees why (BR-150)."""

from datetime import date
from typing import Any

from backend.core.base import BaseService, FileDownloadDTO
from backend.features.woven_costing.builders.dyeing_job_builders import DyeingJobExcelBuilder
from backend.features.woven_costing.builders.quote_file_builders import SalesQuoteBuilder
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.email_business import (
    CHEMICAL_QUOTES_PAGE,
    JOB_PAGE,
    EmailBusiness,
)
from backend.features.woven_costing.dto.common_dto import MessageResponse
from backend.features.woven_costing.dto.email_dto import SendManualEmailRequest
from backend.features.woven_costing.dto.quote_dto import SalesQuoteRequest
from backend.features.woven_costing.exceptions import CostsheetNotFoundError, WovenFileError
from backend.features.woven_costing.models.email import MailNotice, Outgoing
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import address_book, deliver
from backend.features.woven_costing.repositories.quote_data import price_lists, quotes_in_use, rate_on

MAX_CODES = 10


def sales_quote_file(request: SalesQuoteRequest) -> FileDownloadDTO:
    """F-18 exactly as UC-81 "Tải file báo giá" makes it."""
    in_use = quotes_in_use()
    codes = [c.strip().upper() for c in request.codes if c.strip()][:MAX_CODES]
    missing = [c for c in codes if c not in in_use]
    if not codes or missing:
        raise WovenFileError("Chọn ít nhất 1 mã báo giá đã duyệt." if not codes
                             else f"Mã chưa có giá đã duyệt: {', '.join(missing)}.")  # fmt: skip
    today = date.today()
    price_list = ChemicalPriceBusiness().effective(price_lists(), today)
    rate = rate_on(today) or (price_list.exchange_rate if price_list else None)
    if not rate:
        raise WovenFileError("Chưa có tỷ giá tháng này để đổi USD. Liên hệ SO cập nhật tỷ giá.")
    info = {"Số đơn hàng": request.order_no, "Khách hàng": request.customer, "Mã hàng": request.item_code,
            "Sản lượng": f"{request.quantity or ''} {request.unit}".strip(), "Quy trình": request.process}  # fmt: skip
    name = f"bao-gia-cho-sales-{request.order_no or today.strftime('%Y%m%d')}.xlsx"
    return SalesQuoteBuilder(info, [in_use[c] for c in codes], rate, name).build()


class SendManualEmailService(BaseService[SendManualEmailRequest, MessageResponse]):
    def __init__(self, mailer: Any = None) -> None:
        self._mailer = mailer

    def execute(self, request: SendManualEmailRequest) -> MessageResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-94")
        business = EmailBusiness()
        book = address_book()
        chosen = [u for u in book.users if u.username in set(request.usernames) and book.emails.get(u.username.lower())]
        to = [book.emails[u.username.lower()] for u in chosen] + list(request.addresses)
        cleaned = business.ensure_manual([*to, *request.cc], request.message)  # BR-156
        cc = [a for a in dict.fromkeys(a.strip().lower() for a in request.cc if a.strip())]
        to_clean = [a for a in cleaned if a not in cc]
        name = access.display_name(user)
        if request.kind == "F-18":
            access.ensure_use_case(user, "UC-81")
            quote = request.quote or SalesQuoteRequest()
            file = sales_quote_file(quote)
            codes = ", ".join(c.strip().upper() for c in quote.codes if c.strip())
            label = quote.order_no or codes
            notice = business.manual(f"Báo giá cho Sales {label}", f"{name} gửi anh/chị báo giá ({codes}) trong file "
                                     "đính kèm.", request.message, CHEMICAL_QUOTES_PAGE, "Báo giá cho Sales", label)  # fmt: skip
            ref = {"codes": ",".join(quote.codes), "order_no": quote.order_no, "customer": quote.customer,
                   "item_code": quote.item_code, "quantity": str(quote.quantity or ""), "unit": quote.unit,
                   "process": quote.process}  # fmt: skip
        else:
            job = DyeingJobRepository().get(request.job_id)
            if job is None:
                raise CostsheetNotFoundError("Không tìm thấy phiếu gia công.")
            access.ensure_view(user, job)
            file = DyeingJobExcelBuilder(job).build()
            notice = business.manual(f"Phiếu gia công {job.job_no}", f"{name} gửi anh/chị phiếu gia công {job.job_no} "
                                     f"({job.customer_name}) trong file đính kèm.", request.message, JOB_PAGE,
                                     "Phiếu gia công", job.job_no)  # fmt: skip
            notice = notice.model_copy(update={"link_params": {"job": job.id}})
            ref = {"job_id": job.id}
        outgoing = self._outgoing(notice, to_clean, cc, chosen_names={book.emails[u.username.lower()].lower(): u.display_name
                                                                    for u in chosen})  # fmt: skip
        outgoing = outgoing.model_copy(update={"sent_by": access.username(user), "sent_by_name": name,
                                               "attachment_kind": request.kind, "attachment_ref": ref})  # fmt: skip
        outcome = deliver(self._mailer or self.mailer, outgoing, [file])
        self.logger.info("UC-94 %s sent to %s recipients", request.kind, outcome.count)
        return MessageResponse(message=f"Đã gửi email cho {outcome.count} người.", email_note=outcome.note)

    def _outgoing(self, notice: MailNotice, to: list[str], cc: list[str], chosen_names: dict[str, str]) -> Outgoing:
        names = tuple(chosen_names.get(a, "") for a in to)
        return Outgoing(notice=notice, to=tuple(to), to_names=names if all(names) else (), cc=tuple(cc), strict=True)
