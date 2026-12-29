"""Prepared mails: the templates (UC-13, UC-14) and the mail of a task (UC-03, UC-08)."""

import datetime as dt

from pydantic import ConfigDict

from backend.core.base import BaseDTO
from backend.features.so_tasks.models.emails import AUTO_FIELDS
from backend.features.so_tasks.models.enums import EmailAction, EmailStatus, MailPartKind, RunKind

__all__ = [
    "AUTO_FIELDS",
    "EmailAction",
    "EmailActionDTO",
    "EmailFieldDTO",
    "EmailStatus",
    "EmailTemplateDTO",
    "EmailTemplateInputDTO",
    "FilledMailDTO",
    "MailBlockDTO",
    "MailPartDTO",
    "MailPartKind",
    "RunKind",
    "TaskEmailDTO",
    "TextRunDTO",
]


class MailPartDTO(BaseDTO):
    id: str | None = None  # None = a new part
    kind: MailPartKind
    text: str = ""
    columns: list[str] = []
    address: str = ""


class TextRunDTO(BaseDTO):
    model_config = ConfigDict(str_strip_whitespace=False)

    text: str
    kind: RunKind


class MailBlockDTO(BaseDTO):
    kind: MailPartKind
    runs: list[TextRunDTO] = []
    columns: list[str] = []
    rows: list[list[str]] = []
    address: str = ""


class FilledMailDTO(BaseDTO):
    """The mail as it goes out."""

    to: list[str]
    cc: list[str]
    subject: list[TextRunDTO]
    blocks: list[MailBlockDTO]


class EmailTemplateDTO(BaseDTO):
    id: str
    name: str
    to: list[str]
    cc: list[str]
    subject: str
    parts: list[MailPartDTO]
    reply_days: int
    is_active: bool
    created_by_name: str
    can_edit: bool
    used_by: int
    preview_day: dt.date
    preview: FilledMailDTO
    data_stamp: str = ""  # goes back with the save request


class EmailTemplateInputDTO(BaseDTO):
    id: str | None = None  # None = a new template
    name: str = ""
    to: str = ""  # as typed: separated by ; , or new lines
    cc: str = ""
    subject: str = ""
    parts: list[MailPartDTO] = []
    reply_days: int = 1
    is_active: bool = True
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class EmailFieldDTO(BaseDTO):
    name: str
    value: str


class TaskEmailDTO(BaseDTO):
    template_name: str
    step_date: dt.date
    titles: list[str]
    status: EmailStatus
    sent_by: str
    sent_at: dt.datetime | None
    can_send: bool
    to: list[str]
    cc: list[str]
    subject: str
    parts: list[MailPartDTO]
    fields: list[EmailFieldDTO]
    tables: dict[str, list[list[str]]]
    links: dict[str, str]
    is_edited: bool
    missing: list[str]
    preview: FilledMailDTO | None
    previous_by: str
    previous_at: dt.datetime | None
    data_stamp: str = ""  # goes back with the save request


class EmailActionDTO(BaseDTO):
    """One button of the part "Email", with everything typed there."""

    action: EmailAction
    confirmed: bool = False  # BR-62 the question before sending was answered with yes
    to: str = ""
    cc: str = ""
    subject: str = ""
    parts: list[MailPartDTO] = []
    values: dict[str, str] = {}
    tables: dict[str, list[list[str]]] = {}
    links: dict[str, str] = {}
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between
