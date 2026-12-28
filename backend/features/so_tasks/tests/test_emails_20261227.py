"""Extension 2026-12-27 (8): the weekly mail and the mail several tasks share (BR-57 .. BR-62). AC-125 .. AC-137.

Every mail goes to a fake server: nothing is ever sent."""

import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest

from backend.core.base import EmptyRequest
from backend.core.config import get_settings
from backend.core.current_user import CurrentUser, set_current_user
from backend.core.exceptions import AppError
from backend.core.mail import AppMailer, MailAccountManager, SmtpMailSender
from backend.features.so_tasks.dto.email_dto import (
    EmailAction,
    EmailActionDTO,
    EmailStatus,
    EmailTemplateDTO,
    EmailTemplateInputDTO,
    FilledMailDTO,
    MailPartDTO,
    MailPartKind,
    RunKind,
    TaskEmailDTO,
)
from backend.features.so_tasks.dto.recurring_dto import ListRecurringRequest, RecurringStepDTO, SaveRecurringRequest
from backend.features.so_tasks.dto.task_dto import (
    ChangeStatusRequest,
    GetTaskRequest,
    ListMyTasksRequest,
    MoveTasksRequest,
    StepInputDTO,
    UpdateTaskRequest,
)
from backend.features.so_tasks.dto.week_dto import GetWeekRequest
from backend.features.so_tasks.exceptions import EmailConfirmError
from backend.features.so_tasks.models.entities import Task, TaskStep
from backend.features.so_tasks.models.enums import MoveMode, RepeatKind, TaskStatus
from backend.features.so_tasks.repositories.master_repositories import (
    EmailTemplateRepository,
    MemberRepository,
    PeriodEmailRepository,
    RecurringTaskRepository,
)
from backend.features.so_tasks.repositories.task_repositories import (
    TaskNoteRepository,
    TaskRepository,
    TaskStepRepository,
)
from backend.features.so_tasks.services.change_status_service import ChangeStatusService
from backend.features.so_tasks.services.create_due_recurring_service import CreateDueRecurringService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.get_week_service import GetWeekService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.services.list_recurring_service import ListRecurringService
from backend.features.so_tasks.services.move_tasks_service import MoveTasksService
from backend.features.so_tasks.services.save_recurring_service import SaveRecurringService
from backend.features.so_tasks.services.send_morning_mail_service import SendMorningMailService
from backend.features.so_tasks.services.undo_last_move_service import UndoLastMoveService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService
from backend.features.so_tasks.tests.helpers import APP, d, holiday, start, stored, task, user

SEND_DAY = d(26, 1)  # Tuesday 26/01/2027
MADE = d(18, 1)
BRANCHES = ("Sợi", "Đan", "Dệt", "Nhuộm TCDN", "Nhuộm HCM", "May")
SUBJECT = "[SPEED IN ISSUING PERFORMANCE REPORT] Doanh thu [tháng này]"
TEXT = "Gửi ngày [ngày gửi], phản hồi trước [hạn phản hồi], bản final [ngày làm việc đầu tháng sau]."
TICK = "Bước này xong khi email đã gửi. Hãy mở phần Email."


class FakeSmtp:
    def __init__(self, broken: bool = False) -> None:
        self.broken = broken
        self.sent: list[Any] = []

    def __call__(self, settings: Any) -> "FakeSmtp":
        return self

    def __enter__(self) -> "FakeSmtp":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    def login(self, username: str, password: str) -> None:
        pass

    def send_message(self, mail: Any) -> None:
        if self.broken:
            raise OSError("no connection")
        self.sent.append(mail)

    def to(self, address: str) -> list[Any]:
        return [mail for mail in self.sent if mail["To"] == address]


@pytest.fixture(autouse=True)
def _start(monkeypatch):
    values = {"mail_host": "mail.test", "mail_secret_key": "", "public_url": "", "mail_allowed_domains": ""}
    for name, value in values.items():  # the developer's .env never shapes a test
        monkeypatch.setattr(get_settings(), name, value)
    start()
    holiday(d(1, 1), "Tết Dương lịch")
    yield
    login(None)


def person(name: str) -> CurrentUser:
    """The account as it is really written: a stored mailbox is found by the exact login name."""
    account = user(name)
    return CurrentUser(name, full_name=account.full_name, permissions=account.permissions)


def login(name: str | None) -> None:
    set_current_user(person(name) if name else None)


def refused(call, message: str) -> AppError:
    with pytest.raises(AppError) as caught:
        call()
    assert message in caught.value.message, caught.value.message
    return caught.value


def html(mail: Any) -> str:
    return mail.get_body(("html",)).get_content()


def mailbox(*names: str) -> None:
    """The person saved their own mailbox."""
    for name in names:
        login(name)
        MailAccountManager().save_own(f"{name}@congty.vn", "pw")


def part(kind: MailPartKind = MailPartKind.TEXT, text: str = TEXT, **fields) -> MailPartDTO:
    return MailPartDTO(kind=kind, text=text, **fields)


TABLE = part(MailPartKind.TABLE, "", columns=["Ngành", "Doanh thu"])


def save_template(**fields) -> EmailTemplateDTO:
    values = {"name": "Nhắc các Ngành", "to": "a@congty.vn; B <b@congty.vn>", "cc": "", "subject": SUBJECT}
    values = {**values, "parts": [part()], **fields}
    SaveRecurringService(MADE).handle(SaveRecurringRequest(template=EmailTemplateInputDTO(**values)))
    return next(t for t in templates() if t.name == values["name"])


def templates() -> list[EmailTemplateDTO]:
    return ListRecurringService(MADE).handle(ListRecurringRequest(team_view=True)).templates


def declare(title: str, template_id: str | None, *, today: dt.date = MADE, who: str = "chi", **fields) -> None:
    mail = {"title": "Gửi email", "previous_day": 26, "estimated_hours": 1, "template_id": template_id}
    steps = [RecurringStepDTO(**mail), RecurringStepDTO(title="Kiểm tra", working_day=1, estimated_hours=2)]
    values = {"repeat": RepeatKind.WORKING_DAY, "due_working_day": 2, "steps": steps, **fields}
    SaveRecurringService(today).handle(SaveRecurringRequest(title=title, assignee_id=who, **values))


def six(**fields) -> list[Task]:
    """Six revenue tasks of "chi" due 02/02/2027 that share one mail on 26/01/2027."""
    login("lead")
    template = save_template(**fields)
    for branch in BRANCHES:
        declare(f"Doanh thu {branch}", template.id)
    found = {t.title: t for t in TaskRepository().list_all()}
    return [found[f"Doanh thu {branch} tháng 02/2027"] for branch in BRANCHES]


def steps(item: Task) -> list[TaskStep]:
    return sorted((s for s in TaskStepRepository().list_all() if s.task_id == item.id), key=lambda s: s.position)


def detail(item: Task, today: dt.date = SEND_DAY) -> TaskEmailDTO:
    return GetTaskService(today).handle(GetTaskRequest(task_id=item.id)).email


def text_of(mail: FilledMailDTO) -> str:
    return "\n".join("".join(r.text for r in runs) for runs in [mail.subject, *(b.runs for b in mail.blocks)])


def update(item: Task, today: dt.date = SEND_DAY, server: FakeSmtp | None = None, **fields):
    now = stored(item)
    names = ("title", "category", "assignee_id", "planned_date", "due_date", "priority", "description")
    request = UpdateTaskRequest(task_id=item.id, **{n: getattr(now, n) for n in names}, **fields)
    return UpdateTaskService(today, AppMailer(APP, sender=SmtpMailSender(server or FakeSmtp()))).handle(request)


def press(action: EmailAction, item: Task, server: FakeSmtp | None = None, today: dt.date = SEND_DAY, **typed):
    """As the screen does: every value shown, those of ``typed`` instead."""
    shown = detail(item, today)
    values = {
        "to": "; ".join(shown.to),
        "cc": "; ".join(shown.cc),
        "subject": shown.subject,
        "parts": shown.parts,
        "values": {f.name: f.value for f in shown.fields},
        "tables": shown.tables,
        "links": shown.links,
        "confirmed": True,
    }
    return update(item, today, server, email=EmailActionDTO(action=action, **{**values, **typed}))


# ---- the weekly mail ----
def morning(today: dt.date) -> FakeSmtp:
    set_current_user(CurrentUser("u-admin", is_admin=True))
    MailAccountManager().save_for_app(APP, "so@congty.vn", "pw")
    login(None)
    server = FakeSmtp()
    SendMorningMailService(today, AppMailer(APP, sender=SmtpMailSender(server))).handle(EmptyRequest())
    return server


def weekly(server: FakeSmtp) -> list[Any]:
    return [m for m in server.sent if "Tổng kết tuần" in str(m["Subject"])]


def change(name: str, **fields) -> None:
    MemberRepository().save(MemberRepository().get(name).model_copy(update=fields))


def test_ac125_the_weekly_mail_on_monday_for_who_wants_it() -> None:
    change("sep", receives_weekly=True)
    zone = dt.timezone(dt.timedelta(hours=7))
    old = {"planned_date": d(5, 1), "due_date": d(8, 1), "status": TaskStatus.DONE}
    task("Xong đầu tuần", completed_date=d(4, 1), **old)
    task("Xong chủ nhật", completed_date=d(10, 1), **old)
    task("Xong tuần kia", completed_date=d(3, 1), **old)
    late = task("Việc trễ", assignee="binh", planned_date=d(5, 1), due_date=d(8, 1), status=TaskStatus.WAITING)
    TaskRepository().save(late.model_copy(update={"waiting_for": "Kế toán"}))
    for day, hour in ((3, 23), (4, 0), (10, 23), (11, 0)):
        done = dt.datetime(2027, 1, day, hour, 30, tzinfo=zone)
        TaskStepRepository().add(TaskStep(task_id=late.id, title="Bước", done_at=done, done_by="x"))
    task("Thứ hai này", assignee="chi", planned_date=d(11, 1), due_date=d(20, 1), estimated_hours=2)
    task("Thứ sáu này", assignee="chi", planned_date=d(15, 1), due_date=d(20, 1), estimated_hours=3)
    task("Tuần sau nữa", assignee="chi", planned_date=d(18, 1), due_date=d(20, 1))
    [mail] = weekly(morning(d(11, 1)))
    assert mail["To"] == "sep@congty.vn" and mail["Subject"] == "[Công việc SO] Tổng kết tuần 04/01 - 10/01/2027"
    done_part, late_part, plan = html(mail).replace("Đang trễ", "|", 1).replace("Công việc dự kiến", "|", 1).split("|")
    assert "Xong đầu tuần" in done_part and "Xong chủ nhật" in done_part and "Xong tuần kia" not in done_part
    cells = [row.split("</td>") for row in done_part.split("<tr>") if "Người binh" in row]
    assert [cell.rsplit(">", 1)[1] for cell in cells[0][:3]] == ["Người binh", "0", "2"], "two ticks of last week"
    assert "Việc trễ" in late_part and "Kế toán" in late_part and "Đang chờ" in late_part
    assert "Thứ hai này" in plan and "Thứ sáu này" in plan and "Tuần sau nữa" not in plan and "Việc trễ" not in plan
    assert ">5<" in plan, "hours of chi this week"
    assert weekly(morning(d(12, 1))) == [], "once a week"


def test_ac126_a_monday_off_and_a_whole_week_off() -> None:
    change("sep", receives_weekly=True)
    holiday(d(11, 1))
    assert weekly(morning(d(11, 1))) == []
    [mail] = weekly(morning(d(12, 1)))
    assert html(mail).count("Không có việc nào.") == 3
    for day in range(18, 23):
        holiday(d(day, 1))
        assert morning(d(day, 1)).sent == []


def test_ac125_nobody_asked_for_it_or_the_person_left() -> None:
    assert weekly(morning(d(11, 1))) == []
    change("sep", receives_weekly=True, email="")
    change("lead", receives_weekly=True, is_active=False)
    assert weekly(morning(d(11, 1))) == []


# ---- steps in the month before ----
def test_ac127_a_step_in_the_month_before() -> None:
    login("lead")
    declare("Doanh thu Đan", None, today=d(15, 1))
    CreateDueRecurringService(d(17, 1)).handle(EmptyRequest())
    assert [t.due_date for t in TaskRepository().list_all()] == []
    CreateDueRecurringService(MADE).handle(EmptyRequest())
    [item] = TaskRepository().list_all()
    assert (item.due_date, item.planned_date) == (d(2, 2), SEND_DAY)
    assert [s.planned_date for s in steps(item)] == [SEND_DAY, d(1, 2)]
    declare("Thứ bảy", None, today=d(20, 6), steps=[RecurringStepDTO(title="Gửi", previous_day=26)])
    sat = next(t for t in TaskRepository().list_all() if t.title.startswith("Thứ bảy"))
    assert steps(sat)[0].planned_date == d(25, 6), "26/06/2027 is a Saturday"
    declare("Cuối tháng", None, today=d(20, 2), steps=[RecurringStepDTO(title="Gửi", previous_day=31)])
    last = next(t for t in TaskRepository().list_all() if t.title.startswith("Cuối tháng"))
    assert steps(last)[0].planned_date == d(26, 2), "28/02/2027 is a Sunday"
    for day in (0, 32):
        wrong = [RecurringStepDTO(title="Gửi", previous_day=day)]
        refused(lambda wrong=wrong: declare("Sai ngày", None, steps=wrong), "Ngày của tháng trước phải từ 1 đến 31.")
    both = [RecurringStepDTO(title="Gửi", previous_day=26, working_day=2)]
    refused(lambda: declare("Hai ngày", None, steps=both), "Mỗi bước phải có tên")


def test_ac127_over_the_new_year() -> None:
    login("lead")
    declare("Doanh thu", None, today=d(20))
    [item] = TaskRepository().list_all()
    assert item.period == "2027-01" and steps(item)[0].planned_date == d(25), "26/12/2026 is a Saturday"


# ---- the fields ----
def test_ac128_the_dates_are_filled_in() -> None:
    items = six()
    login("chi")
    shown = detail(items[1], MADE)
    text = text_of(shown.preview)
    assert text == (
        "[SPEED IN ISSUING PERFORMANCE REPORT] Doanh thu 01/2027\n"
        "Gửi ngày 26/01/2027, phản hồi trước 27/01/2027, bản final 01/02/2027."
    )
    assert {r.kind for r in shown.preview.subject} == {RunKind.PLAIN, RunKind.AUTO}
    assert shown.fields == [] and shown.missing == [] and len(shown.titles) == 6
    assert "Gửi ngày 27/01/2027" in text_of(detail(items[1], d(27, 1)).preview), "its day has passed: today"
    login("lead")
    week = save_template(name="Tuần", subject="Tuần [Tuần  này], [tháng sau]", reply_days=3, parts=[part()])
    assert text_of(week.preview).startswith("Tuần 18/01 - 22/01, 02/2027") and "21/01/2027" in text_of(week.preview)


# ---- one mail, six tasks ----
def test_ac129_one_mail_finishes_the_first_step_of_the_six() -> None:
    items = six()
    mailbox("chi")
    server = FakeSmtp()
    asked = refused(lambda: press(EmailAction.SEND, items[1], server, confirmed=False), "tới 2 người nhận")
    assert isinstance(asked, EmailConfirmError) and "Hôm nay khác ngày" not in asked.message and server.sent == []
    assert "của 6 việc" in press(EmailAction.SEND, items[1], server).message
    [mail] = server.sent
    assert "chi@congty.vn" in mail["From"] and mail["To"] == "a@congty.vn, b@congty.vn"
    assert mail["Subject"] == "[SPEED IN ISSUING PERFORMANCE REPORT] Doanh thu 01/2027" and "27/01/2027" in html(mail)
    for item in items:
        first, second = steps(item)
        assert first.is_done and first.done_by == "Người chi" and not second.is_done
        assert stored(item).status == TaskStatus.DOING and stored(item).planned_date == d(1, 2)
        [note] = TaskNoteRepository().of_task(item.id)
        assert note.content == 'Đã gửi email "Nhắc các Ngành"' and note.is_auto
    other = detail(items[0])
    assert (other.status, other.sent_by, other.can_send) == (EmailStatus.SENT, "Người chi", False)
    refused(lambda: press(EmailAction.SEND, items[0], server), "Email này Người chi đã gửi lúc")
    assert len(server.sent) == 1


def week_parts(member: str = "chi", day: dt.date = SEND_DAY) -> list[Any]:
    rows = GetWeekService(MADE).handle(GetWeekRequest(any_day=day)).rows
    return next(c for r in rows if r.member_id == member for c in r.cells if c.date == day)


def test_ac130_one_entry_on_the_calendar_and_one_move() -> None:
    items = six()
    login("chi")
    cell = week_parts()
    assert [t.part_title for t in cell.tasks] == ["Nhắc các Ngành"] and cell.hours == 1
    month = GetWeekService(MADE).handle(GetWeekRequest(month=SEND_DAY)).month
    assert [len(day.tasks) for w in month.weeks for day in w if day.date == SEND_DAY] == [1]
    request = MoveTasksRequest(mode=MoveMode.PICK_DATE, step_ids=[cell.tasks[0].step_id], target_date=d(25, 1))
    MoveTasksService(MADE).handle(request)
    assert {steps(i)[0].planned_date for i in items} == {d(25, 1)} and week_parts().tasks == []
    assert len(week_parts(day=d(25, 1)).tasks) == 1
    UndoLastMoveService(MADE).handle(EmptyRequest())
    assert {steps(i)[0].planned_date for i in items} == {SEND_DAY}
    # a start for one of them: the six never "clash" with each other
    first = steps(items[0])[0]
    edit = StepInputDTO(
        id=first.id, title=first.title, planned_date=d(25, 1), start_time=dt.time(9), estimated_hours=0.5
    )
    update(items[0], MADE, steps=[edit])
    assert {(s.planned_date, s.start_time, s.estimated_hours) for s in (steps(i)[0] for i in items)} == {
        (d(25, 1), dt.time(9), first.estimated_hours / 2)
    }
    other = task("Họp", assignee="chi", planned_date=d(25, 1), due_date=d(29, 1))
    clash = refused(
        lambda: MoveTasksService(MADE).handle(
            MoveTasksRequest(
                mode=MoveMode.PICK_DATE,
                task_ids=[other.id],
                target_date=d(25, 1),
                change_time=True,
                target_time=dt.time(9),
                target_hours=1,
            )
        ),
        "Trùng giờ với 1 việc",
    )
    assert [c.title for c in clash.clashes] == ["Nhắc các Ngành"]


def test_ac130_everybodys_own_entry_when_the_tasks_have_other_people() -> None:
    login("lead")
    template = save_template()
    declare("Doanh thu Đan", template.id)
    declare("Doanh thu Sợi", template.id, who="binh")
    declare("Doanh thu May", template.id, who="binh")
    for person in ("chi", "binh"):
        login(person)
        [entry] = week_parts(person).tasks
        GetTaskService(MADE).handle(GetTaskRequest(task_id=entry.id))  # opens a task of their own
        people = ListMyTasksService(SEND_DAY).handle(ListMyTasksRequest(team_view=True)).people
        assert [t.part_title for p in people if p.member_id == person for t in p.tasks] == ["Nhắc các Ngành"]
    login("binh")
    MoveTasksService(MADE).handle(
        MoveTasksRequest(mode=MoveMode.PREVIOUS_DAY, step_ids=[week_parts("binh").tasks[0].step_id])
    )
    assert {s.planned_date for s in TaskStepRepository().list_all() if s.email_id} == {d(25, 1)}
    UndoLastMoveService(MADE).handle(EmptyRequest())
    assert {s.planned_date for s in TaskStepRepository().list_all() if s.email_id} == {SEND_DAY}


def test_ac131_numbers_and_tables_have_to_be_typed_every_time() -> None:
    items = six(parts=[part(text="Tổng: [Tổng doanh thu]"), TABLE])
    mailbox("chi")
    shown, server = detail(items[0]), FakeSmtp()
    assert [f.name for f in shown.fields] == ["Tổng doanh thu"]
    message = 'Hãy điền "Tổng doanh thu", "Bảng Ngành, Doanh thu" trước khi gửi.'
    refused(lambda: press(EmailAction.SEND, items[0], server), message)
    table = shown.parts[1].id
    typed = {"values": {"Tổng doanh thu": "12,5 tỷ"}, "tables": {table: [["Đan", "3"], ["", " "], ["Sợi"]]}}
    refused(lambda: press(EmailAction.SEND, items[0], server, **{**typed, "tables": {}}), "Bảng Ngành")
    press(EmailAction.DRAFT, items[0], **typed)
    assert detail(items[5]).tables == {table: [["Đan", "3"], ["Sợi"]]} and server.sent == []
    press(EmailAction.SEND, items[3], server)
    body = html(server.sent[0])
    assert "Tổng: 12,5 tỷ" in body and all(f">{x}<" in body for x in ("Ngành", "Đan", "3", "Sợi"))
    login("lead")
    CreateDueRecurringService(d(15, 2)).handle(EmptyRequest())
    march = next(t for t in TaskRepository().list_all() if t.title == "Doanh thu Đan tháng 03/2027")
    fresh = detail(march, d(26, 2))
    assert fresh.tables == {} and [f.value for f in fresh.fields] == [""] and fresh.previous_by == "Người chi"
    too_long = {table: [["x", "1"]] * 201}
    refused(lambda: press(EmailAction.DRAFT, march, today=d(26, 2), tables=too_long), "Mỗi bảng tối đa 200 dòng.")


def test_ac132_a_mail_that_did_not_go_out_changes_nothing() -> None:
    items = six()
    login("chi")
    refused(lambda: press(EmailAction.SEND, items[0]), 'Hãy điền hộp thư của bạn ở "Email của tôi" trước khi gửi.')
    mailbox("chi")
    refused(lambda: press(EmailAction.SEND, items[0], FakeSmtp(broken=True)), "Chưa gửi được email")
    assert not steps(items[0])[0].is_done and detail(items[0]).status == EmailStatus.TODO
    assert TaskNoteRepository().list_all() == []
    server = FakeSmtp()
    assert press(EmailAction.TEST, items[0], server).message == "Đã gửi thử tới chi@congty.vn."
    [test] = server.sent
    assert test["To"] == "chi@congty.vn" and test["Cc"] is None and str(test["Subject"]).startswith("[Gửi thử] ")
    assert not steps(items[0])[0].is_done and detail(items[0]).can_send


def test_ac132_two_people_at_once_send_one_mail() -> None:
    items = six()
    mailbox("chi", "lead")
    login("chi")
    shown, server = detail(items[0]), FakeSmtp()
    typed = {"to": "; ".join(shown.to), "subject": shown.subject, "parts": shown.parts}
    asked = EmailActionDTO(action=EmailAction.SEND, confirmed=True, **typed)

    def send(name: str) -> str:
        set_current_user(person(name))
        try:
            return update(items[0], server=server, email=asked).message
        except AppError as exc:
            return exc.message

    with ThreadPoolExecutor(2) as pool:
        answers = sorted(pool.map(send, ("chi", "lead")))
    assert len(server.sent) == 1 and "đã gửi lúc" in answers[0] and answers[1].startswith("Đã gửi email."), answers


def test_ac132_another_day_or_an_empty_link_is_said_before_sending() -> None:
    link = part(MailPartKind.LINK, "Báo cáo")
    items = six(parts=[part(), link])
    mailbox("chi")
    asked = refused(lambda: press(EmailAction.SEND, items[0], today=d(27, 1), confirmed=False), "Hôm nay khác ngày")
    assert "27/01/2027" in asked.message and 'Đường dẫn "Báo cáo" chưa có địa chỉ.' in asked.message
    ident = detail(items[0]).parts[1].id
    refused(lambda: press(EmailAction.DRAFT, items[0], links={ident: "javascript:x"}), "http:// hoặc https://")
    server = FakeSmtp()
    press(EmailAction.SEND, items[0], server, links={ident: "https://congty.vn/bc"})
    assert 'href="https://congty.vn/bc"' in html(server.sent[0])


def test_ac133_sent_by_outlook_and_no_tick_by_hand() -> None:
    items = six(parts=[TABLE])
    login("chi")
    first = steps(items[0])[0]
    refused(lambda: update(items[0], steps_done={first.id: True}), TICK)
    server = FakeSmtp()
    refused(lambda: press(EmailAction.OUTLOOK, items[0], server, confirmed=False), "đã được gửi bằng Outlook?")
    press(EmailAction.OUTLOOK, items[0], server)  # the table is empty: it went out another way
    assert server.sent == [] and all(steps(i)[0].done_by == "Người chi" for i in items)
    shown = detail(items[2])
    assert (shown.status, shown.preview) == (EmailStatus.OUTLOOK, None)
    refused(lambda: update(items[0], steps_done={first.id: False}), TICK)
    assert "bằng Outlook" in TaskNoteRepository().of_task(items[4].id)[0].content


def test_ac134_own_words_for_one_period() -> None:
    items = six()
    mailbox("chi")
    own = [detail(items[0]).parts[0].model_copy(update={"text": "Tháng này gấp, [ngày gửi]"})]
    press(EmailAction.DRAFT, items[0], parts=own, to="c@congty.vn")
    shown = detail(items[1])
    assert shown.is_edited and shown.to == ["c@congty.vn"] and "Tháng này gấp, 26/01/2027" in text_of(shown.preview)
    [template] = templates()
    assert template.to == ["a@congty.vn", "b@congty.vn"] and template.parts[0].text == TEXT
    login("lead")
    change_template(template, subject="Tiêu đề mới")
    login("chi")
    shown = detail(items[1])
    assert shown.subject == "Tiêu đề mới" and shown.to == ["c@congty.vn"], "only what was not changed follows"
    press(EmailAction.RESET, items[2])
    assert not detail(items[0]).is_edited and detail(items[0]).to == template.to
    press(EmailAction.SEND, items[0], FakeSmtp())
    login("lead")
    change_template(template, subject="Sau khi gửi", to="z@congty.vn")
    after = detail(items[0]).preview
    assert text_of(after).startswith("Tiêu đề mới") and after.to == template.to


def change_template(template: EmailTemplateDTO, **fields) -> None:
    values = template.model_dump(include={"id", "name", "subject", "parts", "reply_days", "is_active"})
    values |= {"to": "; ".join(template.to), "cc": "; ".join(template.cc), **fields}
    SaveRecurringService(MADE).handle(SaveRecurringRequest(template=EmailTemplateInputDTO(**values)))


def test_ac135_who_changes_a_template() -> None:
    login("lead")
    given = save_template()
    login("chi")
    refused(lambda: change_template(given, subject="Khác"), "Bạn chỉ sửa được mẫu email mình tạo.")
    declare("Việc của chi", given.id, own=True)
    assert [s.template_id for s in RecurringTaskRepository().list_all()[0].steps] == [given.id, None]
    mine = save_template(name="Của chi")
    change_template(mine, subject="Đổi được")
    assert {t.name: (t.can_edit, t.used_by) for t in templates()} == {
        "Nhắc các Ngành": (False, 1),
        "Của chi": (True, 0),
    }
    login("la")  # no member
    refused(
        lambda: SaveRecurringService(MADE).handle(SaveRecurringRequest(template=EmailTemplateInputDTO())), "Bạn chỉ"
    )
    login("lead")
    change_template(mine, subject="Trưởng team đổi được")
    for fields, message in (
        ({"to": "a@congty.vn; sai"}, 'Địa chỉ "sai" không đúng.'),
        ({"cc": "x@y"}, 'Địa chỉ "x@y" không đúng.'),
        ({"to": ""}, "Hãy nhập ít nhất một người nhận."),
        ({"to": ";".join(f"n{i}@congty.vn" for i in range(101))}, "tối đa 100 địa chỉ"),
        ({"name": "ab"}, "Tên mẫu phải có từ 3 đến 100 ký tự và không trùng."),
        ({"name": "nhắc các ngành"}, "không trùng"),
        ({"subject": ""}, "Email phải có tiêu đề"),
        ({"parts": []}, "từ 1 đến 20 phần"),
        ({"parts": [part(text=" ")]}, "Phần 1 (Đoạn chữ)"),
        ({"parts": [part(), part(MailPartKind.TABLE, "", columns=["A", "a"])]}, "Phần 2 (Bảng)"),
        ({"parts": [part(MailPartKind.LINK, "Xem", address="ftp://x")]}, "http:// hoặc https://"),
        ({"reply_days": 0}, "Hạn phản hồi phải từ 1 đến 20"),
    ):
        refused(lambda fields=fields: change_template(mine, **fields), message)
    refused(lambda: change_template(given, is_active=False), 'đang dùng ở việc định kỳ "Việc của chi"')
    change_template(mine, is_active=False)
    refused(lambda: declare("Mẫu ngừng dùng", mine.id), "theo một mẫu còn dùng")
    twice = [RecurringStepDTO(title="Gửi", working_day=n, template_id=given.id) for n in (1, 2)]
    refused(lambda: declare("Hai email", None, steps=twice), "chỉ có một bước gửi email")
    assert EmailTemplateRepository().count() == 2


def test_ac136_a_mail_nobody_sent_is_in_the_morning_mail() -> None:
    items = six()
    assert "Email chưa gửi" not in "".join(html(m) for m in morning(d(25, 1)).to("chi@congty.vn"))
    for day in (SEND_DAY, d(27, 1)):
        body = html(morning(day).to("chi@congty.vn")[0])
        assert body.count("Email chưa gửi (1)") == 1 and body.count("Nhắc các Ngành") == 2, "and once under today"
    login("chi")
    press(EmailAction.OUTLOOK, items[0], today=d(27, 1))
    assert "Email chưa gửi" not in "".join(html(m) for m in morning(d(28, 1)).to("chi@congty.vn"))


def test_br61_cancelled_finished_and_late_comers() -> None:
    items = six()
    login("lead")
    cancelled, finished = items[0], items[1]
    ChangeStatusService(MADE).handle(ChangeStatusRequest(task_ids=[cancelled.id], status=TaskStatus.CANCELLED))
    request = ChangeStatusRequest(task_ids=[finished.id], status=TaskStatus.DONE, leave_steps=True)
    ChangeStatusService(MADE).handle(request)
    moved = MoveTasksRequest(mode=MoveMode.PREVIOUS_DAY, step_ids=[steps(items[2])[0].id])
    MoveTasksService(MADE).handle(moved)
    declare("Doanh thu mới", EmailTemplateRepository().list_all()[0].id)
    new = next(t for t in TaskRepository().list_all() if t.title.startswith("Doanh thu mới"))
    assert steps(new)[0].planned_date == d(25, 1), "joins the mail where it was moved to"
    login("chi")
    assert len(detail(items[2]).titles) == 6 and not detail(finished).can_send
    assert "của 5 việc" in press(EmailAction.OUTLOOK, items[2]).message
    assert not steps(cancelled)[0].is_done and not steps(finished)[0].is_done
    login("lead")
    declare("Doanh thu trễ", EmailTemplateRepository().list_all()[0].id)
    late = next(t for t in TaskRepository().list_all() if t.title.startswith("Doanh thu trễ"))
    assert steps(late)[0].done_by == "Người chi", "the mail has gone already"
    assert PeriodEmailRepository().count() == 1


def test_br62_only_who_does_one_of_the_tasks() -> None:
    items = six()
    mailbox("an")
    refused(lambda: GetTaskService(SEND_DAY).handle(GetTaskRequest(task_id=items[0].id)), "không có quyền")
    login("an")
    asked = EmailActionDTO(action=EmailAction.OUTLOOK, to="a@congty.vn", subject="x", parts=[part()], confirmed=True)
    refused(lambda: update(items[0], email=asked), "Bạn không được sửa thông tin này")
    seen = GetTaskService(SEND_DAY).handle(GetTaskRequest(task_id=items[0].id, team_view=True)).email
    assert not seen.can_send and seen.preview is not None


def test_ac137_tasks_without_a_mail_are_as_before() -> None:
    login("lead")
    declare("Doanh thu Đan", None)
    declare("Doanh thu Sợi", None)
    items = TaskRepository().list_all()
    login("chi")
    assert len(week_parts().tasks) == 2 and week_parts().hours == 2
    assert detail(items[0]) is None
    first = steps(items[0])[0]
    update(items[0], steps_done={first.id: True})
    MoveTasksService(MADE).handle(MoveTasksRequest(mode=MoveMode.PREVIOUS_DAY, step_ids=[steps(items[1])[0].id]))
    assert steps(items[0])[0].is_done and steps(items[0])[0].planned_date == SEND_DAY
    assert steps(items[1])[0].planned_date == d(25, 1) and not steps(items[1])[0].is_done
