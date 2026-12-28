"""Prepared mails (sections 4.11, 4.12): the template, and the mail of one period that several tasks share (BR-61)."""

import datetime as dt
from uuid import uuid4

from pydantic import ConfigDict, Field

from backend.core.base import BaseEntity, BaseValueObject
from backend.features.so_tasks.models.enums import EmailStatus, MailPartKind, RunKind

# BR-60 written in brackets, filled in by the app
AUTO_FIELDS = (
    "ngày gửi",
    "hạn phản hồi",
    "ngày làm việc đầu tháng sau",
    "tháng này",
    "tháng sau",
    "tuần này",
)


class MailPart(BaseValueObject):
    """One piece of a mail. ``id`` stays the same when parts move: what is typed for a period hangs on it."""

    id: str = Field(default_factory=lambda: uuid4().hex[:8])
    kind: MailPartKind
    text: str = ""  # heading, paragraph, or the name shown for a link
    columns: list[str] = []  # of a table
    address: str = ""  # of a link


class TextRun(BaseValueObject):
    model_config = ConfigDict(str_strip_whitespace=False)  # the blank next to a date belongs to the mail

    text: str
    kind: RunKind = RunKind.PLAIN


class MailBlock(BaseValueObject):
    """One part with its fields filled in."""

    kind: MailPartKind
    runs: list[TextRun] = []
    columns: list[str] = []
    rows: list[list[str]] = []
    address: str = ""

    @property
    def text(self) -> str:
        return "".join(run.text for run in self.runs)


class FilledMail(BaseValueObject):
    """A mail as it is shown, and as it goes out."""

    to: list[str] = []
    cc: list[str] = []
    subject: list[TextRun] = []
    blocks: list[MailBlock] = []

    @property
    def subject_text(self) -> str:
        return "".join(run.text for run in self.subject)


class EmailTemplate(BaseEntity):
    name: str = Field(min_length=3, max_length=100)
    to: list[str]
    cc: list[str] = []
    subject: str = Field(min_length=1, max_length=200)
    parts: list[MailPart]
    reply_days: int = Field(default=1, ge=1, le=20)
    is_active: bool = True
    created_by: str = ""  # username
    created_by_name: str = ""


class PeriodEmail(BaseEntity):
    """Its id is the ``email_id`` of the steps that send it. None = as in the template."""

    template_id: str
    step_date: dt.date
    to: list[str] | None = None
    cc: list[str] | None = None
    subject: str | None = None
    parts: list[MailPart] | None = None
    values: dict[str, str] = {}  # name of the field, lower case -> what was typed
    tables: dict[str, list[list[str]]] = {}  # id of the part -> rows
    links: dict[str, str] = {}  # id of the part -> address
    status: EmailStatus = EmailStatus.TODO
    sent_by: str = ""  # name shown on screen
    sent_at: dt.datetime | None = None
    sent_content: FilledMail | None = None  # empty when it went out by Outlook

    @property
    def is_sent(self) -> bool:
        return self.status != EmailStatus.TODO

    @property
    def is_edited(self) -> bool:
        return any(value is not None for value in (self.to, self.cc, self.subject, self.parts))
