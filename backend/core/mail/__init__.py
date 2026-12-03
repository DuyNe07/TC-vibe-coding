"""Send e-mail through the company mail server (Outlook / Exchange). Features use ONLY ``self.mailer`` (services),
``MailMessage``, ``MailContent`` and ``SendAs``; the rest is the framework's (mailboxes, the UI that saves them).

    smtp.py      infrastructure: one mail -> the SMTP server, always ending with "Email tự động từ app <link>"
    accounts.py  application: the stored mailboxes (per user / per app), passwords encrypted
    mailer.py    application: an app sends, the framework picks the mailbox and the app's link
"""

from backend.core.exceptions import MailError
from backend.core.mail.accounts import MailAccount, MailAccountKind, MailAccountManager
from backend.core.mail.mailer import AppMailer, SendAs, app_link, base_url, send_test
from backend.core.mail.message import MAIL_TABLE_MAX_ROWS, MailContent, MailMessage
from backend.core.mail.smtp import MailCredentials, SmtpMailSender

__all__ = [
    "MAIL_TABLE_MAX_ROWS",
    "AppMailer",
    "MailAccount",
    "MailAccountKind",
    "MailAccountManager",
    "MailContent",
    "MailCredentials",
    "MailError",
    "MailMessage",
    "SendAs",
    "SmtpMailSender",
    "app_link",
    "base_url",
    "send_test",
]
