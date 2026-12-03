"""Mail (backend/core/mail): the SMTP layer with a fake server (no network), the stored mailboxes, the choice of
the mailbox per app / per user, and the screens that save them."""

import smtplib
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from backend.core import migrate
from backend.core.base import BaseRequestDTO, BaseResponseDTO, BaseService, FileDownloadDTO, MimeType
from backend.core.config import get_settings
from backend.core.current_user import CurrentUser, set_current_user
from backend.core.exceptions import ConfigurationError, InvalidInputError, MailError, PermissionDeniedError
from backend.core.mail import (
    MAIL_TABLE_MAX_ROWS,
    AppMailer,
    MailAccountManager,
    MailContent,
    MailCredentials,
    MailMessage,
    SendAs,
    SmtpMailSender,
    app_link,
)
from backend.core.mail.accounts import MailAccountRepository

APP = "sample_product_import"  # a registered app: /aiteam-sample-product-import
LINK = "http://localhost:8501/aiteam-sample-product-import"
BOX = MailCredentials("Bao.Cao@congty.vn", "s3cret-pw", display_name="Báo cáo")


class FakeSmtp:
    def __init__(self, fail: Exception | None = None) -> None:
        self.fail = fail
        self.logins: list[tuple[str, str]] = []
        self.sent: list[Any] = []

    def __call__(self, settings: Any) -> "FakeSmtp":
        return self

    def __enter__(self) -> "FakeSmtp":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    def login(self, username: str, password: str) -> None:
        if self.fail:
            raise self.fail
        self.logins.append((username, password))

    def send_message(self, mail: Any) -> None:
        self.sent.append(mail)


@pytest.fixture(autouse=True)
def _mail_settings(monkeypatch):
    values = {"mail_host": "mail.test", "mail_secret_key": "", "public_url": "", "mail_allowed_domains": ""}
    for name, value in values.items():  # the developer's .env never shapes a test
        monkeypatch.setattr(get_settings(), name, value)
    yield
    set_current_user(None)


def _body(mail: Any, subtype: str) -> str:
    return mail.get_body((subtype,)).get_content()


# ---- infrastructure: one mail -> the server ----
def test_every_mail_ends_with_the_app_link_in_text_and_html() -> None:
    server = FakeSmtp()
    content = MailContent().add_heading("Báo cáo").add_paragraph("<b>x</b>").add_table([{"Mã": "A1", "SL": 5}])
    excel = FileDownloadDTO(filename="bao-cao.xlsx", content=b"xlsx", mime_type=MimeType.XLSX)
    message = MailMessage(
        to=["An@congty.vn", "an@congty.vn"], cc=["b@congty.vn"], bcc=["c@congty.vn"],
        subject="Báo cáo\r\nBcc: hacker@x.com", content=content, attachments=[excel],
    )  # fmt: skip
    SmtpMailSender(server).send(BOX, message, LINK)

    assert server.logins == [("Bao.Cao@congty.vn", "s3cret-pw")]
    mail = server.sent[0]
    assert mail["From"] == "Báo cáo <bao.cao@congty.vn>" and mail["To"] == "an@congty.vn", "cleaned, no duplicate"
    assert mail["Cc"] == "b@congty.vn" and mail["Bcc"] == "c@congty.vn"
    assert mail["Subject"] == "Báo cáo Bcc: hacker@x.com", "a line break can not add a header"
    assert _body(mail, "plain").rstrip().splitlines()[-1] == f"Email tự động từ app {LINK}"
    html = _body(mail, "html")
    assert html.rstrip().endswith(f'Email tự động từ app <a href="{LINK}">{LINK}</a></p></body></html>')
    assert "&lt;b&gt;x&lt;/b&gt;" in html and "<td" in html, "data is escaped, the table is real HTML"
    assert [part.get_filename() for part in mail.iter_attachments()] == ["bao-cao.xlsx"]


def test_plain_text_mail_gets_the_footer_too() -> None:
    server = FakeSmtp()
    SmtpMailSender(server).send(BOX, MailMessage(to="a@congty.vn", subject="S", content="Xin chào"), LINK)
    assert server.sent[0]["To"] == "a@congty.vn", "one address given as a string is one recipient"
    assert server.sent[0].get_content().rstrip() == f"Xin chào\n\nEmail tự động từ app {LINK}"


def test_table_in_a_mail_is_capped() -> None:
    content = MailContent().add_table([{"n": i} for i in range(MAIL_TABLE_MAX_ROWS + 7)])
    assert content.to_html().count("<td") == MAIL_TABLE_MAX_ROWS
    assert "còn 7 dòng nữa" in content.to_text() and "còn 7 dòng nữa" in content.to_html()


@pytest.mark.parametrize(
    ("message", "setting", "expected"),
    [
        (MailMessage(to=[], subject="S"), {}, "no recipient"),
        (MailMessage(to=["a@congty.vn"], subject=" "), {}, "no subject"),
        (MailMessage(to=["not-an-address"], subject="S"), {}, "not a valid e-mail"),
        (MailMessage(to=["a@congty.vn", "b@congty.vn"], subject="S"), {"mail_max_recipients": 1}, "limit of 1"),
        (MailMessage(to=["a@congty.vn"], cc=["x@gmail.com"], subject="S"), {"mail_allowed_domains": "congty.vn"}, "x@gmail.com"),
        (MailMessage(to=["a@congty.vn"], subject="S"), {"mail_host": ""}, "APP_MAIL_HOST"),
        (
            MailMessage(to=["a@congty.vn"], subject="S", attachments=[FileDownloadDTO(filename="f", content=b"x" * 2_000_000)]),
            {"mail_max_attachment_mb": 1},
            "attachments",
        ),
    ],
)  # fmt: skip
def test_a_bad_mail_is_refused_before_the_server_is_contacted(monkeypatch, message, setting, expected) -> None:
    for name, value in setting.items():
        monkeypatch.setattr(get_settings(), name, value)
    server = FakeSmtp()
    with pytest.raises(MailError, match=expected):
        SmtpMailSender(server).send(BOX, message, LINK)
    assert not server.logins and not server.sent


@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        (smtplib.SMTPAuthenticationError(535, b"5.7.3 Authentication unsuccessful"), "refused the login"),
        (TimeoutError("timed out"), "Cannot reach the mail server mail.test:587"),
        (smtplib.SMTPDataError(552, b"too big"), "552 too big"),
    ],
)
def test_server_failures_become_mail_errors_without_the_password(failure, expected) -> None:
    with pytest.raises(MailError, match=expected) as error:
        SmtpMailSender(FakeSmtp(failure)).send(BOX, MailMessage(to=["a@congty.vn"], subject="S"), LINK)
    assert "s3cret-pw" not in error.value.message and "s3cret-pw" not in repr(BOX)


# ---- application: stored mailboxes ----
def test_a_user_saves_only_their_own_mailbox_and_the_password_is_encrypted() -> None:
    manager = MailAccountManager()
    with pytest.raises(PermissionDeniedError):
        manager.save_own("an@congty.vn", "pw")  # nobody logged in
    set_current_user(CurrentUser("An", "Nguyễn An"))
    with pytest.raises(InvalidInputError):
        manager.save_own("an@congty.vn", "")
    saved = manager.save_own(" An@Congty.vn ", "pw-an")
    assert (saved.address, saved.display_name) == ("an@congty.vn", "Nguyễn An")
    assert "pw-an" not in saved.secret and "pw-an" not in repr(saved)
    assert manager.credentials(saved).password == "pw-an"
    manager.save_own("an@congty.vn", "pw-new")
    assert MailAccountRepository().count() == 1, "saving again replaces the user's mailbox"
    assert manager.credentials(manager.own()).password == "pw-new"

    set_current_user(CurrentUser("binh"))
    assert manager.own() is None, "another user never gets An's mailbox"
    set_current_user(CurrentUser("An"))
    manager.delete_own()
    assert manager.own() is None, "removed"
    assert [a.secret for a in MailAccountRepository().list_deleted()] == [""], "soft delete, without the password"


def test_each_installation_reads_only_mailboxes_saved_with_its_own_key(monkeypatch) -> None:
    set_current_user(CurrentUser("an"))
    manager = MailAccountManager()
    laptop = manager.save_own("an@congty.vn", "pw-laptop")
    assert (get_settings().data_dir / "mail.key").is_file(), "no APP_MAIL_SECRET_KEY: a key file is generated"

    monkeypatch.setattr(get_settings(), "mail_secret_key", "the-server-key")  # same database, another installation
    assert manager.own() is None, "the server does not see the laptop's mailbox"
    with pytest.raises(MailError, match="enter the mailbox and its password again"):
        manager.credentials(laptop)
    manager.save_own("an@congty.vn", "pw-server")
    assert manager.credentials(manager.own()).password == "pw-server"

    monkeypatch.setattr(get_settings(), "mail_secret_key", "")
    assert manager.credentials(manager.own()).password == "pw-laptop", "and it did not overwrite the laptop's row"


def test_only_an_administrator_of_the_app_manages_its_mailbox() -> None:
    manager = MailAccountManager()
    set_current_user(CurrentUser("an", permissions=frozenset({APP})))
    with pytest.raises(PermissionDeniedError):
        manager.save_for_app(APP, "bc@congty.vn", "pw")
    set_current_user(CurrentUser("scoped", is_admin=True, admin_scoped=True))  # an admin without this app
    with pytest.raises(PermissionDeniedError):
        manager.save_for_app(APP, "bc@congty.vn", "pw")
    set_current_user(CurrentUser("u-admin", is_admin=True))
    with pytest.raises(ConfigurationError):
        manager.save_for_app("not_an_app", "bc@congty.vn", "pw")
    manager.save_for_app(APP, "bc@congty.vn", "pw", display_name="Báo cáo")
    assert manager.of_app(APP).address == "bc@congty.vn"
    manager.delete_for_app(APP)
    assert manager.of_app(APP) is None


# ---- application: an app sends ----
def test_app_mailer_uses_the_app_mailbox_else_the_logged_in_user() -> None:
    server = FakeSmtp()
    mailer = AppMailer(APP, sender=SmtpMailSender(server))
    message = MailMessage(to=["sep@congty.vn"], subject="Báo cáo", content="Nội dung")
    set_current_user(CurrentUser("an", "Nguyễn An"))
    with pytest.raises(MailError, match="Email của tôi"):
        mailer.send(message)
    MailAccountManager().save_own("an@congty.vn", "pw-an")
    mailer.send(message)  # local style: no app mailbox -> under the user's name
    with pytest.raises(MailError, match="Email ứng dụng"):
        mailer.send(message, SendAs.APP)

    set_current_user(None)  # system code may save the app's mailbox
    MailAccountManager().save_for_app(APP, "bao-cao@congty.vn", "pw-app", display_name="Báo cáo SX")
    set_current_user(CurrentUser("an", "Nguyễn An"))
    mailer.send(message)  # server style: the app's own mailbox wins
    mailer.send(message, SendAs.USER)

    assert server.logins == [("an@congty.vn", "pw-an"), ("bao-cao@congty.vn", "pw-app"), ("an@congty.vn", "pw-an")]
    assert [m["From"] for m in server.sent][:2] == ["Nguyễn An <an@congty.vn>", "Báo cáo SX <bao-cao@congty.vn>"]
    assert all(m.get_content().rstrip().endswith(f"Email tự động từ app {LINK}") for m in server.sent)
    with pytest.raises(ConfigurationError):
        AppMailer("not_an_app", sender=SmtpMailSender(server)).send(message)


def test_the_link_follows_the_browser_address_unless_a_public_url_is_set(monkeypatch) -> None:
    assert app_link(APP) == LINK
    set_current_user(CurrentUser("an", origin="http://172.22.0.5:8600"))  # set by the UI from the browser address
    assert app_link(APP) == "http://172.22.0.5:8600/aiteam-sample-product-import"
    monkeypatch.setattr(get_settings(), "public_url", "http://tc-apps.congty.vn/")
    assert app_link(APP) == "http://tc-apps.congty.vn/aiteam-sample-product-import"


def test_a_service_mails_for_its_own_app() -> None:
    class Ask(BaseRequestDTO):
        pass

    class Done(BaseResponseDTO):
        pass

    class NotifyService(BaseService[Ask, Done]):
        def execute(self, request: Ask) -> Done:
            return Done()

    with pytest.raises(ConfigurationError):
        _ = NotifyService().mailer  # not a service of a feature
    NotifyService.__module__ = f"backend.features.{APP}.services.notify_service"
    assert NotifyService().mailer.feature_key == APP


def test_mail_table_has_its_own_migration_chain() -> None:
    assert "core_mail: trống -> 0001" in migrate.upgrade()
    assert migrate.pending() == {}
    set_current_user(CurrentUser("an"))
    MailAccountManager().save_own("an@congty.vn", "pw")  # the table of the revision is the repository's table


# ---- the screens that save a mailbox ----
def test_user_saves_their_mailbox_from_the_sidebar_dialog() -> None:
    def dialog() -> None:
        from backend.core.current_user import CurrentUser, set_current_user
        from frontend.core.mail_settings import own_mail_dialog

        set_current_user(CurrentUser("an", "Nguyễn An"))
        own_mail_dialog()

    app = AppTest.from_function(dialog, default_timeout=60)
    app.run()
    assert not app.exception and [b.label for b in app.button] == ["Lưu hộp thư"], "no mailbox yet: only the form"
    app.text_input[0].input("an@congty.vn")
    app.text_input[1].input("pw-an")
    app.button[0].click().run()
    assert not app.exception and not app.error, [e.value for e in [*app.exception, *app.error]]
    set_current_user(CurrentUser("an"))
    assert MailAccountManager().credentials(MailAccountManager().own()).password == "pw-an"
    assert [b.label for b in app.button] == ["Lưu hộp thư", "Gửi thử cho tôi", "Xoá hộp thư"]
