"""UC-95 Screen 17 "Lịch sử email" (4.38, BR-158: SO sees every row, the others the rows they sent or received)."""

from backend.core.base import BaseService
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.dto.email_dto import (
    EmailLogRequest,
    EmailLogResponse,
    EmailLogRowDTO,
    EmailTypeSettingDTO,
)
from backend.features.woven_costing.models.email import EMAIL_TYPE_LABELS, EmailLog
from backend.features.woven_costing.repositories.email_repository import EmailLogRepository, RecipientEmailRepository

MAX_ROWS = 2000


def _document(log: EmailLog) -> str:
    text = f"{log.doc_type} {log.doc_no}".strip()
    return f"{text} v{log.version}" if log.version and log.doc_no else text


class ListEmailLogService(BaseService[EmailLogRequest, EmailLogResponse]):
    def execute(self, request: EmailLogRequest) -> EmailLogResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-95")
        roles, me = access.roles(user), access.username(user)
        mine = RecipientEmailRepository().of(me)
        business = EmailBusiness()
        needle = request.text.strip().lower()
        rows: list[EmailLogRowDTO] = []
        for log in EmailLogRepository().newest_first():
            day = log.sent_at.date()
            if request.date_from and day < request.date_from or request.date_to and day > request.date_to:
                continue
            if request.email_type and log.email_type.value != request.email_type:
                continue
            if request.status and log.status.value != request.status:
                continue
            if not business.can_see_log(roles, me, log, mine.email if mine else ""):
                continue
            recipients = ", ".join(f"{n} <{a}>" if n else a for a, n in zip(log.to, [*log.to_names, *[""] * len(log.to)],
                                                                           strict=False))  # fmt: skip
            if log.cc:
                recipients += " | CC: " + ", ".join(log.cc)
            document = _document(log)
            if needle and needle not in " ".join((log.subject, recipients, document)).lower():
                continue
            rows.append(EmailLogRowDTO(
                id=log.id, sent_at=log.sent_at, email_type=log.email_type.value,
                type_label=EMAIL_TYPE_LABELS[log.email_type], subject=log.subject, recipients=recipients,
                skipped=", ".join(log.skipped), document=document, attachment=log.attachment, message=log.message,
                status=log.status.value, error=log.error, sent_by_name=log.sent_by_name, sent_from=log.sent_from,
                resent=bool(log.resend_of), can_resend=business.can_resend(roles, me, log),
            ))  # fmt: skip
            if len(rows) >= MAX_ROWS:
                break
        options = [EmailTypeSettingDTO(code=t.value, label=label) for t, label in EMAIL_TYPE_LABELS.items()]
        return EmailLogResponse(rows=rows, type_options=options)
