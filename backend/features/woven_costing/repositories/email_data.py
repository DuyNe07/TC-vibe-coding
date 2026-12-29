"""E-mail I/O of the app (extension 2026-12-03): who the users are (accounts and roles of /admin), their addresses and
switched-off types (``address_book``), and ``deliver``: send one prepared e-mail through the app's mailer and write the
log row 4.38 (BR-150, BR-152, BR-157). What an e-mail says and who gets it is decided by ``EmailBusiness``."""

from collections.abc import Callable, Iterable, Sequence
from typing import Any
from urllib.parse import urlencode

from backend.core.access import UserGroupRepository, UserRepository
from backend.core.base import FileDownloadDTO, utc_now
from backend.core.current_user import role_permission
from backend.core.exceptions import MailError
from backend.core.logger import get_logger
from backend.core.mail import MailAccountManager, MailMessage, app_link
from backend.features.woven_costing.constants import FEATURE_KEY
from backend.features.woven_costing.models.email import (
    APP_MAILBOX,
    COPY_TYPE,
    AddressBook,
    AppUser,
    EmailLog,
    EmailOutcome,
    EmailStatus,
    EmailType,
    MailNotice,
    Outgoing,
    mail_error_text,
)
from backend.features.woven_costing.repositories.email_repository import (
    EmailLogRepository,
    EmailPreferenceRepository,
    RecipientEmailRepository,
)

_logger = get_logger(__name__)


def app_users() -> list[AppUser]:
    """Active accounts holding at least one role of this app (personal + groups); administrators get no role
    automatically here: a mail goes to the people the business names."""
    prefix = role_permission(FEATURE_KEY, "")
    groups = {g.id: g for g in UserGroupRepository().list_all()}
    users: list[AppUser] = []
    for user in UserRepository().list_all():
        if not user.active:
            continue
        permissions = set(user.permissions)
        for group_id in user.group_ids:
            if group_id in groups:
                permissions.update(groups[group_id].permissions)
        roles = sorted(p.removeprefix(prefix) for p in permissions if p.startswith(prefix))
        if roles:
            users.append(
                AppUser(username=user.username, display_name=user.full_name or user.username, roles=tuple(roles))
            )
    return sorted(users, key=lambda u: u.display_name.lower())


def role_in_use(role: str) -> bool:
    """BR-210 (2026-12-22): at least one active account holds ``role`` (e.g. GCN = team Gia công nhuộm)."""
    return any(role in user.roles for user in app_users())


def address_book() -> AddressBook:
    users = app_users()
    saved = RecipientEmailRepository().list_all()
    names = {r.username.lower(): r.display_name or r.username for r in saved}
    names.update({u.username.lower(): u.display_name for u in users})
    preferences = EmailPreferenceRepository().list_all()
    off = {(p.username.lower(), p.email_type.value) for p in preferences if not p.enabled}
    copy = {p.username.lower() for p in preferences if p.enabled and p.email_type == COPY_TYPE}  # BR-191
    return AddressBook(users=tuple(users), emails={r.username.lower(): r.email for r in saved}, names=names,
                       disabled=frozenset(off), copy_on_submit=frozenset(copy))  # fmt: skip


def saved_address(username: str) -> str:
    """BR-193: the address of a user saved in the app (4.36), "" when none or unreadable (never breaks a use case)."""
    try:
        row = RecipientEmailRepository().of(username)
    except Exception:  # BR-152: the signature is not worth failing the submit
        _logger.exception("Mail address of %s could not be read", username)
        return ""
    return row.email if row else ""


def page_link(notice: MailNotice) -> str:
    """BR-151 the address of the page (and document) the e-mail is about."""
    url = app_link(FEATURE_KEY)
    if notice.link_slug:
        url = f"{url}-{notice.link_slug}"
    return f"{url}?{urlencode(notice.link_params)}" if notice.link_params else url


def report_mail_count(doc_no: str) -> int:
    """BR-155: e-mails E-12 already written for one department and month (sent again ones not counted)."""
    return sum(1 for e in EmailLogRepository().list_all()
               if e.email_type == EmailType.REVENUE_REPORT and e.doc_no == doc_no and not e.resend_of)  # fmt: skip


def _sent_from() -> str:
    manager = MailAccountManager()
    if manager.of_app(FEATURE_KEY) is not None:
        return APP_MAILBOX
    own = manager.own()
    return own.address if own else ""


def deliver(
    mailer: Any,
    outgoing: Outgoing,
    attachments: Sequence[FileDownloadDTO] = (),
    scheduled: bool = False,
    resend_of: str = "",
) -> EmailOutcome:
    """Send one e-mail (BR-150) and log it (4.38). A failure never undoes the use case (BR-152): it is logged and
    returned as a warning, except for ``outgoing.strict`` (E-14), where it is raised in plain words."""
    notice = outgoing.notice
    log = EmailLog(
        sent_at=utc_now(), email_type=notice.email_type, subject=notice.subject, to=list(outgoing.to),
        to_names=list(outgoing.to_names), cc=list(outgoing.cc), skipped=list(outgoing.skipped), to_users=list(outgoing.to_users),
        doc_type=notice.doc_type, doc_no=notice.doc_no, version=notice.version,
        attachment=", ".join(f.filename for f in attachments), message=notice.message, status=EmailStatus.NO_RECIPIENT,
        sent_by=outgoing.sent_by, sent_by_name=outgoing.sent_by_name, resend_of=resend_of, notice=notice,
        attachment_kind=outgoing.attachment_kind, attachment_ref=dict(outgoing.attachment_ref),
    )  # fmt: skip
    repository = EmailLogRepository()
    if not outgoing.to:
        stored = repository.add(log)
        _logger.info("Mail %s %r: no recipient (%s skipped)", notice.email_type, notice.subject, len(outgoing.skipped))
        return EmailOutcome(status=EmailStatus.NO_RECIPIENT, log_id=stored.id)
    single = len(outgoing.to) == 1 and outgoing.to_names
    greeting = f"Kính gửi anh/chị {outgoing.to_names[0]}," if single else "Kính gửi anh/chị,"
    greeting_en = f"Dear {outgoing.to_names[0]}," if single else "Dear Sir/Madam,"  # BR-180 English part
    try:
        content = notice.mail_content(greeting, page_link(notice), greeting_en)
        message = MailMessage(to=list(outgoing.to), cc=list(outgoing.cc), subject=notice.subject, content=content,
                              attachments=list(attachments))  # fmt: skip
        mailer.send(message)
    except MailError as exc:
        reason = mail_error_text(str(exc), scheduled)
        stored = repository.add(log.model_copy(update={"status": EmailStatus.FAILED, "error": reason}))
        _logger.warning("Mail %s %r not sent: %s", notice.email_type, notice.subject, exc)
        if outgoing.strict:
            raise MailError(f"Chưa gửi được email: {reason}") from exc
        warning = f"Đã lưu, nhưng chưa gửi được email: {reason.rstrip('.')}. Xem ở Lịch sử email."
        return EmailOutcome(status=EmailStatus.FAILED, warning=warning, log_id=stored.id)
    stored = repository.add(log.model_copy(update={"status": EmailStatus.SENT, "sent_from": _sent_from()}))
    count = len(outgoing.to) + len(outgoing.cc)
    _logger.info("Mail %s %r sent to %s recipients", notice.email_type, notice.subject, count)
    return EmailOutcome(status=EmailStatus.SENT, count=count, note=f"Đã gửi email cho {count} người.", log_id=stored.id)


Resolver = Callable[..., Outgoing]


def notify(
    mailer: Any,
    resolve: Resolver,
    notice: MailNotice,
    usernames: Iterable[str] | Callable[[AddressBook], Iterable[str]],
    actor: str,
    actor_name: str,
    attachments: Sequence[FileDownloadDTO] = (),
    **ref: Any,
) -> EmailOutcome:
    """One e-mail of a use case (BR-148): recipients through ``resolve`` (``EmailBusiness.resolve``, BR-149), then
    ``deliver``. Never breaks the use case that called it (BR-152): any failure becomes a warning."""

    def prepare() -> tuple[Outgoing, Sequence[FileDownloadDTO]]:
        book = address_book()
        names = usernames(book) if callable(usernames) else usernames
        return resolve(notice, list(names), book, actor, actor_name, **ref), attachments

    return deliver_quietly(mailer, prepare)


def deliver_quietly(mailer: Any, prepare: Callable[[], tuple[Outgoing, Sequence[FileDownloadDTO]]]) -> EmailOutcome:
    """``deliver`` what ``prepare`` returns; any failure of either becomes a warning (BR-152)."""
    try:
        outgoing, attachments = prepare()
        return deliver(mailer, outgoing, attachments)
    except Exception as exc:  # the main work is saved already: an e-mail problem must not undo or hide it
        _logger.exception("Mail could not be prepared")
        reason = mail_error_text(str(exc)) if isinstance(exc, MailError) else "lỗi khi soạn email."
        warning = f"Đã lưu, nhưng chưa gửi được email: {reason.rstrip('.')}. Xem ở Lịch sử email."
        return EmailOutcome(status=EmailStatus.FAILED, warning=warning)


def outcome_texts(outcomes: Iterable[EmailOutcome]) -> tuple[str, str]:
    """(note, warning) shown after a use case that sent one or more e-mails."""
    done = list(outcomes)
    sent = sum(o.count for o in done if o.status == EmailStatus.SENT)
    note = f"Đã gửi email cho {sent} người." if sent else ""
    warnings = list(dict.fromkeys(o.warning for o in done if o.warning))
    return note, " ".join(warnings)
