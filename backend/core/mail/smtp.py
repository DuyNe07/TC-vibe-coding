"""Infrastructure: send ONE mail through the company mail server (Outlook / Exchange) over SMTP.

Knows nothing about users or apps: it receives the mailbox to log in with, the message and the app's link, checks the
recipients and sizes, appends the last line "Email tự động từ app <link>" and talks to the server
(``APP_MAIL_HOST`` / ``APP_MAIL_PORT`` / ``APP_MAIL_SECURITY`` in ``.env``). Features never use this class: they send
with ``self.mailer`` (``backend.core.mail.AppMailer``), which picks the mailbox.
"""

import re
import smtplib
import ssl
from collections.abc import Callable
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from typing import Any

from backend.core.config import Settings, get_settings
from backend.core.exceptions import MailError
from backend.core.logger import get_logger
from backend.core.mail.message import MailContent, MailMessage, html_with_footer, text_with_footer

_ADDRESS = re.compile(r"^[^@\s<>,;\"]+@[^@\s<>,;\"]+\.[^@\s<>,;\"]+$")
_logger = get_logger(__name__)


@dataclass(frozen=True)
class MailCredentials:
    """The mailbox a mail is sent from. The password never appears in ``repr``, logs or error messages."""

    address: str  # the From address
    password: str = field(repr=False)
    username: str = ""  # login name when it is not the address (e.g. DOMAIN\\user)
    display_name: str = ""


def clean_address(value: str) -> str:
    """Trimmed, lower-case address; raises ``MailError`` when it is not ``name@domain``."""
    address = value.strip().lower()
    if not _ADDRESS.match(address):
        raise MailError(f"'{value}' is not a valid e-mail address (expected name@company.com).")
    return address


def connect(settings: Settings) -> Any:
    """Open the connection to the configured server (not logged in yet)."""
    context = ssl.create_default_context()
    if not settings.mail_verify_certificate:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    timeout = settings.mail_timeout_seconds
    security = settings.mail_security.strip().lower()
    if security == "ssl":
        return smtplib.SMTP_SSL(settings.mail_host, settings.mail_port, timeout=timeout, context=context)
    if security not in ("starttls", "none"):
        raise MailError(f"APP_MAIL_SECURITY={settings.mail_security!r} is unknown: use starttls, ssl or none.")
    server = smtplib.SMTP(settings.mail_host, settings.mail_port, timeout=timeout)
    if security == "starttls":
        server.starttls(context=context)
    return server


class SmtpMailSender:
    def __init__(self, smtp_factory: Callable[[Settings], Any] | None = None) -> None:
        self._connect = smtp_factory or connect  # tests inject a fake server: no network

    def send(self, credentials: MailCredentials, message: MailMessage, app_url: str) -> None:
        """Send the mail from ``credentials``; raises ``MailError`` with the reason when it can not be sent."""
        settings = get_settings()
        if not settings.mail_host:
            raise MailError("Mail is not configured on this installation: set APP_MAIL_HOST (and port) in .env.")
        mail = self._build(credentials, message, app_url, settings)
        login = credentials.username or credentials.address
        where = f"{settings.mail_host}:{settings.mail_port}"
        try:
            with self._connect(settings) as server:
                if credentials.password:
                    server.login(login, credentials.password)
                server.send_message(mail)
        except MailError:
            raise
        except smtplib.SMTPAuthenticationError as exc:
            raise MailError(
                f"The mail server refused the login of '{login}': check the e-mail address and its password "
                f"(server answer {exc.smtp_code})."
            ) from exc
        except smtplib.SMTPRecipientsRefused as exc:
            raise MailError(f"The mail server refused the recipients: {', '.join(exc.recipients)}.") from exc
        except smtplib.SMTPException as exc:
            raise MailError(f"The mail server {where} refused the mail: {_reason(exc)}") from exc
        except (OSError, ssl.SSLError) as exc:  # no network, wrong host / port, timeout, certificate
            raise MailError(
                f"Cannot reach the mail server {where}: {exc}. Check APP_MAIL_HOST / APP_MAIL_PORT / APP_MAIL_SECURITY."
            ) from exc
        _logger.info(
            "Mail sent from %s to %s recipients (%s attachments), subject=%r",
            credentials.address, len(message.recipients), len(message.attachments), message.subject,
        )  # fmt: skip

    def _build(
        self, credentials: MailCredentials, message: MailMessage, app_url: str, settings: Settings
    ) -> EmailMessage:
        to, cc, bcc = (
            list(dict.fromkeys(clean_address(a) for a in ([group] if isinstance(group, str) else group)))
            for group in (message.to, message.cc, message.bcc)
        )  # a single address given as a string is one recipient, not its letters
        _check(to, cc, bcc, message, settings)
        sender = clean_address(credentials.address)
        mail = EmailMessage()  # refuses line breaks in headers (no header injection), encodes Vietnamese subjects
        mail["From"] = formataddr((credentials.display_name, sender))
        mail["To"] = ", ".join(to)
        if cc:
            mail["Cc"] = ", ".join(cc)
        if bcc:
            mail["Bcc"] = ", ".join(bcc)  # used for delivery, removed from the sent mail by send_message
        mail["Subject"] = " ".join(message.subject.split())
        mail["Date"] = formatdate(localtime=True)
        mail["Message-ID"] = make_msgid(domain=sender.split("@")[1])
        mail.set_content(text_with_footer(message.content, app_url))
        if isinstance(message.content, MailContent):
            mail.add_alternative(html_with_footer(message.content, app_url), subtype="html")
            html = mail.get_body(("html",))
            for cid, png in message.content.images:  # shown inside the mail: related to its HTML part
                html.add_related(png, maintype="image", subtype="png", cid=f"<{cid}>")  # type: ignore[union-attr]
        for file in message.attachments:
            maintype, _, subtype = str(file.mime_type).partition("/")
            mail.add_attachment(
                file.content, maintype=maintype or "application", subtype=subtype or "octet-stream",
                filename=file.filename,
            )  # fmt: skip
        return mail


def _check(to: list[str], cc: list[str], bcc: list[str], message: MailMessage, settings: Settings) -> None:
    recipients = [*to, *cc, *bcc]
    if not to:
        raise MailError("The mail has no recipient (To).")
    if not message.subject.strip():
        raise MailError("The mail has no subject.")
    if len(recipients) > settings.mail_max_recipients:
        raise MailError(
            f"The mail has {len(recipients)} recipients, more than the limit of {settings.mail_max_recipients} "
            "(APP_MAIL_MAX_RECIPIENTS): send it to a group address instead."
        )
    allowed = {d.strip().lower().lstrip("@") for d in settings.mail_allowed_domains.split(",") if d.strip()}
    outside = [a for a in recipients if allowed and a.split("@")[1] not in allowed]
    if outside:
        raise MailError(f"Recipients outside the allowed domains ({', '.join(sorted(allowed))}): {', '.join(outside)}.")
    size_mb = sum(len(f.content) for f in message.attachments) / (1024 * 1024)
    if size_mb > settings.mail_max_attachment_mb:
        raise MailError(
            f"The attachments are {size_mb:.1f} MB, more than the limit of {settings.mail_max_attachment_mb} MB."
        )


def _reason(exc: smtplib.SMTPException) -> str:
    code, text = getattr(exc, "smtp_code", None), getattr(exc, "smtp_error", b"")
    if code is None:
        return str(exc)
    return f"{code} {text.decode(errors='replace') if isinstance(text, bytes) else text}"
