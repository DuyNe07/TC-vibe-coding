"""Prepared mails -> what the screens show, and the content that is really sent."""

from backend.core.base import BaseBuilder, stamp_of
from backend.core.mail import MailContent
from backend.features.so_tasks.dto.email_dto import EmailFieldDTO, EmailTemplateDTO, TaskEmailDTO
from backend.features.so_tasks.models.emails import FilledMail
from backend.features.so_tasks.models.enums import MailPartKind
from backend.features.so_tasks.models.views import TaskEmailView, TemplateView


class MailContentBuilder(BaseBuilder[MailContent]):
    def __init__(self, mail: FilledMail) -> None:
        self.mail = mail

    def build(self) -> MailContent:
        content = MailContent()
        for block in self.mail.blocks:
            if block.kind == MailPartKind.HEADING:
                content.add_heading(block.text)
            elif block.kind == MailPartKind.TABLE:
                rows = block.rows or [[""] * len(block.columns)]  # a test before anything was typed
                content.add_table([dict(zip(block.columns, row, strict=True)) for row in rows])
            elif block.kind == MailPartKind.LINK and block.address:
                content.add_link(block.text, block.address)
            else:
                content.add_paragraph(block.text)
        return content


class EmailTemplateBuilder(BaseBuilder[EmailTemplateDTO]):
    def __init__(self, view: TemplateView) -> None:
        self.view = view

    def build(self) -> EmailTemplateDTO:
        fields = {"id", "name", "to", "cc", "subject", "parts", "reply_days", "is_active", "created_by_name"}
        return EmailTemplateDTO(
            **self.view.template.model_dump(include=fields),
            **self.view.model_dump(exclude={"template"}),
            data_stamp=stamp_of([self.view.template]),
        )


class TaskEmailBuilder(BaseBuilder[TaskEmailDTO]):
    def __init__(self, view: TaskEmailView) -> None:
        self.view = view

    def build(self) -> TaskEmailDTO:
        return TaskEmailDTO(
            **self.view.model_dump(exclude={"fields"}),
            fields=[EmailFieldDTO(name=name, value=value) for name, value in self.view.fields],
        )
