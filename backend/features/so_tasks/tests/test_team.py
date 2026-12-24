"""UC-09 .. UC-15, UC-19 .. UC-23: week, projects, recurring tasks, settings, links."""

import datetime as dt

import pytest

from backend.core.base import EmptyRequest
from backend.core.current_user import CurrentUser, set_current_user
from backend.core.exceptions import AppError, BusinessRuleViolation
from backend.features.so_tasks.dto.overview_dto import OverviewRequest
from backend.features.so_tasks.dto.project_dto import (
    GetProjectsRequest,
    PlanRowDTO,
    SaveProjectPlanRequest,
    SaveProjectRequest,
)
from backend.features.so_tasks.dto.recurring_dto import SaveRecurringRequest
from backend.features.so_tasks.dto.settings_dto import (
    HolidayInputDTO,
    MemberInputDTO,
    SaveHolidaysRequest,
    SaveMembersRequest,
)
from backend.features.so_tasks.dto.task_dto import AddLinkRequest, GetTaskRequest, RemoveLinkRequest
from backend.features.so_tasks.dto.week_dto import GetWeekRequest
from backend.features.so_tasks.exceptions import (
    LinkNotFoundError,
    ProjectNotFoundError,
    ReasonRequiredError,
    RecurringNotFoundError,
    RowErrors,
)
from backend.features.so_tasks.models.entities import RecurringTask
from backend.features.so_tasks.models.enums import DateKind, Priority, ProjectStatus, TaskCategory, TaskStatus
from backend.features.so_tasks.repositories.master_repositories import (
    HolidayRepository,
    MemberRepository,
    ProjectRepository,
    RecurringTaskRepository,
)
from backend.features.so_tasks.repositories.task_repositories import TaskLinkRepository, TaskRepository
from backend.features.so_tasks.services.add_link_service import AddLinkService
from backend.features.so_tasks.services.create_due_recurring_service import CreateDueRecurringService
from backend.features.so_tasks.services.export_overview_service import ExportOverviewService
from backend.features.so_tasks.services.get_overview_service import GetOverviewService
from backend.features.so_tasks.services.get_projects_service import GetProjectsService
from backend.features.so_tasks.services.get_settings_view_service import GetSettingsViewService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.get_week_service import GetWeekService
from backend.features.so_tasks.services.list_recurring_service import ListRecurringService
from backend.features.so_tasks.services.remove_link_service import RemoveLinkService
from backend.features.so_tasks.services.save_holidays_service import SaveHolidaysService
from backend.features.so_tasks.services.save_members_service import SaveMembersService
from backend.features.so_tasks.services.save_project_plan_service import SaveProjectPlanService
from backend.features.so_tasks.services.save_project_service import SaveProjectService
from backend.features.so_tasks.services.save_recurring_service import SaveRecurringService
from backend.features.so_tasks.services.send_morning_mail_service import SendMorningMailService
from backend.features.so_tasks.tests.helpers import TODAY, d, history, holiday, login, project, start, stored, task

X = "Dự án X"
IN_X = {"category": TaskCategory.PROJECT, "project_id": X}
TITLE_ERROR = "Tên việc phải có từ 3 đến 200 ký tự (việc định kỳ tối đa 180 ký tự)."
MANAGERS_ONLY = "Chỉ sếp hoặc trưởng team được làm việc này."


@pytest.fixture(autouse=True)
def _start():
    start()
    yield
    login(None)


# ---- UC-09 ----
def week(**fields):
    return GetWeekService(TODAY).handle(GetWeekRequest(**fields))


def test_ac18_a_manager_sees_the_team_a_member_only_their_row() -> None:
    task("Của An", planned_date=d(22))
    task("Đã hủy", planned_date=d(22), status=TaskStatus.CANCELLED)
    task("Của Bình", assignee="binh", planned_date=d(25))
    holiday(d(25), "Noel")
    login("lead")
    response = week()
    assert [r.full_name for r in response.rows] == ["Người sep", "Người lead", "Người an", "Người binh", "Người chi"]
    assert [x.date for x in response.days] == [d(21), d(22), d(23), d(24), d(25)]
    assert [x.label for x in response.days] == ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6"]
    assert response.days[4].holiday_name == "Noel" and [x.is_today for x in response.days][3]
    assert (response.monday, response.friday, response.is_this_week, response.task_count) == (d(21), d(25), True, 2)
    assert [r.member_id for r in week(member_id="binh").rows] == ["binh"]
    login("an")
    response = week(member_id="binh")
    assert [r.member_id for r in response.rows] == ["an"], "the choice of a person is for managers only"
    assert [t.title for t in response.rows[0].cells[1].tasks] == ["Của An"]
    login("la")
    assert week().rows == [] and week().notice


def test_ac19_more_than_eight_hours_is_overloaded() -> None:
    task(estimated_hours=5)
    task(estimated_hours=4)
    task(estimated_hours=7, status=TaskStatus.DONE)
    task(assignee="binh", estimated_hours=8)
    task(assignee="binh")
    login("lead")
    cells = {r.member_id: r.cells[3] for r in week().rows}
    assert (cells["an"].hours, cells["an"].overloaded) == (9, True)
    assert (cells["binh"].hours, cells["binh"].overloaded) == (8, False)
    filtered = {r.member_id: r.cells[3] for r in week(category=TaskCategory.PROJECT).rows}["an"]
    assert filtered.tasks == [] and filtered.overloaded, "a filter never hides an overload"


def test_uc09_other_weeks_and_a_sunday() -> None:
    assert not week(any_day=d(28)).is_this_week
    assert week(any_day=d(27)).monday == d(21)


# ---- UC-10 ----
def projects(**fields):
    return GetProjectsService(TODAY).handle(GetProjectsRequest(**fields))


def test_ac20_a_member_sees_joined_projects_with_every_task() -> None:
    for name in (X, "Dự án Y"):
        project(name)
    task("Của An", **IN_X)
    task("Của Bình", assignee="binh", **IN_X)
    task("Xong", assignee="binh", status=TaskStatus.DONE, **IN_X)
    task("Hủy", assignee="binh", status=TaskStatus.CANCELLED, **IN_X)
    task("Trong Y", assignee="binh", category=TaskCategory.PROJECT, project_id="Dự án Y")
    login("an")
    response = projects(project_id=X)
    assert [p.name for p in response.projects] == [X] and response.selected.name == X
    assert {t.title for t in response.tasks} == {"Của An", "Của Bình", "Xong", "Hủy"}
    hidden = projects(project_id="Dự án Y")
    assert hidden.selected is None and hidden.tasks == []
    login("lead")
    assert len(projects().projects) == 2


def test_ac21_progress_leaves_cancelled_tasks_out() -> None:
    project()
    done = {"status": TaskStatus.DONE, **IN_X}
    for fields in (done, done, done, {"status": TaskStatus.CANCELLED, **IN_X}, {"due_date": d(23), **IN_X}):
        task(**fields)
    project("Dự án trống")
    login("lead")
    rows = {p.name: p for p in projects().projects}
    assert (rows[X].progress_percent, rows[X].task_count, rows[X].late_count) == (75, 4, 1)
    assert rows["Dự án trống"].progress_percent == 0


# ---- UC-11 ----
def save_project(**fields):
    values = {"name": X, "start_date": d(1), "end_date": d(31), **fields}
    return SaveProjectService(TODAY).handle(SaveProjectRequest(**values))


def test_ac22_a_project_with_open_tasks_is_not_closed() -> None:
    project()
    item = task(**IN_X)
    login("lead")
    with pytest.raises(BusinessRuleViolation, match="dự án còn việc đang mở thì chưa đóng được"):
        save_project(project_id=X, status=ProjectStatus.DONE)
    assert ProjectRepository().get(X).status == ProjectStatus.ACTIVE
    TaskRepository().save(item.model_copy(update={"status": TaskStatus.DONE}))
    save_project(project_id=X, status=ProjectStatus.DONE)
    assert projects().projects == [] and len(projects(status=None).projects) == 1
    save_project(project_id=X)
    assert ProjectRepository().get(X).status == ProjectStatus.ACTIVE, "reopened"


def test_br18_project_names_are_unique_whatever_the_case() -> None:
    login("lead")
    response = save_project(description="Mục tiêu")
    assert response.message == "Đã lưu dự án." and ProjectRepository().get(response.project_id).name == X
    save_project(project_id=response.project_id, end_date=d(30))
    for wrong in ({"name": "dự  ÁN x"}, {"name": "ab"}, {"name": "Mới", "end_date": d(30, 11)}, {"start_date": None}):
        with pytest.raises(BusinessRuleViolation, match="Tên dự án phải có"):
            save_project(**wrong)
    with pytest.raises(ProjectNotFoundError):
        save_project(project_id="x")


# ---- UC-12 ----
def plan_row(title: str | None = "Việc kế hoạch", **fields) -> PlanRowDTO:
    return PlanRowDTO(**{"title": title, "assignee_id": "an", "planned_date": TODAY, "due_date": d(31), **fields})


def save_plan(*rows: PlanRowDTO, reason: str = "", project_id: str = X):
    return SaveProjectPlanService(TODAY).handle(
        SaveProjectPlanRequest(project_id=project_id, rows=list(rows), reason=reason)
    )


def test_ac23_a_wrong_row_stops_the_plan_and_names_its_line() -> None:
    project()
    login("lead")
    with pytest.raises(RowErrors) as caught:
        save_plan(plan_row(), plan_row(None), plan_row())
    assert caught.value.message == f"Dòng 2: {TITLE_ERROR}" and TaskRepository().count() == 0
    response = save_plan(plan_row(), plan_row("Dòng hai", priority=None, estimated_hours=3), plan_row())
    assert response.message == "Đã lưu kế hoạch: thêm 3 việc, sửa 0 việc."
    saved = TaskRepository().list_all()
    assert {(t.category, t.project_id, t.status) for t in saved} == {(TaskCategory.PROJECT, X, TaskStatus.TODO)}
    assert next(t for t in saved if t.title == "Dòng hai").priority == Priority.MEDIUM


def test_uc12_every_wrong_row_has_its_line_and_blank_rows_count() -> None:
    project()
    login("lead")
    with pytest.raises(RowErrors) as caught:
        save_plan(
            PlanRowDTO(priority=Priority.HIGH),
            plan_row(planned_date=d(26)),
            plan_row(assignee_id=None),
            plan_row(planned_date=d(29), due_date=d(28)),
            plan_row(estimated_hours=201),
        )
    lines = [line.strip() for line in caught.value.message.splitlines()]
    assert lines == [
        "Dòng 2: Ngày 26/12/2026 không phải ngày làm việc. Hãy chọn ngày khác.",
        "Dòng 3: Người làm phải là thành viên đang làm. Hãy chọn người khác.",
        "Dòng 4: Deadline phải bằng hoặc sau ngày kế hoạch.",
        "Dòng 5: Số giờ dự kiến phải lớn hơn 0 và không quá 200.",
    ]


def test_uc12_changed_rows_keep_their_history_and_finished_ones_stay() -> None:
    project()
    item = task("Việc cũ", description="Giữ lại", due_date=d(25), **IN_X)
    done = task("Đã xong", status=TaskStatus.DONE, **IN_X)
    same = task("Không đổi", **IN_X)
    login("lead")
    rows = (
        plan_row("Việc mới tên", task_id=item.id, planned_date=d(28), due_date=d(25)),
        plan_row("Đổi thử", task_id=done.id),
        plan_row("Không đổi", task_id=same.id),
        PlanRowDTO(),
    )
    with pytest.raises(ReasonRequiredError, match="Dòng 1: Ngày mới nằm sau deadline"):
        save_plan(*rows)
    assert save_plan(*rows, reason="Chờ số").message == "Đã lưu kế hoạch: thêm 0 việc, sửa 1 việc."
    assert (stored(item).title, stored(item).description) == ("Việc mới tên", "Giữ lại")
    assert [(c.kind, c.reason) for c in history(item)] == [(DateKind.PLANNED, "Chờ số")]
    assert stored(done).title == "Đã xong"


def test_uc12_foreign_rows_and_closed_projects() -> None:
    project()
    project("Dự án Y", status=ProjectStatus.DONE)
    other = task()
    login("lead")
    with pytest.raises(RowErrors, match="Dòng 1: Không tìm thấy việc này trong dự án."):
        save_plan(plan_row(task_id=other.id))
    with pytest.raises(RowErrors, match="Hãy chọn dự án đang làm"):
        save_plan(plan_row(), project_id="Dự án Y")
    with pytest.raises(ProjectNotFoundError):
        save_plan(project_id="x")


# ---- UC-13, UC-14, UC-15 ----
def save_recurring(today: dt.date = TODAY, **fields):
    values = {"title": "Báo cáo doanh thu", "assignee_id": "an", "due_day": 5, **fields}
    return SaveRecurringService(today).handle(SaveRecurringRequest(**values))


def run_recurring(today: dt.date):
    return CreateDueRecurringService(today).handle(EmptyRequest())


def declare(due_day: int, **fields) -> RecurringTask:
    return RecurringTaskRepository().add(
        RecurringTask(title="Báo cáo doanh thu", assignee_id="an", due_day=due_day, **fields)
    )


def periods() -> dict[str, dt.date]:
    return {t.period: t.due_date for t in TaskRepository().list_all()}


def test_ac24_saving_a_declaration_creates_its_first_task() -> None:
    login("lead")
    response = save_recurring(estimated_hours=4, priority=Priority.HIGH, description="Gồm Dệt")
    assert (response.message, response.count) == ("Đã lưu việc định kỳ. Đã tạo 1 việc.", 1)
    [saved] = TaskRepository().list_all()
    assert saved.title == "Báo cáo doanh thu tháng 01/2027" and saved.period == "2027-01"
    assert saved.due_date == saved.planned_date == d(5, 1)
    assert (saved.category, saved.priority, saved.estimated_hours) == (TaskCategory.RECURRING, Priority.HIGH, 4)
    assert (saved.created_by, saved.created_by_name, saved.description) == ("", "Ứng dụng", "Gồm Dệt")
    [row] = ListRecurringService(TODAY).handle(EmptyRequest()).items
    assert (row.next_due_date, row.assignee_name, row.due_day) == (d(5, 1), "Người an", 5)
    assert save_recurring(recurring_id=row.id, title="Tên mới").message == "Đã lưu việc định kỳ."
    assert TaskRepository().list_all()[0].title == "Báo cáo doanh thu tháng 01/2027", "made tasks stay as they are"
    save_recurring(recurring_id=row.id, is_active=False)
    assert ListRecurringService(TODAY).handle(EmptyRequest()).items[0].next_due_date is None


def test_ac25_a_saturday_moves_to_the_friday_before() -> None:
    declare(12)
    assert run_recurring(d(11)).message == "Đã tạo 1 việc định kỳ."
    assert periods() == {"2026-12": d(11)}


def test_ac25_the_day_after_the_adjusted_deadline_is_too_late() -> None:
    declare(12)
    run_recurring(d(12))
    assert "2026-12" not in periods()


def test_ac26_the_window_opens_fifteen_days_before_and_two_runs_make_one_task() -> None:
    declare(5)
    assert run_recurring(d(20, 1)).message == "Chưa có việc định kỳ nào đến lúc tạo."
    run_recurring(d(21, 1))
    assert periods() == {"2027-02": d(5, 2)}
    assert run_recurring(d(21, 1)).count == 0 and TaskRepository().count() == 1


def test_ac27_day_31_in_february_is_the_last_working_day() -> None:
    declare(31)
    run_recurring(d(26, 2))
    assert periods() == {"2027-02": d(26, 2)}


def test_br19_one_task_a_month_even_when_it_was_cancelled() -> None:
    declare(5)
    run_recurring(TODAY)
    [item] = TaskRepository().list_all()
    TaskRepository().save(item.model_copy(update={"status": TaskStatus.CANCELLED}))
    assert run_recurring(TODAY).count == 0 and TaskRepository().count() == 1


def test_br19_holidays_can_push_the_deadline_into_the_month_before() -> None:
    declare(1)
    holiday(d(1, 1))
    run_recurring(TODAY)
    assert periods() == {"2027-01": d(31)}, "01/01 is a holiday: 31/12, still the task of January"
    TaskRepository().clear()
    for offset in range(41):  # 20/01 .. 01/03 off: the tasks of February AND of March fall on 19/01
        holiday(d(20, 1) + dt.timedelta(days=offset))
    run_recurring(d(10, 1))
    assert periods() == {"2027-02": d(19, 1), "2027-03": d(19, 1)}


def test_uc14_wrong_values_and_switched_off_declarations() -> None:
    login("lead")
    for fields, message in (
        ({"title": "x" * 181}, "Tên việc phải có từ 3 đến 200 ký tự"),
        ({"due_day": 32}, "Ngày hạn hằng tháng phải từ 1 đến 31."),
        ({"due_day": None}, "Ngày hạn hằng tháng phải từ 1 đến 31."),
        ({"estimated_hours": 0}, "Số giờ dự kiến"),
        ({"assignee_id": None}, "thành viên đang làm"),
    ):
        with pytest.raises(BusinessRuleViolation, match=message):
            save_recurring(**fields)
    assert RecurringTaskRepository().count() == 0
    assert save_recurring(is_active=False).count == 0 and run_recurring(TODAY).count == 0
    with pytest.raises(RecurringNotFoundError):
        save_recurring(recurring_id="x")


# ---- UC-19, UC-20, UC-21 ----
def settings():
    return GetSettingsViewService(TODAY).handle(EmptyRequest())


def save_members(*rows: MemberInputDTO):
    return SaveMembersService(TODAY).handle(SaveMembersRequest(rows=list(rows)))


def save_holidays(*rows: HolidayInputDTO):
    return SaveHolidaysService(TODAY).handle(SaveHolidaysRequest(rows=list(rows)))


def member_row(name: str, **fields) -> MemberInputDTO:
    current = next(m for m in settings().members if m.id == name)
    return MemberInputDTO(**{**current.model_dump(), **fields})


def test_ac33_a_member_with_open_work_does_not_leave() -> None:
    task()
    task()
    task(status=TaskStatus.DONE)
    login("lead")
    with pytest.raises(RowErrors) as caught:
        save_members(member_row("binh", full_name="Đổi tên"), member_row("an", is_active=False))
    assert caught.value.message == (
        "Dòng 2: Người an còn 2 việc đang mở hoặc việc định kỳ. Hãy giao lại cho người khác trước."
    )
    assert MemberRepository().get("an").is_active and MemberRepository().get("binh").full_name == "Người binh"


def test_br26_active_declarations_count_too() -> None:
    declare(5, is_active=False)
    login("lead")
    active = declare(6)
    with pytest.raises(RowErrors, match="Người an còn 1 việc đang mở hoặc việc định kỳ"):
        save_members(member_row("an", is_active=False))
    RecurringTaskRepository().save(active.model_copy(update={"is_active": False}))
    assert save_members(member_row("an", is_active=False)).message == "Đã lưu danh sách thành viên."
    assert not MemberRepository().get("an").is_active


def test_uc20_new_members_get_defaults_and_wrong_rows_are_named() -> None:
    login("lead")
    blank = MemberInputDTO(receives_reminder=True, receives_summary=False, sort_order=1, is_active=True)
    save_members(blank, MemberInputDTO(username="dung", full_name="Dung"))
    [new] = MemberRepository().find_by(username="dung")
    assert (new.receives_reminder, new.receives_summary, new.sort_order, new.is_active) == (True, False, 1, True)
    assert MemberRepository().count() == 6, "a stored member absent from the rows is unchanged"
    with pytest.raises(RowErrors) as caught:
        save_members(
            blank,
            MemberInputDTO(username=" AN ", full_name="Trùng"),
            MemberInputDTO(username="moi", full_name="Mới", email="sai"),
            MemberInputDTO(id="x", username="la", full_name="Lạ"),
        )
    assert [line.split(":")[0] for line in caught.value.message.splitlines()] == ["Dòng 2", "Dòng 3", "Dòng 4"]
    save_members(member_row("an", username="binh"), member_row("binh", username="an"))
    assert MemberRepository().get("an").username == "binh", "two people may swap their names in one save"


def test_ac34_a_holiday_is_not_entered_twice_and_stays_stored() -> None:
    login("lead")
    assert save_holidays(HolidayInputDTO(date=d(1, 1), name="Tết Dương lịch")).message == "Đã lưu ngày nghỉ."
    [kept] = settings().holidays
    rows = HolidayInputDTO(**kept.model_dump()), HolidayInputDTO(), HolidayInputDTO(date=d(1, 1), name="Lại")
    with pytest.raises(RowErrors) as caught:
        save_holidays(*rows)
    text = "Ngày nghỉ phải có ngày và tên, và không được trùng ngày."
    assert [line.strip() for line in caught.value.message.splitlines()] == [f"Dòng 1: {text}", f"Dòng 3: {text}"]
    assert [(h.date, h.name) for h in settings().holidays] == [(d(1, 1), "Tết Dương lịch")]


def test_uc21_the_list_is_complete_and_tasks_keep_their_dates() -> None:
    old, item = holiday(d(1, 1), "Tết"), task(planned_date=d(25))
    login("lead")
    save_holidays(HolidayInputDTO(date=d(25), name="Noel"))
    assert [h.date for h in settings().holidays] == [d(25)] and stored(item).planned_date == d(25)
    assert [h.id for h in HolidayRepository().list_deleted()] == [old.id], "flagged, never destroyed"


# ---- UC-22, UC-23 ----
def add_link(item, name: str = "File số liệu", address: str = "https://congty.sharepoint.com/so/t1.xlsx"):
    return AddLinkService(TODAY).handle(AddLinkRequest(task_id=item.id, name=name, address=address))


def opened(item):
    return GetTaskService(TODAY).handle(GetTaskRequest(task_id=item.id))


def test_ac36_ac37_web_and_folder_links() -> None:
    item = task()
    login("an")
    add_link(item)
    add_link(item, "Thư mục", "D:\\SO\\2027")
    detail = opened(item)
    assert [(x.name, x.is_web, x.added_by) for x in detail.links] == [
        ("File số liệu", True, "Người an"),
        ("Thư mục", False, "Người an"),
    ]
    assert detail.links[1].address == "D:\\SO\\2027" and detail.can_add_link and detail.links[0].can_remove
    with pytest.raises(BusinessRuleViolation, match="Hãy nhập tên"):
        add_link(item, address="abc")
    for number in range(18):
        add_link(item, f"File {number}")
    with pytest.raises(BusinessRuleViolation, match="Mỗi việc tối đa 20 đường dẫn"):
        add_link(item)


def test_ac38_only_who_added_a_link_or_a_manager_removes_it() -> None:
    item = task()
    login("lead")
    add_link(item)
    [link] = opened(item).links
    login("an")
    assert not opened(item).links[0].can_remove
    with pytest.raises(BusinessRuleViolation) as caught:
        RemoveLinkService(TODAY).handle(RemoveLinkRequest(link_id=link.id))
    assert caught.value.message == "Bạn không được thêm hoặc gỡ đường dẫn này."
    login("lead")
    RemoveLinkService(TODAY).handle(RemoveLinkRequest(link_id=link.id))
    assert opened(item).links == [] and len(TaskLinkRepository().list_deleted()) == 1
    with pytest.raises(LinkNotFoundError):
        RemoveLinkService(TODAY).handle(RemoveLinkRequest(link_id=link.id))


def test_br29_a_colleague_of_the_project_reads_but_adds_no_link() -> None:
    project()
    task(**IN_X)
    other, private = task(assignee="binh", **IN_X), task(assignee="binh")
    login("an")
    assert not opened(other).can_add_link
    with pytest.raises(BusinessRuleViolation, match="Bạn không được thêm hoặc gỡ"):
        add_link(other)
    with pytest.raises(BusinessRuleViolation, match="Bạn không có quyền xem"):
        add_link(private)


# ---- BR-04 on every use case of the managers ----
MANAGER_CALLS = {
    "UC-11": lambda: save_project(),
    "UC-12": lambda: save_plan(plan_row()),
    "UC-13": lambda: ListRecurringService(TODAY).handle(EmptyRequest()),
    "UC-14": lambda: save_recurring(),
    "UC-15": lambda: run_recurring(TODAY),
    "UC-16": lambda: GetOverviewService(TODAY).handle(OverviewRequest()),
    "UC-17": lambda: ExportOverviewService(TODAY).handle(OverviewRequest()),
    "UC-18": lambda: SendMorningMailService(TODAY).handle(EmptyRequest()),
    "UC-19": lambda: settings(),
    "UC-20": lambda: save_members(),
    "UC-21": lambda: save_holidays(),
}


@pytest.mark.parametrize("code", MANAGER_CALLS)
def test_ac35_a_member_is_refused_on_the_server(code: str) -> None:
    project()
    for name in ("an", "la"):
        login(name)
        with pytest.raises(AppError) as caught:
            MANAGER_CALLS[code]()
        assert caught.value.message == MANAGERS_ONLY


@pytest.mark.parametrize("who", ["lead", "sep", "admin", None])
def test_br04_managers_administrators_and_the_app_itself_are_let_in(who: str | None) -> None:
    if who == "admin":
        set_current_user(CurrentUser("u-admin", is_admin=True))
    else:
        login(who)
    assert settings().members and save_recurring().count == 1
    assert GetOverviewService(TODAY).handle(OverviewRequest()).total == 0
