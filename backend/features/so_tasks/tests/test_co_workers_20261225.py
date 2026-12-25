"""Extension 2026-12-25 (2): one task of a project for several people (BR-41), AC-68 .. AC-75."""

from io import BytesIO

import pytest
from openpyxl import load_workbook

from backend.core.exceptions import AppError
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.mail_business import MailBusiness
from backend.features.so_tasks.dto.overview_dto import OverviewRequest
from backend.features.so_tasks.dto.project_dto import GetProjectsRequest, PlanRowDTO, SaveProjectPlanRequest
from backend.features.so_tasks.dto.settings_dto import MemberInputDTO, SaveMembersRequest
from backend.features.so_tasks.dto.task_dto import (
    AddLinkRequest,
    AddNoteRequest,
    ChangeStatusRequest,
    ListMyTasksRequest,
    UpdateTaskRequest,
)
from backend.features.so_tasks.dto.week_dto import GetWeekRequest
from backend.features.so_tasks.models.entities import Task
from backend.features.so_tasks.models.enums import MoveMode, TaskCategory, TaskGroup, TaskStatus
from backend.features.so_tasks.repositories.master_repositories import MemberRepository
from backend.features.so_tasks.repositories.task_repositories import TaskRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace
from backend.features.so_tasks.services.add_link_service import AddLinkService
from backend.features.so_tasks.services.add_note_service import AddNoteService
from backend.features.so_tasks.services.add_task_service import AddTaskService
from backend.features.so_tasks.services.change_status_service import ChangeStatusService
from backend.features.so_tasks.services.export_overview_service import ExportOverviewService
from backend.features.so_tasks.services.get_overview_service import GetOverviewService
from backend.features.so_tasks.services.get_projects_service import GetProjectsService
from backend.features.so_tasks.services.get_week_service import GetWeekService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.services.save_members_service import SaveMembersService
from backend.features.so_tasks.services.save_project_plan_service import SaveProjectPlanService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService
from backend.features.so_tasks.tests.helpers import TODAY, add_request, d, login, move, project, start, stored, task

STAFF_ONLY = "Bạn chỉ giao được việc cho mình và cho nhân viên, trong dự án mình tạo."
WRONG_TEAM = "Người cùng làm phải là thành viên đang làm, không trùng với người làm chính."
NOT_YOURS = "Bạn không được sửa thông tin này. Hãy nhờ sếp hoặc trưởng team."
Z = "Dự án Z"


@pytest.fixture(autouse=True)
def _start():
    start()
    leads = [MemberRepository().get_or_raise(name) for name in ("sep", "lead")]
    MemberRepository().save_many(m.model_copy(update={"is_lead": True}) for m in leads)
    project(Z, created_by="an", created_by_name="Người an", owner_id="lead")
    project("Dự án Y")
    yield
    login(None)


def refused(call, message: str) -> None:
    with pytest.raises(AppError) as caught:
        call()
    assert message in caught.value.message


def give(*team: str, to: str = "an", project_id: str = Z, **fields) -> Task:
    known = {t.id for t in TaskRepository().list_all()}
    values = {"category": TaskCategory.PROJECT, "project_id": project_id, "assignee_id": to, **fields}
    AddTaskService(TODAY).handle(add_request(co_worker_ids=list(team), **values))
    return next(t for t in TaskRepository().list_all() if t.id not in known)


def shared(**fields) -> Task:
    """Làm mẫu vải: An, with Bình and Chi."""
    values = {"category": TaskCategory.PROJECT, "project_id": Z, "co_worker_ids": ["binh", "chi"], **fields}
    return task("Làm mẫu vải", by="an", **values)


def update(item: Task, **fields):
    names = ("title", "category", "project_id", "assignee_id", "planned_date", "due_date", "priority")
    values = {n: getattr(stored(item), n) for n in names}
    return UpdateTaskService(TODAY).handle(UpdateTaskRequest(task_id=item.id, **{**values, **fields}))


def board(**fields):
    return ListMyTasksService(TODAY).handle(ListMyTasksRequest(whole_team=True, **fields))


def week():
    return GetWeekService(TODAY).handle(GetWeekRequest(any_day=TODAY))


def overview(**fields):
    return GetOverviewService(TODAY).handle(OverviewRequest(team_view=True, **fields))


def test_ac68_one_task_on_the_board_and_in_the_calendar_of_everybody() -> None:
    login("an")
    item = give("binh", "chi", title="Làm mẫu vải")
    assert stored(item).people == ("an", "binh", "chi")
    [shown] = GetProjectsService(TODAY).handle(GetProjectsRequest(project_id=Z, team_view=True)).tasks
    assert (shown.people_names, shown.co_worker_ids) == ("Người an, Người binh, Người chi", ["binh", "chi"])
    for person in ("an", "binh", "chi"):
        login(person)
        assert [t.id for t in board().tasks] == [item.id]
        month = GetWeekService(TODAY).handle(GetWeekRequest(month=TODAY)).month
        assert [t.id for w in month.weeks for day in w for t in day.tasks] == [item.id]
    login("sep")
    month = GetWeekService(TODAY).handle(GetWeekRequest(month=TODAY)).month
    assert [t.id for w in month.weeks for day in w for t in day.tasks] == [item.id], "once for the manager"
    assert [t.id for t in board(member_id="chi").tasks] == [item.id]


def test_ac69_a_co_worker_moves_and_finishes_it_for_everybody() -> None:
    item = shared()
    login("binh")
    move(MoveMode.NEXT_DAY, item)
    AddNoteService(TODAY).handle(AddNoteRequest(task_id=item.id, content="Đang nhuộm"))
    AddLinkService(TODAY).handle(AddLinkRequest(task_id=item.id, name="Số liệu", address="https://a.vn"))
    refused(lambda: update(item, due_date=d(30)), NOT_YOURS)
    refused(lambda: update(item, co_worker_ids=["binh"]), NOT_YOURS)
    ChangeStatusService(TODAY).handle(ChangeStatusRequest(task_ids=[item.id], status=TaskStatus.DONE))
    assert (stored(item).status, stored(item).planned_date) == (TaskStatus.DONE, d(25))
    login("chi")
    assert board().summary.done == 1


def test_ac70_the_hours_count_in_full_for_each_and_the_task_once_for_the_team() -> None:
    item = shared(estimated_hours=9, due_date=TODAY)
    login("sep")
    answer = board()
    assert [t.id for t in answer.tasks] == [item.id] and answer.summary.due_today == 1
    today = {p.member_id: (p.hours, p.overloaded, len(p.tasks)) for p in answer.people}
    assert {k: v for k, v in today.items() if v[2]} == {k: (9, True, 1) for k in ("an", "binh", "chi")}
    rows = {r.member_id: r.cells[3] for r in week().rows}  # Thursday 24/12
    assert {k: (c.hours, c.overloaded) for k, c in rows.items() if c.tasks} == {
        k: (9, True) for k in ("an", "binh", "chi")
    }


def test_ac71_overview_and_excel() -> None:
    shared(estimated_hours=4)
    login("sep")
    answer = overview()
    totals = {m.full_name: (m.total, m.hours) for m in answer.members}
    assert totals["Người an"] == totals["Người binh"] == totals["Người chi"] == (1, 4)
    assert totals["Cả team"] == (1, 4) and answer.total == 1
    assert overview(member_id="chi").total == 1 and overview(member_id="lead").total == 0
    book = load_workbook(BytesIO(ExportOverviewService(TODAY).handle(OverviewRequest()).content))
    rows = list(book["Cong viec"].iter_rows(values_only=True))
    assert len(rows) == 2 and rows[1][rows[0].index("Người làm")] == "Người an, Người binh, Người chi"


def test_ac72_the_morning_mail_reaches_everybody_and_lists_it_once() -> None:
    item = shared(planned_date=d(22), due_date=d(23))
    login(None)
    mail = MailBusiness(BoardBusiness(load_workspace(), None, TODAY))
    members = {m.id: m for m in MemberRepository().list_all()}
    for person in ("an", "binh", "chi"):
        assert [t.id for t in mail.tasks_of(members[person], TaskGroup.LATE)] == [item.id]
    assert mail.tasks_of(members["sep"], TaskGroup.LATE) == []
    assert [t.people_names for t in mail.late_tasks()] == ["Người an, Người binh, Người chi"]


def test_ac73_whom_a_member_may_add() -> None:
    login("an")
    for team, message in (
        (("lead",), STAFF_ONLY),
        (("an",), WRONG_TEAM),
        (("binh", "binh"), WRONG_TEAM),
        (("x",), WRONG_TEAM),
    ):
        refused(lambda team=team: give(*team), message)
    assert TaskRepository().count() == 0
    item = give("binh")
    refused(lambda: update(item, co_worker_ids=["binh", "sep"]), STAFF_ONLY)
    update(item, co_worker_ids=["chi"])
    assert stored(item).co_worker_ids == ["chi"]
    old = {n: getattr(stored(item), n) for n in ("title", "assignee_id", "planned_date", "due_date", "priority")}
    plan = [
        PlanRowDTO(task_id=item.id, **old, co_worker_ids=["binh", "chi"]),
        PlanRowDTO(title="Dòng mới", assignee_id="chi", planned_date=TODAY, due_date=d(31), co_worker_ids=["an"]),
    ]
    SaveProjectPlanService(TODAY).handle(SaveProjectPlanRequest(project_id=Z, rows=plan))
    assert {t.people for t in TaskRepository().list_all()} == {("an", "binh", "chi"), ("chi", "an")}
    task(category=TaskCategory.PROJECT, project_id="Dự án Y")
    refused(lambda: give("binh", project_id="Dự án Y"), STAFF_ONLY)
    login("sep")
    assert give("lead", project_id="Dự án Y").people == ("an", "lead"), "a manager chooses anybody"


def test_br41_a_lead_added_by_a_manager_stays_and_the_task_keeps_its_team() -> None:
    item = shared(co_worker_ids=["binh", "lead"])
    login("an")
    update(item, co_worker_ids=["binh", "lead", "chi"])
    refused(lambda: update(item, co_worker_ids=["binh", "chi"]), STAFF_ONLY)
    update(item, title="Tên mới")
    assert stored(item).co_worker_ids == ["binh", "lead", "chi"], "an older caller says nothing about them"
    update(item, assignee_id="binh")
    assert stored(item).people == ("binh", "lead", "chi"), "one of them takes it over"


def test_br41_leaving_the_project() -> None:
    task(category=TaskCategory.PROJECT, project_id="Dự án Y")
    item = shared()
    login("an")
    refused(lambda: update(item, project_id="Dự án Y"), STAFF_ONLY)
    update(item, category=TaskCategory.AD_HOC, project_id=None)
    assert stored(item).people == ("an",)


def test_ac74_a_co_worker_does_not_leave_the_team() -> None:
    item = shared()
    login("sep")
    rows = [MemberInputDTO(id="chi", username="chi", full_name="Người chi", is_active=False)]
    refused(lambda: SaveMembersService(TODAY).handle(SaveMembersRequest(rows=rows)), "Người chi còn 1 việc đang mở")
    update(item, co_worker_ids=["binh"])
    SaveMembersService(TODAY).handle(SaveMembersRequest(rows=rows))
    assert not MemberRepository().get_or_raise("chi").is_active


def test_ac75_stored_tasks_and_other_categories_have_one_person() -> None:
    old = task().model_dump(exclude={"co_worker_ids"})
    assert Task.model_validate(old).people == ("an",)
    login("sep")
    AddTaskService(TODAY).handle(add_request(assignee_id="an", co_worker_ids=["binh"], title="Phát sinh"))
    [made] = [t for t in TaskRepository().list_all() if t.title == "Phát sinh"]
    assert made.people == ("an",)
