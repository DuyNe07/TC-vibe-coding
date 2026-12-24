"""UC-16, UC-17 (numbers, Excel) and UC-18 (morning mails, with a fake server: nothing is ever sent)."""

from io import BytesIO
from typing import Any

import pytest
from openpyxl import load_workbook

from backend.core.base import EmptyRequest
from backend.core.config import get_settings
from backend.core.current_user import CurrentUser, set_current_user
from backend.core.gateway import gateway
from backend.core.jobs import jobs_of
from backend.core.mail import AppMailer, MailAccountManager, SmtpMailSender
from backend.features.so_tasks import SoTasksController
from backend.features.so_tasks.dto.overview_dto import OverviewRequest
from backend.features.so_tasks.dto.task_dto import ListMyTasksRequest
from backend.features.so_tasks.exceptions import DateRangeError, MorningMailError, NothingToExportError
from backend.features.so_tasks.models.enums import TaskCategory, TaskStatus
from backend.features.so_tasks.repositories.master_repositories import MemberRepository
from backend.features.so_tasks.services.export_overview_service import ExportOverviewService
from backend.features.so_tasks.services.get_overview_service import GetOverviewService
from backend.features.so_tasks.services.send_morning_mail_service import SendMorningMailService
from backend.features.so_tasks.tests.helpers import APP, PEOPLE, TODAY, d, holiday, login, project, start, task


@pytest.fixture(autouse=True)
def _start(monkeypatch):
    values = {"mail_host": "mail.test", "mail_secret_key": "", "public_url": "", "mail_allowed_domains": ""}
    for name, value in values.items():  # the developer's .env never shapes a test
        monkeypatch.setattr(get_settings(), name, value)
    start()
    yield
    login(None)


def overview(**fields):
    return GetOverviewService(TODAY).handle(OverviewRequest(**fields))


# ---- UC-16 ----
def test_ac28_on_time_percent() -> None:
    login("lead")
    assert overview().on_time_percent is None and overview().total == 0
    for number in range(8):
        task(due_date=d(10), status=TaskStatus.DONE, completed_date=d(10) if number < 6 else d(11))
    task(due_date=d(23))
    task(assignee="binh", due_date=d(22))
    task(assignee="binh", due_date=d(22), status=TaskStatus.CANCELLED)
    task(due_date=d(4, 1))
    response = overview()
    assert (response.total, response.done, response.open, response.late) == (10, 8, 2, 2)
    assert response.on_time_percent == 60.0
    assert (response.date_from, response.date_to) == (d(1), d(31)), "this month by default"
    assert [t.days_late for t in response.late_tasks] == [2, 1]


def test_br20_filters_categories_people_and_statuses() -> None:
    project()
    task(estimated_hours=1.5)
    task(category=TaskCategory.PROJECT, project_id="Dự án X", estimated_hours=2, status=TaskStatus.WAITING)
    task(assignee="binh", category=TaskCategory.RECURRING, recurring_id="r", period="2026-12")
    login("lead")
    response = overview()
    assert [(c.category, c.count) for c in response.by_category] == [("Phát sinh", 1), ("Định kỳ", 1), ("Dự án", 1)]
    assert [m.full_name for m in response.members] == [f"Người {name}" for name in PEOPLE] + ["Cả team"]
    an, team = response.members[2], response.members[-1]
    assert (an.total, an.ad_hoc, an.recurring, an.project, an.hours) == (2, 1, 0, 1, 3.5)
    assert (team.total, team.hours) == (3, 3.5)
    found = {(s.full_name, s.status): s.count for s in response.by_member_status if s.count}
    assert found == {("Người an", "Chưa làm"): 1, ("Người an", "Chờ người khác"): 1, ("Người binh", "Chưa làm"): 1}
    assert [m.full_name for m in overview(member_id="binh").members] == ["Người binh", "Cả team"]
    assert overview(category=TaskCategory.PROJECT).total == 1
    with pytest.raises(DateRangeError, match="Từ ngày phải trước hoặc bằng Đến ngày."):
        overview(date_from=d(2), date_to=d(1))


def test_uc16_two_people_with_one_name_stay_apart_and_leavers_with_tasks_are_kept() -> None:
    repository = MemberRepository()
    repository.save(repository.get("binh").model_copy(update={"full_name": "Người An"}))
    repository.save(repository.get("chi").model_copy(update={"is_active": False}))
    repository.save(repository.get("sep").model_copy(update={"is_active": False}))
    task(assignee="chi", status=TaskStatus.DONE, completed_date=d(1))
    login("lead")
    response = overview()
    names = ["Người lead", "Người an (an)", "Người An (binh)", "Người chi", "Cả team"]
    assert [m.full_name for m in response.members] == names
    assert {s.full_name for s in response.by_member_status} == set(names[:-1])


# ---- UC-17 ----
def test_ac29_the_excel_file_has_the_numbers_of_the_screen() -> None:
    task("=1+1", due_date=d(23), estimated_hours=2.5, status=TaskStatus.WAITING, waiting_for="Kế toán")
    task(assignee="binh", status=TaskStatus.DONE, completed_date=d(24))
    login("lead")
    file = ExportOverviewService(TODAY).handle(OverviewRequest())
    assert file.filename == "cong-viec-so_20261201_20261231.xlsx"
    book = load_workbook(BytesIO(file.content))
    assert book.sheetnames == ["Cong viec", "Tong hop"]
    tasks, totals = (list(sheet.iter_rows(values_only=True)) for sheet in book.worksheets)
    assert tasks[0] == (
        "Người làm", "Tên việc", "Phân loại", "Dự án", "Ngày kế hoạch", "Deadline", "Trạng thái", "Trễ hạn", "Ưu tiên",
        "Số giờ dự kiến", "Ngày hoàn thành", "Số lần dời ngày", "Đang chờ", "Người tạo",
    )  # fmt: skip
    assert tasks[1][:3] == ("Người an", "=1+1", "Phát sinh") and tasks[1][5].date() == d(23)
    assert tasks[1][7] == "Có" and tasks[1][9] == 2.5 and tasks[1][12] == "Kế toán" and not tasks[2][7]
    assert book["Cong viec"]["B2"].data_type == "s", "a typed text never becomes a formula"
    assert book["Cong viec"]["F2"].number_format == "dd/mm/yyyy"
    assert totals[0] == (
        "Người làm", "Tổng số việc", "Hoàn thành", "Đang mở", "Trễ hạn", "Tỷ lệ đúng hạn (%)", "Phát sinh", "Định kỳ",
        "Dự án", "Số giờ dự kiến",
    )  # fmt: skip
    screen = [
        (m.full_name, m.total, m.done, m.open, m.late, "-" if m.on_time_percent is None else m.on_time_percent,
         m.ad_hoc, m.recurring, m.project, m.hours)
        for m in overview().members
    ]  # fmt: skip
    assert totals[1:] == screen and totals[-1][0] == "Cả team"


def test_uc17_nothing_to_export() -> None:
    login("lead")
    with pytest.raises(NothingToExportError, match="Không có việc nào để xuất. Hãy đổi bộ lọc."):
        ExportOverviewService(TODAY).handle(OverviewRequest())


# ---- UC-18 ----
class FakeSmtp:
    """Keeps the mails; refuses the addresses in ``broken``."""

    def __init__(self, *broken: str) -> None:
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
        if mail["To"] in self.broken:
            raise OSError("no connection")
        self.sent.append(mail)

    def to(self, address: str) -> list[Any]:
        return [mail for mail in self.sent if mail["To"] == address]


def send(server: FakeSmtp, today=TODAY, mailbox: bool = True):
    login(None)
    if mailbox:
        set_current_user(CurrentUser("u-admin", is_admin=True))
        MailAccountManager().save_for_app(APP, "so@congty.vn", "pw")
        login(None)
    return SendMorningMailService(today, AppMailer(APP, sender=SmtpMailSender(server))).handle(EmptyRequest())


def html(mail: Any) -> str:
    return mail.get_body(("html",)).get_content()


def change(name: str, **fields) -> None:
    repository = MemberRepository()
    repository.save(repository.get(name).model_copy(update=fields))


def test_ac30_a_reminder_with_both_tables_only_for_people_with_work() -> None:
    task("Việc trễ", due_date=d(22), status=TaskStatus.WAITING)
    task("Hôm nay một", estimated_hours=2.5)
    task("Hôm nay hai")
    task("Tuần sau", assignee="binh", planned_date=d(28))
    server = FakeSmtp()
    response = send(server)
    assert response.message == "Đã gửi 1 email." and [m["To"] for m in server.sent] == ["an@congty.vn"]
    [mail] = server.sent
    assert mail["Subject"] == "[Công việc SO] Việc hôm nay 24/12/2026" and "so@congty.vn" in mail["From"]
    body = html(mail)
    assert body.count("<table") == 2
    for text in ("Việc trễ", "22/12/2026", "Chờ người khác", "Hôm nay một", "2.5", "Hôm nay hai", "Số ngày trễ"):
        assert text in body


def test_ac31_no_mail_on_a_holiday_nor_at_the_weekend() -> None:
    holiday(d(1, 1))
    task(due_date=d(22))
    change("sep", receives_summary=True)
    server = FakeSmtp()
    for day in (d(1, 1), d(26)):
        assert send(server, day).count == 0
    assert server.sent == []


def test_ac32_the_summary_goes_to_the_two_managers_with_all_five_people() -> None:
    for name in ("sep", "lead"):
        change(name, receives_summary=True)
    task("Việc trễ", due_date=d(22))
    task(assignee="lead", estimated_hours=3)
    server = FakeSmtp()
    assert send(server).count == 4, "reminders of an and lead, two summaries"
    [summary] = server.to("sep@congty.vn")
    assert summary["Subject"] == "[Công việc SO] Tổng hợp team 24/12/2026"
    body = html(summary)
    assert all(f"Người {name}" in body for name in PEOPLE) and "Việc trễ" in body
    assert len(server.to("lead@congty.vn")) == 2


def test_uc18_the_summary_is_sent_even_when_nobody_has_work() -> None:
    change("sep", receives_summary=True)
    server = FakeSmtp()
    assert send(server).count == 1 and "Không có việc trễ hạn." in html(server.sent[0])


def test_br24_no_address_switched_off_or_left_means_no_mail() -> None:
    for name in ("an", "binh", "chi"):
        task(assignee=name)
    change("an", email="")
    change("binh", receives_reminder=False)
    change("chi", is_active=False)
    server = FakeSmtp()
    assert send(server).message == "Đã gửi 0 email." and server.sent == []


def test_uc18_one_failure_does_not_stop_the_others_but_a_total_failure_is_reported() -> None:
    task()
    task(assignee="binh")
    server = FakeSmtp("an@congty.vn")
    assert send(server).message == "Đã gửi 1 email. 1 email chưa gửi được."
    assert [m["To"] for m in server.sent] == ["binh@congty.vn"]
    with pytest.raises(MorningMailError):
        send(FakeSmtp("an@congty.vn", "binh@congty.vn"))


def test_uc18_without_a_mailbox_of_the_app_the_run_fails() -> None:
    task()
    with pytest.raises(MorningMailError):
        send(FakeSmtp(), mailbox=False)


def test_uc18_a_long_table_says_how_many_rows_are_left() -> None:
    for number in range(203):
        task(f"Việc trễ {number}", due_date=d(22))
    server = FakeSmtp()
    send(server)
    assert "còn 3 dòng nữa" in html(server.sent[0])


# ---- the controller ----
def test_the_two_jobs_run_at_their_times() -> None:
    jobs = {job.action: job.schedule for job in jobs_of(SoTasksController)}
    assert {name: f"{s.at:%H:%M}" for name, s in jobs.items()} == {
        "create_due_recurring": "06:00",
        "send_morning_mail": "07:30",
    }
    assert jobs["send_morning_mail"].weekdays == (0, 1, 2, 3, 4) and jobs["create_due_recurring"].weekdays == ()
    assert not any(s.per_user for s in jobs.values())


def test_no_use_case_is_cached_and_the_gateway_reaches_them() -> None:
    assert not [name for name, m in SoTasksController.actions().items() if getattr(m, "cached_query", False)]
    login("an")
    assert len(gateway.open(SoTasksController).list_my_tasks(ListMyTasksRequest()).groups) == 5
