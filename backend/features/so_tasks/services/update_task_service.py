"""UC-03: change a task and its steps; only what changes needs the right to edit (BR-08, BR-42 .. BR-48).
With ``email``: keep, test or send the mail its step stands for (BR-61, BR-62)."""

import datetime as dt
from collections.abc import Sequence
from uuid import uuid4

from backend.core.base import BaseService, ensure_unchanged, exclusive_on
from backend.core.mail import AppMailer, MailMessage, SendAs
from backend.features.so_tasks.builders.email_builders import MailContentBuilder
from backend.features.so_tasks.builders.task_builders import TaskValuesBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.email_business import EmailBusiness, EmailSentRule
from backend.features.so_tasks.business.schedule_business import ScheduleBusiness
from backend.features.so_tasks.business.step_business import StepBusiness
from backend.features.so_tasks.business.task_edit_business import TaskEditBusiness
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.email_dto import EmailActionDTO
from backend.features.so_tasks.dto.task_dto import UpdateTaskRequest
from backend.features.so_tasks.exceptions import EmailNotSentError, NoMailboxError
from backend.features.so_tasks.models.checks import EmailTyped, PartMove, StepChanges, StepValues
from backend.features.so_tasks.models.emails import FilledMail, MailPart, PeriodEmail
from backend.features.so_tasks.models.entities import Task, TaskNote
from backend.features.so_tasks.models.enums import EmailAction
from backend.features.so_tasks.models.views import Draft, StepSaving
from backend.features.so_tasks.repositories.master_repositories import PeriodEmailRepository
from backend.features.so_tasks.repositories.task_repositories import (
    DateChangeRepository,
    TaskNoteRepository,
    TaskRepository,
    TaskStepRepository,
)
from backend.features.so_tasks.repositories.workspace_data import BOARD_TABLES, load_workspace, moment_on, vietnam_today


class UpdateTaskService(BaseService[UpdateTaskRequest, MessageResponse]):
    def __init__(self, today: dt.date | None = None, mailer: AppMailer | None = None) -> None:
        self.today = today or vietnam_today()
        self._mailer = mailer

    def execute(self, request: UpdateTaskRequest) -> MessageResponse:
        if request.email is not None:
            # BR-62 two people press "Gửi" at once, maybe on two replicas: the second one finds the mail sent
            with exclusive_on(PeriodEmailRepository):
                return self._email(request.task_id, request.email)
        with exclusive_on(*BOARD_TABLES):
            return self._change(request)

    def _change(self, request: UpdateTaskRequest) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        business = TaskEditBusiness(board)
        task = board.task_or_raise(request.task_id)
        ensure_unchanged(request.data_stamp, [task])
        ensure_unchanged(request.steps_stamp, board.steps_of(task.id))
        values = business.settled(task, TaskValuesBuilder(request).build())
        changed = business.changed(task, values)
        steps = StepChanges(
            edits=[StepValues(**s.model_dump()) for s in request.steps],
            removed=request.removed_steps,
            done=request.steps_done,
        )
        has_steps = steps != StepChanges()
        rights = business.rights(task, changed)
        board.ensure_editable(task, rights | {"steps"} if has_steps else rights)
        business.raise_if_any(business.violations(values, changed, task))
        now = moment_on(self.today)
        new = business.given(business.edited(task, values), task, now) if changed else task
        if changed:
            business.ensure_reason(new, changed, request.reason)
        saving = StepBusiness(board).change(new, steps, now) if has_steps else None
        started = StepBusiness(board).started(new, steps)
        draft = Draft(
            tasks={task.id: started or new} if changed or started else {},
            steps={s.id: s for s in saving.saved} if saving else {},
            removed_steps=saving.removed if saving else [],
        )
        ScheduleBusiness(board).ensure_reasons(draft, request.reason)
        moves = [PartMove(**m.model_dump()) for m in request.adjustments]
        draft = ScheduleBusiness(board).settled(draft, moves, request.reason, allow_clash=request.allow_clash)
        batch = uuid4().hex
        history = ScheduleBusiness(board).draft_history(draft, reason=request.reason, at=now, batch=batch)
        if draft.steps:
            TaskStepRepository().save_many(draft.steps.values())
        if draft.tasks:
            TaskRepository().save_many(draft.tasks.values())
        if history:
            DateChangeRepository().save_many(history)
        if saving is not None:
            self._save_steps(board, task, saving)
        self.logger.info("UC-03 task %s by %s: changed %s", task.id, board.viewer.username, sorted(changed))
        return MessageResponse(message="Đã lưu thay đổi.", count=1 if changed or has_steps else 0)

    # ---- the mail of the task (BR-61, BR-62) ----
    def _email(self, task_id: str, asked: EmailActionDTO) -> MessageResponse:
        board = BoardBusiness(load_workspace(), self.current_user, self.today)
        business, task = EmailBusiness(board), board.task_or_raise(task_id)
        step = business.step_or_raise(task)
        business.ensure_sender(task, step)
        now = moment_on(self.today)
        email = business.current(step)
        EmailSentRule().check((email, now.tzinfo))
        ensure_unchanged(asked.data_stamp, [board.emails.get(step.email_id)])
        if asked.action == EmailAction.RESET:
            PeriodEmailRepository().save(business.reset(email))
            return MessageResponse(message="Đã lấy lại nội dung của mẫu.", count=1)
        typed = asked.model_dump(exclude={"action", "confirmed", "parts", "data_stamp"})
        parts = [MailPart(**p.model_dump(exclude_none=True)) for p in asked.parts]
        email = business.typed(email, EmailTyped(**typed, parts=parts))
        if asked.action == EmailAction.DRAFT:
            PeriodEmailRepository().save(email)
            return MessageResponse(message="Đã lưu nháp email.", count=1)
        if asked.action == EmailAction.TEST:
            template = business.template_or_raise(email.template_id)
            address = business.own_address(board.viewer, self._mailbox())
            mail = business.filled(template, email, max(email.step_date, self.today))
            self._send(mail, [address], subject=f"[Gửi thử] {mail.subject_text}")
            return MessageResponse(message=f"Đã gửi thử tới {address}.", count=1)
        mail = business.ready(email) if asked.action == EmailAction.SEND else None
        if mail is not None:
            self._mailbox()
        if not asked.confirmed:
            business.ensure_confirmed(email, mail)
        if mail is not None:
            self._send(mail, mail.to, mail.cc)
        return self._finish(board, email, mail, now)

    def _finish(
        self, board: BoardBusiness, email: PeriodEmail, mail: FilledMail | None, now: dt.datetime
    ) -> MessageResponse:
        """First of all that it was sent: whatever fails after it, nobody can send it twice."""
        sent, _, _ = EmailBusiness(board).finished(email, mail, now)
        PeriodEmailRepository().save(sent)
        with exclusive_on(*BOARD_TABLES):  # the steps as they are now: sending took a while
            board = BoardBusiness(load_workspace(), self.current_user, self.today)
            _, draft, notes = EmailBusiness(board).finished(email, mail, now)
            draft = ScheduleBusiness(board).followed(draft)
            TaskStepRepository().save_many(draft.steps.values())
            if draft.tasks:
                TaskRepository().save_many(draft.tasks.values())
        TaskNoteRepository().save_many(notes)
        self.logger.info("UC-03 mail %s %s by %s: %s steps", sent.id, sent.status, board.viewer.username, len(notes))
        what = "Đã gửi email." if mail else "Đã đánh dấu email gửi bằng Outlook."
        return MessageResponse(message=f"{what} Xong bước gửi email của {len(notes)} việc.", count=len(notes))

    def _mailbox(self) -> str:
        """The address of the person's own mailbox."""
        account = (self._mailer or self.mailer).accounts.own()
        if account is None:
            raise NoMailboxError()
        return account.address

    def _send(self, mail: FilledMail, to: list[str], cc: Sequence[str] = (), subject: str = "") -> None:
        message = MailMessage(
            to=to, cc=cc, subject=subject or mail.subject_text, content=MailContentBuilder(mail).build()
        )
        try:
            (self._mailer or self.mailer).send(message, send_as=SendAs.USER)
        except Exception as exc:
            self.logger.exception("UC-03 mail not sent")
            raise EmailNotSentError() from exc

    def _save_steps(self, board: BoardBusiness, task: Task, saving: StepSaving) -> None:
        """The removed steps, and what the ticks write in the progress log (BR-43)."""
        repository = TaskStepRepository()
        for step_id in saving.removed:
            repository.delete(step_id)
        if saving.lines:
            TaskNoteRepository().save_many(
                TaskNote(
                    task_id=task.id,
                    author=board.viewer.name,
                    author_username=board.viewer.username,
                    written_at=moment_on(self.today),
                    content=line,
                    is_auto=True,
                )
                for line in saving.lines
            )
        self.logger.info("UC-03 task %s: %s steps saved, %s removed", task.id, len(saving.saved), len(saving.removed))
