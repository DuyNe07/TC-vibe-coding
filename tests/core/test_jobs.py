"""Scheduled jobs (backend/core/jobs): the schedule arithmetic, the switches, the clock with an injected time
(no sleeping, no thread), exactly-once across processes, who a run acts as, and the screens."""

from datetime import datetime, timedelta, timezone

import pytest
from streamlit.testing.v1 import AppTest

from backend.core import current_user as current_user_module
from backend.core import migrate
from backend.core.access import AccessManager, User
from backend.core.base import BaseController, BaseResponseDTO, EmptyRequest, FileDownloadDTO
from backend.core.config import get_settings
from backend.core.current_user import CurrentUser, get_current_user, role_permission, set_current_user
from backend.core.exceptions import ConfigurationError, InvalidInputError, MailError, PermissionDeniedError
from backend.core.jobs import APP_RUNNER, JobStore, RunStatus, Scheduler, jobs_of, scheduled, start_scheduler
from backend.core.jobs import scheduler as scheduler_module
from backend.core.mail import AppMailer, MailAccountManager, MailContent, MailCredentials, MailMessage, SmtpMailSender
from backend.core.mail.mailer import app_link

APP = "sample_product_import"
VN = timezone(timedelta(hours=7))
MONDAY = datetime(2026, 12, 7, tzinfo=VN)  # a Monday
CALLS: list[str | None] = []  # who each run acted as


class Done(BaseResponseDTO):
    pass


class ReportController(BaseController):
    @scheduled(at="07:00")
    def daily_report(self, request: EmptyRequest) -> Done:
        """UC-90 Gửi báo cáo ngày."""
        CALLS.append(get_current_user().username if get_current_user() else None)
        return Done()

    @scheduled(at="17:30", per_user=True, title="Tổng hợp cuối ngày của tôi")
    def my_summary(self, request: EmptyRequest) -> Done:
        CALLS.append(get_current_user().username if get_current_user() else None)
        return Done()

    @scheduled(at="08:00", weekday="mon", per_user=True, role="OWNER")
    def weekly_owner_report(self, request: EmptyRequest) -> Done:
        CALLS.append(get_current_user().username if get_current_user() else None)
        return Done()

    @scheduled(at="09:00", day=31)
    def broken(self, request: EmptyRequest) -> Done:
        raise InvalidInputError("Không có dữ liệu tháng này.")


ReportController.__module__ = f"backend.features.{APP}.controllers.report_controller"  # an app's controller
JOBS = {job.action: job for job in jobs_of(ReportController)}


@pytest.fixture(autouse=True)
def _clean():
    CALLS.clear()
    yield
    set_current_user(None)


def _at(day: datetime, clock: str) -> datetime:
    hour, minute = map(int, clock.split(":"))
    return day.replace(hour=hour, minute=minute)


def _switch_on_yesterday(
    store: JobStore, job_name: str, runner: str = APP_RUNNER, when: datetime = MONDAY - timedelta(days=1)
) -> None:
    """Date a switch on the fake clock: before today's slot by default (one set after it starts the next day)."""
    switch = store.switch_of(JOBS[job_name], runner)
    store.switches.save(switch.model_copy(update={"created_at": when}))


# ---- the declaration ----
def test_schedule_kinds_and_their_words() -> None:
    daily, mine, weekly, monthly = (
        JOBS[n].schedule for n in ("daily_report", "my_summary", "weekly_owner_report", "broken")
    )
    assert daily.describe() == "Hằng ngày lúc 07:00" and JOBS["daily_report"].title == "UC-90 Gửi báo cáo ngày"
    assert JOBS["my_summary"].title == "Tổng hợp cuối ngày của tôi" and mine.per_user
    assert weekly.describe() == "Thứ Hai hằng tuần lúc 08:00" and monthly.describe() == "Ngày cuối tháng lúc 09:00"

    assert daily.due_slot(_at(MONDAY, "06:59")) is None and daily.due_slot(_at(MONDAY, "07:00")) == _at(MONDAY, "07:00")
    assert weekly.due_slot(_at(MONDAY, "08:00")) and weekly.due_slot(_at(MONDAY + timedelta(days=1), "08:00")) is None
    february, december = datetime(2027, 2, 28, 10, tzinfo=VN), datetime(2026, 12, 31, 10, tzinfo=VN)
    assert monthly.due_slot(february) and monthly.due_slot(december), "day=31 means the last day of any month"
    assert monthly.due_slot(datetime(2026, 12, 30, 10, tzinfo=VN)) is None


@pytest.mark.parametrize(
    "arguments",
    [{"at": "7h"}, {"at": "25:00"}, {"at": "07:00", "weekday": "monday"}, {"at": "07:00", "day": 0},
     {"at": "07:00", "weekday": "mon", "day": 1}, {"at": "07:00", "role": "OWNER"}],
)  # fmt: skip
def test_a_wrong_declaration_fails_when_the_app_loads(arguments) -> None:
    with pytest.raises(ConfigurationError):
        scheduled(**arguments)


# ---- the clock ----
def test_app_job_is_off_until_an_administrator_switches_it_on_then_runs_once_a_day() -> None:
    store = JobStore()
    replica_1, replica_2 = Scheduler(tuple(JOBS.values()), store), Scheduler(tuple(JOBS.values()), JobStore())
    assert replica_1.tick(_at(MONDAY, "07:05")) == [], "declared but never switched on: nothing runs"

    set_current_user(CurrentUser("an", permissions=frozenset({APP})))
    with pytest.raises(PermissionDeniedError):
        store.switch_app_job(JOBS["daily_report"], True)
    set_current_user(CurrentUser("u-admin", is_admin=True))
    store.switch_app_job(JOBS["daily_report"], True)
    with pytest.raises(InvalidInputError):
        store.switch_app_job(JOBS["my_summary"], True)  # a per-user job is switched on by each user
    set_current_user(None)

    _switch_on_yesterday(store, "daily_report", when=_at(MONDAY, "07:02"))
    assert replica_1.tick(_at(MONDAY, "07:05")) == [], "switched on after today's time: it starts tomorrow"
    replica_1 = Scheduler(tuple(JOBS.values()), store)  # (a fresh process: the first one already passed on today)
    _switch_on_yesterday(store, "daily_report")
    assert replica_1.tick(_at(MONDAY, "06:59")) == []
    runs = replica_1.tick(_at(MONDAY, "07:00"))
    assert [(r.job_id, r.runner, r.slot, r.status) for r in runs] == [
        (f"{APP}.daily_report", APP_RUNNER, "2026-12-07", RunStatus.OK)
    ]
    assert replica_1.tick(_at(MONDAY, "07:01")) == [] and replica_2.tick(_at(MONDAY, "09:00")) == []
    assert CALLS == [None], "exactly once for the day, on whichever process took it, with no logged-in user"
    assert len(replica_2.tick(_at(MONDAY + timedelta(days=1), "07:30"))) == 1, "the next day it is due again"


def test_two_processes_can_not_take_the_same_run() -> None:
    first, second = JobStore(), JobStore()
    assert first.claim(JOBS["daily_report"], APP_RUNNER, "2026-12-07") is not None
    assert second.claim(JOBS["daily_report"], APP_RUNNER, "2026-12-07") is None, "the database insert is the lock"
    assert second.claim(JOBS["daily_report"], "an", "2026-12-07") is not None, "another runner is another run"


def test_per_user_job_runs_as_each_user_who_switched_it_on_for_themselves() -> None:
    access, store = AccessManager(), JobStore()
    for name in ("an", "binh", "chi"):
        access.save_user(User(username=name, permissions=[APP]), "pw")
    access.save_user(User(username="khach"), "pw")  # may not open the app
    for name in ("an", "binh"):
        set_current_user(access.refresh(name))
        store.switch_own(JOBS["my_summary"], True)
        _switch_on_yesterday(store, "my_summary", name)
    set_current_user(access.refresh("khach"))
    with pytest.raises(PermissionDeniedError):
        store.switch_own(JOBS["my_summary"], True)
    set_current_user(None)
    with pytest.raises(PermissionDeniedError):
        store.switch_own(JOBS["my_summary"], True)  # nobody logged in: nobody to run as

    runs = Scheduler(tuple(JOBS.values()), store).tick(_at(MONDAY, "17:30"))
    assert sorted(CALLS) == ["an", "binh"], "once per user who asked, acting as that user; chi never asked"
    assert {r.runner: r.status for r in runs} == {"an": RunStatus.OK, "binh": RunStatus.OK}
    assert get_current_user() is None, "the clock keeps no user after a run"


def test_a_role_limited_job_is_for_the_holders_of_that_role_and_stops_when_the_account_does() -> None:
    access, store = AccessManager(), JobStore()
    access.save_user(User(username="thy", permissions=[APP, role_permission(APP, "OWNER")]), "pw")
    access.save_user(User(username="an", permissions=[APP]), "pw")
    set_current_user(access.refresh("an"))
    with pytest.raises(PermissionDeniedError):
        store.switch_own(JOBS["weekly_owner_report"], True)
    set_current_user(access.refresh("thy"))
    store.switch_own(JOBS["weekly_owner_report"], True)
    _switch_on_yesterday(store, "weekly_owner_report", "thy")
    set_current_user(None)

    scheduler = Scheduler(tuple(JOBS.values()), store)
    assert [r.status for r in scheduler.tick(_at(MONDAY, "08:00"))] == [RunStatus.OK] and CALLS == ["thy"]

    thy = access.users.by_username("thy")
    access.save_user(thy.model_copy(update={"active": False}))
    [failed] = scheduler.tick(_at(MONDAY + timedelta(days=7), "08:00"))
    assert failed.status == RunStatus.FAILED and "locked" in failed.message and CALLS == ["thy"]


def test_a_failed_run_is_recorded_and_not_repeated() -> None:
    store = JobStore()
    store.switch_app_job(JOBS["broken"], True)
    _switch_on_yesterday(store, "broken")
    scheduler, last_day = Scheduler(tuple(JOBS.values()), store), datetime(2026, 12, 31, 9, 0, tzinfo=VN)
    [run] = scheduler.tick(last_day)
    assert (run.status, run.message) == (RunStatus.FAILED, "Không có dữ liệu tháng này.")
    assert scheduler.tick(last_day + timedelta(hours=1)) == [], "no second try: it could send a mail twice"
    assert store.last_run(JOBS["broken"], APP_RUNNER).status == RunStatus.FAILED, "the screens show the failure"


def test_run_now_acts_as_the_app_not_as_the_administrator_who_clicked(monkeypatch) -> None:
    admin = CurrentUser("u-admin", is_admin=True)
    monkeypatch.setattr(current_user_module, "_session_source", lambda: admin)  # as inside the browser session
    set_current_user(CurrentUser("an", permissions=frozenset({APP})))
    with pytest.raises(PermissionDeniedError):
        Scheduler(tuple(JOBS.values())).run_now(JOBS["daily_report"])
    set_current_user(admin)
    monkeypatch.setattr(current_user_module, "_session_source", None)  # the job's own thread has no session
    run = Scheduler(tuple(JOBS.values())).run_now(JOBS["daily_report"])
    assert (run.status, run.slot, CALLS) == (RunStatus.OK, "manual", [None])
    assert get_current_user() == admin, "the page that clicked is still the administrator"


def test_the_clock_thread_starts_only_where_jobs_are_enabled(monkeypatch) -> None:
    started: list[str] = []
    monkeypatch.setattr(
        scheduler_module.threading, "Thread", lambda **kwargs: started.append(kwargs["name"]) or _NoThread()
    )
    start_scheduler()
    assert started == [], "APP_JOBS_ENABLED is false by default: laptops and tests never run jobs"
    monkeypatch.setattr(get_settings(), "jobs_enabled", True)
    monkeypatch.setattr(scheduler_module, "_started", False)
    start_scheduler()
    start_scheduler()
    assert started == ["tc-scheduler"], "once per process"


class _NoThread:
    def start(self) -> None:
        pass


def test_job_tables_have_their_own_migration_chain() -> None:
    assert "core_jobs: trống -> 0001" in migrate.upgrade() and migrate.pending() == {}


# ---- mail from a job ----
class FakeSmtp:
    def __init__(self) -> None:
        self.sent: list = []

    def __call__(self, settings):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    def login(self, username: str, password: str) -> None:
        pass

    def send_message(self, mail) -> None:
        self.sent.append(mail)


def test_a_chart_and_a_table_go_into_the_mail(monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "mail_host", "mail.test")
    rows = [{"Ngày": f"0{d}/12", "Sản lượng": d * 100, "Kế hoạch": 300} for d in range(1, 6)]
    content = (
        MailContent().add_paragraph("Báo cáo").add_chart(rows, x="Ngày", y=["Sản lượng", "Kế hoạch"], title="Tuần 49")
    )
    content.add_table(rows)
    server = FakeSmtp()
    excel = FileDownloadDTO(filename="bao-cao.xlsx", content=b"x")
    message = MailMessage(to="sep@congty.vn", subject="Báo cáo tuần", content=content, attachments=[excel])
    SmtpMailSender(server).send(MailCredentials("bc@congty.vn", "pw"), message, "http://tc/app")
    mail = server.sent[0]
    html = mail.get_body(("html",)).get_content()
    pictures = [p for p in mail.walk() if p.get_content_type() == "image/png"]
    assert 'src="cid:img1"' in html and [p["Content-ID"] for p in pictures] == ["<img1>"]
    assert pictures[0].get_content()[:8] == b"\x89PNG\r\n\x1a\n", "a real PNG drawn on the server"
    assert "[Hình: Tuần 49" in mail.get_body(("plain",)).get_content()
    assert [p.get_filename() for p in mail.iter_attachments()] == ["bao-cao.xlsx"], "the picture is not an attachment"
    with pytest.raises(InvalidInputError):
        MailContent().add_chart(rows, x="Ngày", y="Sản lượng", kind="pie")


def test_a_scheduled_mail_needs_the_public_address_and_a_mailbox(monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "mail_host", "mail.test")
    monkeypatch.setattr(get_settings(), "mail_secret_key", "test-key")
    monkeypatch.setattr(get_settings(), "public_url", "")
    monkeypatch.setattr(get_settings(), "jobs_enabled", True)
    with pytest.raises(MailError, match="APP_PUBLIC_URL"):
        app_link(APP)  # no browser in a job: never a localhost link
    monkeypatch.setattr(get_settings(), "public_url", "http://tc-apps.congty.vn")
    server = FakeSmtp()
    mailer = AppMailer(APP, sender=SmtpMailSender(server))
    with pytest.raises(MailError, match="Email ứng dụng"):
        mailer.send(MailMessage(to="sep@congty.vn", subject="S", content="x"))  # app job, no app mailbox
    MailAccountManager().save_for_app(APP, "bc@congty.vn", "pw")
    mailer.send(MailMessage(to="sep@congty.vn", subject="S", content="x"))
    assert server.sent[0].get_content().rstrip().endswith("http://tc-apps.congty.vn/aiteam-sample-product-import")


# ---- screens ----
def test_my_jobs_dialog_lets_a_user_switch_their_own_job_on(monkeypatch) -> None:
    from frontend.core import job_settings

    monkeypatch.setattr(get_settings(), "jobs_enabled", True)
    monkeypatch.setattr(job_settings, "discover_jobs", lambda: tuple(JOBS.values()))

    def dialog() -> None:
        import streamlit as st

        from backend.core.current_user import CurrentUser, set_current_user
        from frontend.core import auth, job_settings
        from frontend.core.registry import FeatureRegistry
        from frontend.core.router import Router, set_current_router
        from frontend.home.home_page import HomePage

        user = CurrentUser("an", permissions=frozenset({"sample_product_import"}))
        set_current_user(user)
        st.session_state[auth._CURRENT_KEY] = user  # as after a real login
        set_current_router(Router(FeatureRegistry.discover(), HomePage(), user))
        assert job_settings.has_own_jobs(user)
        job_settings.own_jobs_dialog()

    app = AppTest.from_function(dialog, default_timeout=60)
    app.run()
    assert not app.exception, [e.value for e in app.exception]
    assert [t.label for t in app.toggle] == ["Hằng ngày lúc 17:30"], "only the per-user job without a role"
    app.toggle[0].set_value(True).run()
    assert not app.exception and not app.error, [e.value for e in [*app.exception, *app.error]]
    assert [s.runner for s in JobStore().switches_of(JOBS["my_summary"])] == ["an"]


def test_admin_tab_switches_an_app_job_on_and_runs_it_by_hand(monkeypatch) -> None:
    from frontend.core import job_settings

    monkeypatch.setattr(get_settings(), "jobs_enabled", True)
    monkeypatch.setattr(get_settings(), "public_url", "http://tc-apps.congty.vn")
    monkeypatch.setattr(job_settings, "discover_jobs", lambda: tuple(JOBS.values()))

    def tab() -> None:
        import streamlit as st

        from backend.core.current_user import CurrentUser, set_current_user
        from frontend.core import auth
        from frontend.core.admin_page import AdminPage
        from frontend.core.job_settings import render_jobs_tab
        from frontend.core.registry import FeatureRegistry
        from frontend.core.router import Router, set_current_router
        from frontend.home.home_page import HomePage

        admin = CurrentUser("u-admin", is_admin=True)
        set_current_user(admin)
        st.session_state[auth._CURRENT_KEY] = admin  # as after a real login
        set_current_router(Router(FeatureRegistry.discover(), HomePage(), admin))
        render_jobs_tab(AdminPage())

    app = AppTest.from_function(tab, default_timeout=60)
    app.run()
    assert not app.exception and not app.error, [e.value for e in [*app.exception, *app.error]]
    assert [t.label for t in app.toggle] == ["Đang bật", "Đang bật"], "the two app jobs; per-user jobs are listed only"
    app.toggle[1].set_value(True).run()  # jobs are listed by name: broken, daily_report
    assert JobStore().switch_of(JOBS["daily_report"], APP_RUNNER).enabled_by == "u-admin"
    [b for b in app.button if b.label == "Chạy ngay"][1].click().run()
    assert not app.exception and [s.value for s in app.success] == ["Đã chạy xong."]
    assert CALLS == [None], "run by hand as the app, not as the administrator"
    assert JobStore().last_run(JOBS["daily_report"], APP_RUNNER).slot == "manual"


def test_a_switch_shows_the_stored_state_and_only_a_click_changes_it(monkeypatch) -> None:
    """Another administrator (another tab) switched the job: this screen must follow, never push its old state back."""
    from frontend.core import job_settings

    monkeypatch.setattr(get_settings(), "jobs_enabled", True)
    monkeypatch.setattr(get_settings(), "public_url", "http://tc-apps.congty.vn")
    monkeypatch.setattr(job_settings, "discover_jobs", lambda: (JOBS["daily_report"],))

    def tab() -> None:
        import streamlit as st

        from backend.core.current_user import CurrentUser, set_current_user
        from frontend.core import auth
        from frontend.core.admin_page import AdminPage
        from frontend.core.job_settings import render_jobs_tab
        from frontend.core.registry import FeatureRegistry
        from frontend.core.router import Router, set_current_router
        from frontend.home.home_page import HomePage

        admin = CurrentUser("u-admin", is_admin=True)
        set_current_user(admin)
        st.session_state[auth._CURRENT_KEY] = admin  # as after a real login
        set_current_router(Router(FeatureRegistry.discover(), HomePage(), admin))
        render_jobs_tab(AdminPage())

    app = AppTest.from_function(tab, default_timeout=60)
    app.run()
    assert app.toggle[0].value is False
    store, job = JobStore(), JOBS["daily_report"]
    store.switch_app_job(job, True)  # switched on elsewhere
    app.run()
    assert app.toggle[0].value is True and store.switch_of(job, APP_RUNNER) is not None, "the screen follows"
    store.switch_app_job(job, False)  # switched off elsewhere
    app.run()
    assert app.toggle[0].value is False and store.switch_of(job, APP_RUNNER) is None, "and never switches it back"
    app.toggle[0].set_value(True).run()
    assert store.switch_of(job, APP_RUNNER) is not None, "a click does"
