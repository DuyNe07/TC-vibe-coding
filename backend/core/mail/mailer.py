"""Application layer, part 2: an app sends a mail, the framework picks the mailbox and adds the app's link.

In a service of a feature::

    self.mailer.send(MailMessage(to=["an@congty.vn"], subject="Báo cáo ngày", content=content))

Which mailbox (``send_as``):
    AUTO (default)  the app's mailbox when an administrator saved one (app on the server: the app sends in its own
                    name), otherwise the mailbox of the logged-in user (local app: the report goes out under their name)
    USER / APP      force one of the two

A mail is sent inside a use case: one a user triggers (a button) or a ``@scheduled`` one (backend.core.jobs),
which runs with no logged-in user (app mailbox) or as the user who switched it on (their own mailbox).
"""

from enum import StrEnum

from backend.core.apps import app_url_path
from backend.core.config import get_settings
from backend.core.current_user import get_current_user
from backend.core.exceptions import MailError
from backend.core.logger import get_logger
from backend.core.mail.accounts import MailAccount, MailAccountManager
from backend.core.mail.message import MailMessage
from backend.core.mail.smtp import SmtpMailSender

LOCAL_URL = "http://localhost:8501"
_logger = get_logger(__name__)


class SendAs(StrEnum):
    AUTO = "auto"
    USER = "user"
    APP = "app"


def base_url() -> str:
    """Where people open the app: ``APP_PUBLIC_URL``, else the address in the browser of the user who triggers the
    mail (``CurrentUser.origin``, set by the UI), else localhost."""
    user, settings = get_current_user(), get_settings()
    url = settings.public_url or (user.origin if user else "")
    if not url and settings.jobs_enabled:  # a scheduled run has no browser: a localhost link would reach nobody
        raise MailError("APP_PUBLIC_URL is not set: a scheduled mail needs the address people open the app with.")
    return (url or LOCAL_URL).rstrip("/")


def app_link(feature_key: str) -> str:
    return f"{base_url()}/{app_url_path(feature_key)}"


def send_test(account: MailAccount) -> None:
    """Send a short mail from a saved mailbox to itself: proves the address, the password and the server."""
    name = get_settings().name
    message = MailMessage(
        to=[account.address],
        subject=f"Thử gửi email từ {name}",
        content=f"Hộp thư {account.address} đã gửi được email từ {name}.",
    )
    SmtpMailSender().send(MailAccountManager().credentials(account), message, f"{base_url()}/home")


class AppMailer:
    def __init__(
        self, feature_key: str, accounts: MailAccountManager | None = None, sender: SmtpMailSender | None = None
    ) -> None:
        self.feature_key = feature_key
        self.accounts = accounts or MailAccountManager()
        self.sender = sender or SmtpMailSender()

    def send(self, message: MailMessage, send_as: SendAs = SendAs.AUTO) -> None:
        """Send ``message`` from the app's or the logged-in user's mailbox; raises ``MailError`` when it can not."""
        link = app_link(self.feature_key)  # first: an unregistered app never sends
        account = self._account(send_as)
        self.sender.send(self.accounts.credentials(account), message, link)
        _logger.info("App %s sent a mail as %s (%s)", self.feature_key, account.kind.value, account.address)

    def _account(self, send_as: SendAs) -> MailAccount:
        if send_as != SendAs.USER:
            account = self.accounts.of_app(self.feature_key)
            if account is not None:
                return account
            if send_as == SendAs.APP:
                raise MailError(
                    f"App '{self.feature_key}' has no mailbox: an administrator enters it on /admin, "
                    'tab "Email ứng dụng".'
                )
        account = self.accounts.own()
        if account is None and get_current_user() is None:  # a scheduled app job: nobody is logged in
            raise MailError(
                f"App '{self.feature_key}' has no mailbox to send from by itself: an administrator enters it on "
                '/admin, tab "Email ứng dụng".'
            )
        if account is None:
            raise MailError(
                'No mailbox to send from: open "Email của tôi" (left menu, under your name) and enter your company '
                "e-mail and its password, then try again."
            )
        return account
