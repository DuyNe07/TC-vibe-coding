"""E-mail of the app (extension 2026-12-03, 4.36..4.38, BR-148..BR-158).

- ``RecipientEmail`` 4.36: the address of one user; ``EmailPreference`` 4.37: an e-mail type a user switched off.
- ``MailNotice``: what one e-mail says (decided by ``EmailBusiness``), rendered by ``mail_content``.
- ``Outgoing``: a notice with its resolved recipients (BR-149); ``EmailLog`` 4.38: what was sent or tried.
"""

from datetime import datetime
from enum import StrEnum
from typing import Final

from pydantic import Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.core.mail import MailContent


class EmailType(StrEnum):
    """BR-148: the 14 kinds of e-mail."""

    COSTSHEET_WAITING = "E-01"
    COSTSHEET_DECIDED = "E-02"
    JOB_WAITING = "E-03"
    JOB_DECIDED = "E-04"
    DEPARTMENT_REJECTED = "E-05"
    SALES_REQUEST = "E-06"
    QUOTE_REQUEST_NEW = "E-07"
    QUOTE_REQUEST_ANSWERED = "E-08"
    QUOTES_WAITING = "E-09"
    QUOTES_DECIDED = "E-10"
    PRICE_LIST_NEW = "E-11"
    REVENUE_REPORT = "E-12"
    MORNING_TASKS = "E-13"
    MANUAL = "E-14"


COPY_TYPE: Final = EmailType.COSTSHEET_WAITING  # BR-191: the preference row "copy when I submit"
EMAIL_TYPE_LABELS: Final = {
    EmailType.COSTSHEET_WAITING: "Costsheet chờ duyệt",
    EmailType.COSTSHEET_DECIDED: "Costsheet đã duyệt / bị trả lại",
    EmailType.JOB_WAITING: "Phiếu gia công chờ duyệt",
    EmailType.JOB_DECIDED: "Phiếu gia công đã duyệt / bị trả lại",
    EmailType.DEPARTMENT_REJECTED: "Ngành từ chối giá",
    EmailType.SALES_REQUEST: "Ngành gửi yêu cầu Sales",
    EmailType.QUOTE_REQUEST_NEW: "Yêu cầu báo giá mới",
    EmailType.QUOTE_REQUEST_ANSWERED: "Yêu cầu báo giá có kết quả",
    EmailType.QUOTES_WAITING: "Báo giá chờ duyệt",
    EmailType.QUOTES_DECIDED: "Báo giá đã duyệt / bị trả lại",
    EmailType.PRICE_LIST_NEW: "Bảng đơn giá hóa chất mới",
    EmailType.REVENUE_REPORT: "Báo cáo doanh thu ngành",
    EmailType.MORNING_TASKS: "Việc chờ tôi buổi sáng",
    EmailType.MANUAL: "Gửi email bằng tay",
}
# 4.37: the types a user may switch off (E-14 is chosen by the sender, BR-149)
SWITCHABLE_TYPES: Final = tuple(t for t in EmailType if t != EmailType.MANUAL)


class EmailStatus(StrEnum):
    SENT = "Đã gửi"
    FAILED = "Không gửi được"
    NO_RECIPIENT = "Không có người nhận"


SUBJECT_PREFIX: Final = "[Tính giá vải dệt]"
SEPARATOR: Final = "────────────────────────────────────────"  # BR-180 between the English and the Vietnamese part
MAIL_WORDS: Final = ("Lời nhắn", "Thông tin", "Giá trị", "Lý do")  # fixed words of the body (BR-151)
AUTO_SENDER: Final = "Lịch tự động"
APP_MAILBOX: Final = "Hộp thư chung"


class RecipientEmail(BaseEntity):
    """4.36 the company e-mail address of one user of the app."""

    username: str
    display_name: str = ""
    email: str
    updated_by: str = ""
    updated_by_name: str = ""


class EmailPreference(BaseEntity):
    """4.37 one e-mail type a user switched off (no row = the type is received). BR-191 (2026-12-14): a row of type
    E-01 with ``enabled`` = "send me a copy of E-01 / E-03 when I submit" (no row = no copy)."""

    username: str
    email_type: EmailType
    enabled: bool = False


class RevenueRecipients(BaseEntity):
    """4.42 (2026-12-28) who gets the revenue report of one department (no row = by role, BR-226)."""

    department: str
    to_users: list[str] = Field(default_factory=list)  # usernames
    to_addresses: list[str] = Field(default_factory=list)
    cc_users: list[str] = Field(default_factory=list)
    cc_addresses: list[str] = Field(default_factory=list)
    updated_by: str = ""
    updated_by_name: str = ""


class ReportRecipient(BaseValueObject):
    """One line of the window "Email sẽ gửi cho" (BR-227). ``note`` = why the person can not be chosen."""

    key: str  # "u:<username>" or "a:<address>"
    name: str
    email: str = ""
    cc: bool = False
    me: bool = False
    checked: bool = True
    note: str = ""


class AppUser(BaseValueObject):
    """A user of the app with the roles granted on /admin (no automatic role for administrators)."""

    username: str
    display_name: str = ""
    roles: tuple[str, ...] = ()


class AddressBook(BaseValueObject):
    """Who may receive what: the users with roles, their addresses (4.36) and the types they switched off (4.37)."""

    users: tuple[AppUser, ...] = ()
    emails: dict[str, str] = Field(default_factory=dict)  # lower-case username -> address
    names: dict[str, str] = Field(default_factory=dict)  # lower-case username -> name (users + saved addresses)
    disabled: frozenset[tuple[str, str]] = frozenset()  # (lower-case username, email type value)
    copy_on_submit: frozenset[str] = frozenset()  # BR-191: lower-case usernames who want a copy when they submit


class NoticeFact(BaseValueObject):
    label: str
    value: str


class MailNotice(BaseValueObject):
    """BR-151 what one e-mail says. ``link_slug`` = page of the app the link opens ("" = landing page),
    ``link_params`` = what that page opens (e.g. {"costsheet": "<id>"})."""

    email_type: EmailType
    subject: str
    intro: str
    facts: tuple[NoticeFact, ...] = ()
    reason_label: str = ""
    reason: str = ""
    table_title: str = ""
    table: tuple[dict[str, str], ...] = ()
    extra_tables: tuple[tuple[str, tuple[dict[str, str], ...]], ...] = ()
    message: str = ""  # typed by the sender (E-14)
    link_label: str = "Mở trong ứng dụng"
    link_slug: str = ""
    link_params: dict[str, str] = Field(default_factory=dict)
    doc_type: str = ""
    doc_no: str = ""
    version: int | None = None

    words: dict[str, str] = Field(default_factory=dict)  # BR-180: the fixed words of the body in another language
    english: "MailNotice | None" = None  # BR-180: the English part shown above the Vietnamese one (E-01..E-05)
    signature: tuple[str, ...] = ()  # BR-193 (2026-12-14, E-03 only): lines signed once at the very end

    def mail_content(self, greeting: str, url: str, greeting_en: str = "Dear Sir/Madam,") -> MailContent:
        """BR-151 the body: greeting, one sentence, the main facts, the reason, tables, the link. BR-180: with an
        English part, that part comes first, then a line, then the Vietnamese part. BR-193: the signature last."""
        content = MailContent()
        if self.english is not None:
            self.english.fill(content, greeting_en, url)
            content.add_paragraph(SEPARATOR)
        self.fill(content, greeting, url)
        for line in self.signature:
            content.add_paragraph(line)
        return content

    def fill(self, content: MailContent, greeting: str, url: str) -> MailContent:
        def word(text: str) -> str:
            return self.words.get(text, text)

        content.add_paragraph(greeting).add_paragraph(self.intro)
        if self.message:
            content.add_paragraph(f"{word('Lời nhắn')}: {self.message}")
        if self.facts:
            content.add_table([{word("Thông tin"): f.label, word("Giá trị"): f.value} for f in self.facts])
        if self.reason:
            content.add_paragraph(f"{self.reason_label or word('Lý do')}: {self.reason}")
        for title, rows in ((self.table_title, self.table), *self.extra_tables):
            if rows:
                if title:
                    content.add_heading(title)
                content.add_table(list(rows))
        if url:
            content.add_link(self.link_label, url)
        return content


class Outgoing(BaseValueObject):
    """A notice with its recipients after BR-149 (``skipped``: "<name> (<lý do>)")."""

    notice: MailNotice
    to: tuple[str, ...] = ()
    to_names: tuple[str, ...] = ()
    cc: tuple[str, ...] = ()
    skipped: tuple[str, ...] = ()
    to_users: tuple[str, ...] = ()  # usernames the e-mail was meant for (BR-157 recomputes from them)
    sent_by: str = ""
    sent_by_name: str = ""
    strict: bool = False  # E-14: the mail is the use case itself, a failure is an error (UC-94)
    attachment_kind: str = ""  # "F-09" / "F-14" / "F-18": re-created when the mail is sent again (BR-157)
    attachment_ref: dict[str, str] = Field(default_factory=dict)


class EmailLog(BaseEntity):
    """4.38 one e-mail the app sent or tried to send (kept for ever; "Gửi lại" adds a row, BR-157)."""

    sent_at: datetime
    email_type: EmailType
    subject: str
    to: list[str] = Field(default_factory=list)
    to_names: list[str] = Field(default_factory=list)
    cc: list[str] = Field(default_factory=list)
    skipped: list[str] = Field(default_factory=list)
    to_users: list[str] = Field(default_factory=list)
    doc_type: str = ""
    doc_no: str = ""
    version: int | None = None
    attachment: str = ""
    message: str = ""
    status: EmailStatus
    error: str = ""
    sent_by: str = ""
    sent_by_name: str = ""
    sent_from: str = ""
    resend_of: str = ""
    notice: MailNotice | None = None
    attachment_kind: str = ""
    attachment_ref: dict[str, str] = Field(default_factory=dict)


class EmailOutcome(BaseValueObject):
    """What a use case tells the user after it tried to send: ``note`` (green) or ``warning`` (yellow, BR-152)."""

    status: EmailStatus
    count: int = 0
    note: str = ""
    warning: str = ""
    log_id: str = ""


def mail_error_text(error: str, scheduled: bool = False) -> str:
    """BR-150 / BR-152: the reason of a failed mail in plain words (the framework's reasons are technical)."""
    text = error.lower()
    if "no mailbox" in text or "has no mailbox" in text:
        if scheduled:
            return "Chưa có hộp thư chung của ứng dụng."
        return (
            "Chưa có hộp thư để gửi email: nhờ quản trị viên điền hộp thư chung của ứng dụng, hoặc tự điền email "
            'của bạn ở "Email của tôi".'
        )
    if "not configured" in text or "app_mail_host" in text and "set" in text:
        return "Máy này chưa được cài máy chủ email, nhờ IT kiểm tra."
    if "refused the login" in text:
        return "Máy chủ email không nhận địa chỉ hoặc mật khẩu của hộp thư gửi."
    if "allowed domains" in text:
        return "Có người nhận ở ngoài các địa chỉ công ty cho phép."
    if "refused the recipients" in text:
        return "Máy chủ email không nhận địa chỉ người nhận."
    if "cannot reach" in text:
        return "Không kết nối được máy chủ email."
    if "more than the limit" in text and "recipients" in text:
        return "Tối đa 100 người nhận mỗi email."
    if "attachments are" in text:
        return "File đính kèm quá 20 MB."
    if "public_url" in text:
        return "Máy chủ chưa có địa chỉ mở ứng dụng để ghi vào email."
    return f"Máy chủ email báo lỗi ({error})."
