"""UC-18: reminder and team summary mails, 07:30 on working days, from the mailbox of the app (BR-24, BR-52, BR-55, BR-62);
the weekly mail on the first working day of the week (BR-57)."""

import datetime as dt

from backend.core.base import BaseService, EmptyRequest
from backend.core.mail import AppMailer, MailMessage, SendAs
from backend.features.so_tasks.builders.mail_builders import (
    ReminderMailBuilder,
    SummaryMailBuilder,
    WeeklyMailBuilder,
)
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.mail_business import MailBusiness
from backend.features.so_tasks.business.weekly_business import WEEK, WeeklyBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.exceptions import MorningMailError
from backend.features.so_tasks.models.entities import Member
from backend.features.so_tasks.models.enums import TaskGroup
from backend.features.so_tasks.repositories.workspace_data import (
    day_start,
    load_workspace,
    mail_time,
    vietnam_today,
)


class SendMorningMailService(BaseService[EmptyRequest, MessageResponse]):
    def __init__(self, today: dt.date | None = None, mailer: AppMailer | None = None) -> None:
        self.today = today or vietnam_today()
        self._mailer = mailer

    def execute(self, request: EmptyRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        board.ensure_manager()
        business = MailBusiness(board)
        if not business.is_mail_day():
            self.logger.info("UC-18 %s is not a working day: no mail", self.today)
            return MessageResponse(message=f"Ngày {self.today:%d/%m/%Y} không phải ngày làm việc nên không gửi email.")
        since, until = mail_time(business.previous_mail_day()), mail_time(self.today)
        mails = []
        for member in business.reminder_receivers():
            late = business.tasks_of(member, TaskGroup.LATE)
            due_today = business.tasks_of(member, TaskGroup.TODAY)
            more = (
                business.given_to(member, since, until),
                business.clashes_of(member),
                business.pushed_for(member, since, until),
                business.unsent_for(member),
            )
            if late or due_today or any(more):
                mails.append((member, ReminderMailBuilder(member.full_name, self.today, late, due_today, *more)))
        summary = SummaryMailBuilder(self.today, business.people(), business.late_tasks())
        mails += [(member, summary) for member in business.summary_receivers()]
        weekly = WeeklyBusiness(board)
        if weekly.is_mail_day() and (receivers := weekly.receivers()):
            week = WeeklyMailBuilder(weekly.view(day_start(weekly.monday - WEEK), day_start(weekly.monday)))
            mails += [(member, week) for member in receivers]
        sent = sum(self._send(member, builder) for member, builder in mails)
        failed = len(mails) - sent
        self.logger.info("UC-18 %s: %s mails sent, %s failed", self.today, sent, failed)
        if failed and not sent:
            raise MorningMailError()
        message = f"Đã gửi {sent} email." + (f" {failed} email chưa gửi được." if failed else "")
        return MessageResponse(message=message, count=sent)

    def _send(self, member: Member, builder: ReminderMailBuilder | SummaryMailBuilder | WeeklyMailBuilder) -> bool:
        """One wrong address never stops the others: the failure is logged and counted."""
        message = MailMessage(to=[member.email], subject=builder.subject, content=builder.build())
        try:
            (self._mailer or self.mailer).send(message, send_as=SendAs.APP)
        except Exception:
            self.logger.exception("UC-18 mail to member %s failed", member.id)
            return False
        return True
