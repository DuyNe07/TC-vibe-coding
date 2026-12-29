"""Prepared mails: the templates (BR-59), their fields (BR-60), the mail several tasks share (BR-61) and sending it (BR-62)."""

import datetime as dt
import re
from collections.abc import Iterable, Sequence
from typing import TypeVar

from backend.core.base import BaseBusiness, BaseBusinessRule, stamp_of
from backend.core.exceptions import BusinessRuleViolation
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.settings_business import EMAIL_PATTERN
from backend.features.so_tasks.constants import (
    LINK_ADDRESS_MAX,
    MAIL_COLUMNS_MAX,
    MAIL_PARTS_MAX,
    MAIL_RECIPIENTS_MAX,
    MAIL_ROWS_MAX,
    MAIL_SUBJECT_MAX,
    MAIL_TEXT_MAX,
    TEMPLATE_NAME_MAX,
    TEMPLATE_NAME_MIN,
)
from backend.features.so_tasks.exceptions import EmailConfirmError, StepNotFoundError, TemplateNotFoundError
from backend.features.so_tasks.models.checks import EmailTyped, TemplateAccess, TemplateValues, Viewer
from backend.features.so_tasks.models.emails import (
    AUTO_FIELDS,
    EmailTemplate,
    FilledMail,
    MailBlock,
    MailPart,
    PeriodEmail,
    TextRun,
)
from backend.features.so_tasks.models.entities import RecurringTask, Task, TaskNote, TaskStep
from backend.features.so_tasks.models.enums import EmailStatus, MailPartKind, RunKind, TaskStatus
from backend.features.so_tasks.models.views import Draft, TaskEmailView

T = TypeVar("T")
FIELD = re.compile(r"\[([^\[\]\n]{1,100})\]")
SEPARATOR = re.compile(r"[;,\n]")
IN_BRACKETS = re.compile(r"<([^<>]+)>")  # "Nguyễn An <an@congty.vn>", as copied from Outlook
WEB = re.compile(r"https?://\S+", re.IGNORECASE)


class TemplateOwnerRule(BaseBusinessRule[TemplateAccess]):
    code = "BR-59"
    message = "Bạn chỉ sửa được mẫu email mình tạo."

    def is_satisfied_by(self, target: TemplateAccess) -> bool:
        viewer, template = target.viewer, target.template
        if viewer.is_manager:
            return True
        if viewer.member_id is None:
            return False
        return template is None or (template.created_by != "" and template.created_by == viewer.username)


class TemplateNameRule(BaseBusinessRule[tuple[str, bool]]):
    """(the name, whether another template has it)."""

    code = "BR-59"
    message = "Tên mẫu phải có từ 3 đến 100 ký tự và không trùng."
    field = "name"

    def is_satisfied_by(self, target: tuple[str, bool]) -> bool:
        return TEMPLATE_NAME_MIN <= len(target[0]) <= TEMPLATE_NAME_MAX and not target[1]


class ReplyDaysRule(BaseBusinessRule[int]):
    code = "BR-60"
    message = "Hạn phản hồi phải từ 1 đến 20 ngày làm việc sau ngày gửi."
    field = "reply_days"

    def is_satisfied_by(self, target: int) -> bool:
        return 1 <= target <= 20


class AddressesRule(BaseBusinessRule[tuple[list[str], list[str]]]):
    """(To, Cc)."""

    code = "BR-59"
    message = "Hãy nhập ít nhất một người nhận."
    field = "to"

    def is_satisfied_by(self, target: tuple[list[str], list[str]]) -> bool:
        to, cc = target
        return bool(to) and len(to) + len(cc) <= MAIL_RECIPIENTS_MAX and self._wrong(target) is None

    def describe_violation(self, target: tuple[list[str], list[str]]) -> str:
        if (wrong := self._wrong(target)) is not None:
            return f'Địa chỉ "{wrong}" không đúng.'
        return f"Người nhận và Cc cộng lại tối đa {MAIL_RECIPIENTS_MAX} địa chỉ." if target[0] else self.message

    @staticmethod
    def _wrong(target: tuple[list[str], list[str]]) -> str | None:
        return next((a for a in [*target[0], *target[1]] if not EMAIL_PATTERN.fullmatch(a)), None)


class MailContentRule(BaseBusinessRule[tuple[str, list[MailPart]]]):
    """(subject, parts)."""

    code = "BR-60"
    message = f"Email phải có tiêu đề (tối đa {MAIL_SUBJECT_MAX} ký tự) và từ 1 đến {MAIL_PARTS_MAX} phần nội dung."
    field = "parts"

    def is_satisfied_by(self, target: tuple[str, list[MailPart]]) -> bool:
        return not self._problem(target)

    def describe_violation(self, target: tuple[str, list[MailPart]]) -> str:
        return self._problem(target)

    def _problem(self, target: tuple[str, list[MailPart]]) -> str:
        subject, parts = target
        if not 1 <= len(subject) <= MAIL_SUBJECT_MAX or not 1 <= len(parts) <= MAIL_PARTS_MAX:
            return self.message
        for number, part in enumerate(parts, start=1):
            if part.kind == MailPartKind.TABLE:
                names = [c.casefold() for c in part.columns]
                if not 1 <= len(names) <= MAIL_COLUMNS_MAX or len(set(names)) < len(names):
                    return f"Phần {number} (Bảng): hãy nhập từ 1 đến {MAIL_COLUMNS_MAX} tên cột, không trùng nhau."
            elif not 1 <= len(part.text) <= MAIL_TEXT_MAX:
                return f"Phần {number} ({part.kind.value}): hãy nhập nội dung, tối đa {MAIL_TEXT_MAX} ký tự."
            if part.kind == MailPartKind.LINK and not is_link(part.address):
                return f"Phần {number} (Đường dẫn): địa chỉ phải bắt đầu bằng http:// hoặc https://."
        return ""


class TemplateInUseRule(BaseBusinessRule[tuple[bool, list[str]]]):
    """(still in use, names of the declarations that need it)."""

    code = "BR-59"
    message = "Mẫu này đang được dùng."
    field = "is_active"

    def is_satisfied_by(self, target: tuple[bool, list[str]]) -> bool:
        return target[0] or not target[1]

    def describe_violation(self, target: tuple[bool, list[str]]) -> str:
        names = ", ".join(f'"{name}"' for name in target[1])
        return f"Mẫu này đang dùng ở việc định kỳ {names}. Hãy bỏ mẫu khỏi các việc đó trước."


class EmailSentRule(BaseBusinessRule[tuple[PeriodEmail, dt.tzinfo | None]]):
    """(the mail, the time zone its moment is shown in)."""

    code = "BR-62"
    message = "Email này đã gửi."

    def is_satisfied_by(self, target: tuple[PeriodEmail, dt.tzinfo | None]) -> bool:
        return not target[0].is_sent

    def describe_violation(self, target: tuple[PeriodEmail, dt.tzinfo | None]) -> str:
        email, zone = target
        when = f" lúc {email.sent_at.astimezone(zone):%H:%M %d/%m/%Y}" if email.sent_at else ""
        return f"Email này {email.sent_by} đã gửi{when}."


class EmailFilledRule(BaseBusinessRule[list[str]]):
    """What nobody filled in yet."""

    code = "BR-62"
    message = "Hãy điền đủ thông tin trước khi gửi."
    field = "values"

    def is_satisfied_by(self, target: list[str]) -> bool:
        return not target

    def describe_violation(self, target: list[str]) -> str:
        return "Hãy điền " + ", ".join(f'"{name}"' for name in target) + " trước khi gửi."


class EmailRowsRule(BaseBusinessRule[int]):
    code = "BR-60"
    message = f"Mỗi bảng tối đa {MAIL_ROWS_MAX} dòng."
    field = "tables"

    def is_satisfied_by(self, target: int) -> bool:
        return target <= MAIL_ROWS_MAX


def is_link(address: str) -> bool:
    """Empty is right too: the address may be typed for each period."""
    return not address or (len(address) <= LINK_ADDRESS_MAX and bool(WEB.fullmatch(address)))


def addresses(text: str) -> list[str]:
    """The addresses of a typed list, each once."""
    found = []
    for piece in SEPARATOR.split(text):
        inside = IN_BRACKETS.search(piece)
        found.append((inside[1] if inside else piece).strip().lower())
    return list(dict.fromkeys(a for a in found if a))


def field_key(name: str) -> str:
    return " ".join(name.split()).casefold()


def is_field(name: str) -> bool:
    """BR-60 text in capitals, like [SPEED IN ISSUING PERFORMANCE REPORT], belongs to the mail."""
    return any(letter.islower() for letter in name)


def clean_parts(parts: Iterable[MailPart]) -> list[MailPart]:
    return [
        part.model_copy(
            update={
                "text": "" if part.kind == MailPartKind.TABLE else part.text.strip(),
                "columns": [c.strip() for c in part.columns if c.strip()] if part.kind == MailPartKind.TABLE else [],
                "address": part.address.strip() if part.kind == MailPartKind.LINK else "",
            }
        )
        for part in parts
    ]


class EmailBusiness(BaseBusiness[EmailTemplate]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    # ---- templates (BR-59) ----
    def template_or_raise(self, template_id: str) -> EmailTemplate:
        template = self.board.templates.get(template_id)
        if template is None:
            raise TemplateNotFoundError()
        return template

    def may_edit(self, template: EmailTemplate | None) -> bool:
        return TemplateOwnerRule().is_satisfied_by(TemplateAccess(viewer=self.board.viewer, template=template))

    def template(self, values: TemplateValues, declarations: Sequence[RecurringTask]) -> EmailTemplate:
        """The template to store, when everything is right."""
        stored = self.template_or_raise(values.id) if values.id else None
        viewer = self.board.viewer
        TemplateOwnerRule().check(TemplateAccess(viewer=viewer, template=stored))
        name = " ".join(values.name.split())
        others = {t.name.casefold() for t in self.board.templates.values() if t.id != values.id}
        to, cc, subject = addresses(values.to), addresses(values.cc), " ".join(values.subject.split())
        parts = clean_parts(values.parts)
        users = [r.title for r in declarations if r.is_active and any(s.template_id == values.id for s in r.steps)]
        found = [
            TemplateNameRule().evaluate((name, name.casefold() in others)),
            AddressesRule().evaluate((to, cc)),
            MailContentRule().evaluate((subject, parts)),
            ReplyDaysRule().evaluate(values.reply_days),
            TemplateInUseRule().evaluate((values.is_active, users if stored else [])),
        ]
        if violations := [v for v in found if v is not None]:
            raise BusinessRuleViolation(violations)
        fields = {
            "name": name, "to": to, "cc": cc, "subject": subject, "parts": parts,
            "reply_days": values.reply_days, "is_active": values.is_active,
        }  # fmt: skip
        if stored:
            return stored.model_copy(update=fields)
        return EmailTemplate(**fields, created_by=viewer.username, created_by_name=viewer.name)

    # ---- fields (BR-60) ----
    def auto_values(self, day: dt.date, reply_days: int) -> dict[str, str]:
        """What the app fills in for a mail sent on ``day``."""
        calendar, reply = self.board.calendar, day
        for _ in range(reply_days):
            reply = calendar.on_or_after(reply + dt.timedelta(days=1))
        following = (day.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
        monday = day - dt.timedelta(days=day.weekday())
        values = (
            f"{day:%d/%m/%Y}",
            f"{reply:%d/%m/%Y}",
            f"{calendar.on_or_after(following):%d/%m/%Y}",
            f"{day:%m/%Y}",
            f"{following:%m/%Y}",
            f"{monday:%d/%m} - {monday + dt.timedelta(days=4):%d/%m}",
        )
        return dict(zip(AUTO_FIELDS, values, strict=True))

    def filled(self, template: EmailTemplate, email: PeriodEmail | None, day: dt.date) -> FilledMail:
        """The mail as it goes out on ``day``; what is missing stays in its brackets."""
        email = email or PeriodEmail(template_id=template.id, step_date=day)
        auto = self.auto_values(day, template.reply_days)
        blocks = []
        for part in _own(email.parts, template.parts):
            address = email.links.get(part.id) or part.address
            blocks.append(
                MailBlock(
                    kind=part.kind,
                    runs=_runs(part.text, auto, email.values) if part.text else [],
                    columns=part.columns,
                    rows=[_fit(row, len(part.columns)) for row in email.tables.get(part.id, [])],
                    address=address if part.kind == MailPartKind.LINK else "",
                )
            )
        return FilledMail(
            to=_own(email.to, template.to),
            cc=_own(email.cc, template.cc),
            subject=_runs(_own(email.subject, template.subject), auto, email.values),
            blocks=blocks,
        )

    def fields(self, template: EmailTemplate, email: PeriodEmail) -> list[tuple[str, str]]:
        """(name, value) of what the person types each time, in the order of the mail."""
        texts = [_own(email.subject, template.subject), *(p.text for p in _own(email.parts, template.parts))]
        found: dict[str, str] = {}
        for text in texts:
            for match in FIELD.finditer(text):
                if is_field(match[1]) and field_key(match[1]) not in AUTO_FIELDS:
                    found.setdefault(field_key(match[1]), " ".join(match[1].split()))
        return [(name, email.values.get(key, "")) for key, name in found.items()]

    def missing(self, template: EmailTemplate, email: PeriodEmail) -> list[str]:
        """BR-62 fields and tables nobody filled in."""
        tables = [p for p in _own(email.parts, template.parts) if p.kind == MailPartKind.TABLE]
        empty = [f"Bảng {', '.join(p.columns)}" for p in tables if not email.tables.get(p.id)]
        return [*(name for name, value in self.fields(template, email) if not value), *empty]

    # ---- the mail of one period (BR-61, BR-62) ----
    def step_of(self, task: Task) -> TaskStep | None:
        """The step of this task that sends a mail."""
        return next((s for s in self.board.steps_of(task.id) if s.email_id and s.template_id), None)

    def step_or_raise(self, task: Task) -> TaskStep:
        step = self.step_of(task)
        if step is None or step.template_id not in self.board.templates:
            raise StepNotFoundError()
        return step

    def ensure_sender(self, task: Task, step: TaskStep) -> None:
        """BR-62 whoever may change the status of one of the tasks that share the mail."""
        self.board.ensure_editable(self.board.sibling_to_edit(task, step, "status"), ["status"])

    def may_send(self, task: Task, step: TaskStep) -> bool:
        return self.board.may_edit(self.board.sibling_to_edit(task, step, "status"), "status")

    def current(self, step: TaskStep) -> PeriodEmail:
        day = step.planned_date or self.board.today
        found = self.board.emails.get(step.email_id)
        if found is not None:
            return found if found.is_sent else found.model_copy(update={"step_date": day})
        return PeriodEmail(id=step.email_id, template_id=step.template_id or "", step_date=day)

    def typed(self, email: PeriodEmail, typed: EmailTyped) -> PeriodEmail:
        """The mail with what the person typed; only what differs from the template is kept as its own (BR-59)."""
        template = self.template_or_raise(email.template_id)
        to, cc, subject = addresses(typed.to), addresses(typed.cc), " ".join(typed.subject.split())
        parts = clean_parts(typed.parts)
        AddressesRule().check((to, cc))
        MailContentRule().check((subject, parts))
        links = {part_id: address.strip() for part_id, address in typed.links.items() if address.strip()}
        for number, part in enumerate(parts, start=1):
            if not is_link(links.get(part.id, "")):
                wrong = part.model_copy(update={"address": links[part.id]})
                MailContentRule().check((subject, [*parts[: number - 1], wrong]))
        tables = {}
        for part_id, rows in typed.tables.items():
            kept = [[" ".join(cell.split()) for cell in row] for row in rows]
            kept = [row for row in kept if any(row)]
            EmailRowsRule().check(len(kept))
            if kept:
                tables[part_id] = kept
        return email.model_copy(
            update={
                "to": None if to == template.to else to,
                "cc": None if cc == template.cc else cc,
                "subject": None if subject == template.subject else subject,
                "parts": None if parts == template.parts else parts,
                "values": {field_key(n): " ".join(v.split()) for n, v in typed.values.items() if v.strip()},
                "tables": tables,
                "links": links,
            }
        )

    @staticmethod
    def reset(email: PeriodEmail) -> PeriodEmail:
        """BR-59 back to the template; the numbers typed for this period stay."""
        return email.model_copy(update={"to": None, "cc": None, "subject": None, "parts": None})

    def ready(self, email: PeriodEmail) -> FilledMail:
        """BR-62 the mail that goes out today, when nothing is missing."""
        template = self.template_or_raise(email.template_id)
        EmailFilledRule().check(self.missing(template, email))
        return self.filled(template, email, self.board.today)

    def ensure_confirmed(self, email: PeriodEmail, mail: FilledMail | None) -> None:
        """BR-62 a mail that left cannot be taken back: always asked once. ``mail`` None = it was sent by Outlook."""
        count = len(self.board.open_email_steps(email.id))
        if mail is None:
            raise EmailConfirmError(
                f"Email này đã được gửi bằng Outlook? Bước gửi email của {count} việc sẽ xong, "
                "không bỏ đánh dấu được và ứng dụng không gửi gì."
            )
        lines = [f"Gửi email này tới {len(mail.to) + len(mail.cc)} người nhận, từ hộp thư của bạn?"]
        if self.board.today != email.step_date:
            lines.append(
                f"Hôm nay khác ngày của bước ({email.step_date:%d/%m/%Y}): "
                f"các ngày trong email được tính theo hôm nay, {self.board.today:%d/%m/%Y}."
            )
        lines += [f'Đường dẫn "{b.text}" chưa có địa chỉ.' for b in mail.blocks if _is_blank_link(b)]
        raise EmailConfirmError("\n".join(lines))

    def finished(
        self, email: PeriodEmail, mail: FilledMail | None, now: dt.datetime
    ) -> tuple[PeriodEmail, Draft, list[TaskNote]]:
        """BR-61 the sent mail; its step done in every open task, started when it was not; a line in each log."""
        viewer, name = self.board.viewer, self.template_or_raise(email.template_id).name
        sent = email.model_copy(
            update={
                "status": EmailStatus.SENT if mail else EmailStatus.OUTLOOK,
                "sent_by": viewer.name,
                "sent_at": now,
                "sent_content": mail,
            }
        )
        steps = self.board.open_email_steps(email.id)
        tasks = [self.board.tasks[task_id] for task_id in dict.fromkeys(s.task_id for s in steps)]
        started = [self.board.day.with_status(t, TaskStatus.DOING) for t in tasks if t.status == TaskStatus.TODO]
        draft = Draft(
            tasks={t.id: t for t in started if t is not None},
            steps={s.id: s.model_copy(update={"done_at": now, "done_by": viewer.name}) for s in steps},
        )
        line = f'Đã gửi email "{name}"' + ("" if mail else " bằng Outlook")
        notes = [
            TaskNote(
                task_id=task.id, author=viewer.name, author_username=viewer.username,
                written_at=now, content=line, is_auto=True,
            )
            for task in tasks
        ]  # fmt: skip
        return sent, draft, notes

    # ---- views ----
    def view(self, task: Task) -> TaskEmailView | None:
        """The part "Email" of a task (UC-08), None when none of its steps sends a mail."""
        step = self.step_of(task)
        template = self.board.templates.get(step.template_id or "") if step else None
        if step is None or template is None:
            return None
        email = self.current(step)
        filled = email.sent_content or self.filled(template, email, max(email.step_date, self.board.today))
        before = [e for e in self.board.emails.values() if e.template_id == template.id and e.is_sent and e.sent_at]
        before = [e for e in before if e.id != email.id]
        previous = max(before, key=lambda e: e.sent_at, default=None)
        titles = [self.board.tasks[s.task_id].title for s in self.board.email_steps(step.email_id)]
        return TaskEmailView(
            data_stamp=stamp_of([self.board.emails.get(step.email_id)]),
            template_name=template.name,
            step_date=email.step_date,
            titles=list(dict.fromkeys(titles)) or [task.title],
            status=email.status,
            sent_by=email.sent_by,
            sent_at=email.sent_at,
            can_send=not email.is_sent and task.is_open and self.may_send(task, step),
            to=_own(email.to, template.to),
            cc=_own(email.cc, template.cc),
            subject=_own(email.subject, template.subject),
            parts=_own(email.parts, template.parts),
            fields=self.fields(template, email),
            tables=email.tables,
            links=email.links,
            is_edited=email.is_edited,
            missing=[] if email.is_sent else self.missing(template, email),
            preview=None if email.status == EmailStatus.OUTLOOK else filled,
            previous_by=previous.sent_by if previous else "",
            previous_at=previous.sent_at if previous else None,
        )

    def own_address(self, viewer: Viewer, mailbox: str) -> str:
        """BR-62 "Gửi thử cho tôi": the address of the member, else the mailbox it is sent from."""
        member = self.board.members.get(viewer.member_id or "")
        return member.email if member and member.email else mailbox


def _own(own: T | None, standard: T) -> T:
    return standard if own is None else own


def _fit(row: list[str], width: int) -> list[str]:
    return [*row[:width], *[""] * (width - len(row))]


def _is_blank_link(block: MailBlock) -> bool:
    return block.kind == MailPartKind.LINK and not block.address


def _runs(text: str, auto: dict[str, str], typed: dict[str, str]) -> list[TextRun]:
    """BR-60 the text cut into what was written, what the app fills in, what was typed and what is missing."""
    runs, last = [], 0
    for match in FIELD.finditer(text):
        if not is_field(match[1]):
            continue
        key = field_key(match[1])
        if match.start() > last:
            runs.append(TextRun(text=text[last : match.start()]))
        if key in auto:
            runs.append(TextRun(text=auto[key], kind=RunKind.AUTO))
        elif value := typed.get(key):
            runs.append(TextRun(text=value, kind=RunKind.TYPED))
        else:
            runs.append(TextRun(text=match[0], kind=RunKind.MISSING))
        last = match.end()
    if last < len(text):
        runs.append(TextRun(text=text[last:]))
    return runs
