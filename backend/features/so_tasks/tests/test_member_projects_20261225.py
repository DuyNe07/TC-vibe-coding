"""Extension 2026-12-25: members make projects and give tasks (BR-39), the person in charge (BR-40), AC-60 .. AC-67."""

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.features.so_tasks.constants import NOT_A_MEMBER
from backend.features.so_tasks.dto.project_dto import (
    GetProjectsRequest,
    PlanRowDTO,
    SaveProjectPlanRequest,
    SaveProjectRequest,
)
from backend.features.so_tasks.dto.settings_dto import MemberInputDTO, SaveMembersRequest
from backend.features.so_tasks.dto.task_dto import AddNoteRequest, ChangeStatusRequest, UpdateTaskRequest
from backend.features.so_tasks.models.entities import Project, Task
from backend.features.so_tasks.models.enums import MoveMode, ProjectStatus, TaskCategory, TaskStatus
from backend.features.so_tasks.repositories.master_repositories import MemberRepository, ProjectRepository
from backend.features.so_tasks.repositories.task_repositories import TaskRepository
from backend.features.so_tasks.services.add_note_service import AddNoteService
from backend.features.so_tasks.services.add_task_service import AddTaskService
from backend.features.so_tasks.services.change_status_service import ChangeStatusService
from backend.features.so_tasks.services.get_projects_service import GetProjectsService
from backend.features.so_tasks.services.get_settings_view_service import GetSettingsViewService
from backend.features.so_tasks.services.save_members_service import SaveMembersService
from backend.features.so_tasks.services.save_project_plan_service import SaveProjectPlanService
from backend.features.so_tasks.services.save_project_service import SaveProjectService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService
from backend.features.so_tasks.tests.helpers import TODAY, add_request, d, login, move, project, start, stored, task

MANAGERS_ONLY = "Chỉ sếp hoặc trưởng team được làm việc này."
MAKER_ONLY = "Chỉ người tạo dự án, sếp hoặc trưởng team được làm việc này."
CHOOSE_OWNER = "Hãy chọn người phụ trách là trưởng phòng hoặc trưởng team."
OWNER_CLOSES = "Chỉ người phụ trách dự án được đóng hoặc mở lại dự án."
STAFF_ONLY = "Bạn chỉ giao được việc cho mình và cho nhân viên, trong dự án mình tạo."
OWN_ONLY = "Bạn chỉ được thêm việc cho mình, trong dự án mình tham gia."
NOT_YOURS = "Bạn không được sửa thông tin này. Hãy nhờ sếp hoặc trưởng team."


@pytest.fixture(autouse=True)
def _start():
    start()
    leads = [MemberRepository().get_or_raise(name) for name in ("sep", "lead")]
    MemberRepository().save_many(m.model_copy(update={"is_lead": True}) for m in leads)
    yield
    login(None)


def refused(call, message: str) -> None:
    with pytest.raises(AppError) as caught:
        call()
    assert message in caught.value.message


def save(name: str = "Dự án Z", **fields) -> Project:
    values = {"name": name, "start_date": d(1), "end_date": d(31), "owner_id": "lead", **fields}
    return ProjectRepository().get_or_raise(SaveProjectService(TODAY).handle(SaveProjectRequest(**values)).project_id)


def ans_project() -> Project:
    login("an")
    return save()


def seen(project_id: str | None = None):
    return GetProjectsService(TODAY).handle(GetProjectsRequest(project_id=project_id, team_view=True))


def give(to: str, project_id: str | None, **fields) -> Task:
    known = {t.id for t in TaskRepository().list_all()}
    kind = TaskCategory.PROJECT if project_id else TaskCategory.AD_HOC
    AddTaskService(TODAY).handle(add_request(category=kind, project_id=project_id, assignee_id=to, **fields))
    return next(t for t in TaskRepository().list_all() if t.id not in known)


def plan(project_id: str, *rows: PlanRowDTO):
    return SaveProjectPlanService(TODAY).handle(SaveProjectPlanRequest(project_id=project_id, rows=list(rows)))


def row(item: Task | None = None, **fields) -> PlanRowDTO:
    if item is not None:
        old = {n: getattr(item, n) for n in ("title", "assignee_id", "planned_date", "due_date", "priority")}
        return PlanRowDTO(task_id=item.id, **{**old, **fields})
    return PlanRowDTO(**{"title": "Dòng mới", "planned_date": TODAY, "due_date": d(31), **fields})


def update(item: Task, **fields):
    names = ("title", "category", "project_id", "assignee_id", "planned_date", "due_date", "priority")
    values = {n: getattr(stored(item), n) for n in names}
    return UpdateTaskService(TODAY).handle(UpdateTaskRequest(task_id=item.id, **{**values, **fields}))


def status(item: Task, new: TaskStatus):
    return ChangeStatusService(TODAY).handle(ChangeStatusRequest(task_ids=[item.id], status=new))


# ---- BR-39 ----
def test_ac60_a_member_looks_at_every_project() -> None:
    project("Dự án Y")
    task("Của Bình", assignee="binh", category=TaskCategory.PROJECT, project_id="Dự án Y")
    login("an")
    answer = seen("Dự án Y")
    assert [p.id for p in answer.projects] == ["Dự án Y"]
    assert [t.title for t in answer.tasks] == ["Của Bình"]
    assert not answer.tasks[0].can_edit_plan
    assert (answer.selected.can_plan, answer.selected.can_close) == (False, False)
    login("khach")
    refused(seen, NOT_A_MEMBER)


def test_ac61_a_member_makes_a_project_and_chooses_who_is_in_charge() -> None:
    login("an")
    for nobody in ("", "binh", "khong-co"):
        refused(lambda owner=nobody: save(owner_id=owner), CHOOSE_OWNER)
    assert ProjectRepository().count() == 0
    made = save()
    assert (made.owner_id, made.created_by, made.created_by_name) == ("lead", "an", "Người an")
    shown = seen(made.id).selected
    assert (shown.owner_name, shown.created_by_name, shown.can_plan, shown.can_close) == (
        "Người lead", "Người an", True, False,
    )  # fmt: skip
    assert save(project_id=made.id, name="Tên mới", description="Mô tả").name == "Tên mới"
    login("khach")
    refused(save, NOT_A_MEMBER)


def test_ac62_giving_tasks_to_colleagues_in_ones_own_project() -> None:
    made = ans_project()
    assert give("binh", made.id).assignee_id == "binh"
    plan(made.id, row(assignee_id="chi"))
    assert {t.assignee_id for t in seen(made.id).tasks} == {"binh", "chi"}
    refused(lambda: give("lead", made.id), STAFF_ONLY)
    refused(lambda: plan(made.id, row(assignee_id="lead")), STAFF_ONLY)
    login("binh")
    refused(lambda: give("chi", made.id), OWN_ONLY)
    refused(lambda: plan(made.id, row(assignee_id="chi")), MAKER_ONLY)
    refused(lambda: save(project_id=made.id, name="Đổi tên"), MAKER_ONLY)
    assert give("binh", made.id).assignee_id == "binh", "one takes part in it: a task for oneself"
    assert TaskRepository().count() == 3


def test_ac63_the_maker_changes_reassigns_and_cancels() -> None:
    made = ans_project()
    item = give("binh", made.id)
    update(item, due_date=d(30), assignee_id="chi")
    assert (stored(item).due_date, stored(item).assignee_id) == (d(30), "chi")
    move(MoveMode.NEXT_DAY, item)
    assert stored(item).planned_date == d(25)
    refused(lambda: update(item, assignee_id="sep"), STAFF_ONLY)
    login("chi")
    refused(lambda: update(item, due_date=d(29)), NOT_YOURS)
    login("an")
    status(item, TaskStatus.CANCELLED)
    assert stored(item).status == TaskStatus.CANCELLED


def test_br39_tasks_of_a_lead_and_tasks_elsewhere_stay_closed() -> None:
    made = ans_project()
    login("sep")
    boss = give("lead", made.id)
    login("an")
    refused(lambda: update(boss, due_date=d(30)), NOT_YOURS)
    refused(lambda: status(boss, TaskStatus.CANCELLED), NOT_YOURS)
    refused(lambda: plan(made.id, row(boss, title="Đổi tên việc")), NOT_YOURS)
    plan(made.id, row(boss), row(assignee_id="binh"))  # an untouched row never stops the others
    assert stored(boss).title == "Việc mới"


def test_br39_a_task_cannot_leave_the_project_and_stay_with_a_colleague() -> None:
    made = ans_project()
    project("Dự án Y")
    task(category=TaskCategory.PROJECT, project_id="Dự án Y")
    item = give("binh", made.id)
    refused(lambda: update(item, category=TaskCategory.AD_HOC, project_id=None), OWN_ONLY)
    refused(lambda: update(item, project_id="Dự án Y"), OWN_ONLY)
    assert stored(item).project_id == made.id


def test_br39_the_maker_writes_notes_and_sees_the_project_in_the_form() -> None:
    made = ans_project()
    item = give("binh", made.id)
    AddNoteService(TODAY).handle(AddNoteRequest(task_id=item.id, content="Góp ý"))
    assert [(p.id, p.can_assign) for p in seen().options.projects] == [(made.id, True)]
    login("binh")
    assert [(p.id, p.can_assign) for p in seen().options.projects] == [(made.id, False)]


# ---- BR-40 ----
def test_ac64_only_the_person_in_charge_closes_and_reopens() -> None:
    made = ans_project()
    done, active = ProjectStatus.DONE, ProjectStatus.ACTIVE
    refused(lambda: save(project_id=made.id, status=done), OWNER_CLOSES)
    login("sep")
    refused(lambda: save(project_id=made.id, status=done), OWNER_CLOSES)
    login("lead")
    item = give("an", made.id)
    refused(lambda: save(project_id=made.id, status=done), "dự án còn việc đang mở thì chưa đóng được")
    status(item, TaskStatus.DONE)
    assert save(project_id=made.id, status=done).status == done
    login("sep")
    refused(lambda: save(project_id=made.id, status=active), OWNER_CLOSES)
    login("lead")
    assert save(project_id=made.id, status=active).status == active


def test_ac65_older_projects_and_changing_the_person_in_charge() -> None:
    project()
    item = task(category=TaskCategory.PROJECT, project_id="Dự án X", status=TaskStatus.DONE)
    login("sep")
    old = seen("Dự án X").selected
    assert (old.owner_id, old.owner_name, old.can_plan, old.can_close) == (None, "", True, True)
    refused(lambda: save("Dự án X", project_id="Dự án X", owner_id=""), CHOOSE_OWNER)
    assert save("Dự án X", project_id="Dự án X", owner_id="lead").owner_id == "lead"
    assert not seen("Dự án X").selected.can_close and stored(item).project_id == "Dự án X"
    made = ans_project()
    refused(lambda: save(project_id=made.id, owner_id="sep"), MANAGERS_ONLY)
    login("sep")
    assert save(project_id=made.id, owner_id="sep").owner_id == "sep"


def test_br40_a_manager_closes_an_older_project_without_anybody_in_charge() -> None:
    project()
    login("sep")
    SaveProjectService(TODAY).handle(
        SaveProjectRequest(
            project_id="Dự án X", name="Dự án X", start_date=d(1), end_date=d(31), status=ProjectStatus.DONE
        )
    )
    assert ProjectRepository().get_or_raise("Dự án X").status == ProjectStatus.DONE


def test_br40_a_person_in_charge_without_the_managers_role_still_runs_the_project() -> None:
    MemberRepository().save(MemberRepository().get_or_raise("chi").model_copy(update={"is_lead": True}))
    login("an")
    made = save(owner_id="chi")
    login("chi")
    shown = seen(made.id).selected
    assert (shown.can_plan, shown.can_close) == (True, True)
    assert save(project_id=made.id, owner_id="chi", status=ProjectStatus.DONE).status == ProjectStatus.DONE


def test_ac66_who_runs_a_project_stays_a_lead_and_in_the_team() -> None:
    made = ans_project()
    login("sep")
    for change in ({"is_lead": False}, {"is_active": False}):
        rows = [MemberInputDTO(id="lead", username="lead", full_name="Người lead", **change)]
        refused(
            lambda rows=rows: SaveMembersService(TODAY).handle(SaveMembersRequest(rows=rows)),
            "Người lead đang phụ trách 1 dự án. Hãy đổi người phụ trách trước.",
        )
    save(project_id=made.id, owner_id="sep")
    rows = [MemberInputDTO(id="lead", username="lead", full_name="Người lead", is_lead=False)]
    SaveMembersService(TODAY).handle(SaveMembersRequest(rows=rows))
    shown = {m.id: m.is_lead for m in GetSettingsViewService(TODAY).handle(EmptyRequest()).members}
    assert (shown["lead"], shown["sep"], shown["an"]) == (False, True, False)


def test_ac67_other_tasks_and_older_rows_stay_as_they_were() -> None:
    login("an")
    refused(lambda: give("binh", None), OWN_ONLY)
    assert give("an", None).assignee_id == "an"
    old = Project.model_validate({"name": "Cũ", "start_date": d(1), "end_date": d(2)} | {"name": "Dự án cũ"})
    assert (old.owner_id, old.created_by) == (None, "")
    login("sep")
    assert save("Của sếp", owner_id="sep").created_by == "sep"
    assert give("lead", ProjectRepository().list_all()[0].id).assignee_id == "lead"
