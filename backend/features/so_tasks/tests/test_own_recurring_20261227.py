"""Extension 2026-12-27 (7): a member declares recurring tasks for themselves (BR-56). AC-119 .. AC-124."""

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.features.so_tasks.dto.recurring_dto import ListRecurringRequest, RecurringStepDTO, SaveRecurringRequest
from backend.features.so_tasks.dto.task_dto import ChangeStatusRequest, UpdateTaskRequest
from backend.features.so_tasks.models.entities import RecurringTask, Task
from backend.features.so_tasks.models.enums import Priority, RecurringAccess, RepeatKind, TaskStatus
from backend.features.so_tasks.repositories.master_repositories import RecurringTaskRepository
from backend.features.so_tasks.repositories.task_repositories import TaskRepository, TaskStepRepository
from backend.features.so_tasks.services.change_status_service import ChangeStatusService
from backend.features.so_tasks.services.create_due_recurring_service import CreateDueRecurringService
from backend.features.so_tasks.services.list_recurring_service import ListRecurringService
from backend.features.so_tasks.services.save_recurring_service import SaveRecurringService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService
from backend.features.so_tasks.tests.helpers import TODAY, d, holiday, login, start, stored

ONLY_MINE = "Bạn chỉ tạo và sửa được việc định kỳ của mình."
ONLY_STEPS = "bạn chỉ sửa được các bước, giờ bắt đầu và thời lượng."
MANAGERS_ONLY = "Chỉ sếp hoặc trưởng team được làm việc này."


@pytest.fixture(autouse=True)
def _start():
    start()
    holiday(d(1, 1), "Tết Dương lịch")
    yield
    login(None)


def refused(call, message: str) -> None:
    with pytest.raises(AppError) as caught:
        call()
    assert message in caught.value.message


def save(item: RecurringTask | None = None, **fields) -> RecurringTask:
    """As the window does: every field, the ones of ``item`` unless said otherwise."""
    before = {r.id for r in RecurringTaskRepository().list_all()}
    values = {"title": "Sao lưu file", "assignee_id": "chi", "repeat": RepeatKind.WORKING_DAY, "due_working_day": 4}
    if item is not None:
        names = ("title", "description", "assignee_id", "due_day", "due_working_day", "due_weekday", "priority")
        values = {n: getattr(item, n) for n in names} | {"repeat": item.kind, "is_active": item.is_active}
        values["recurring_id"] = item.id
    SaveRecurringService(TODAY).handle(SaveRecurringRequest(**{**values, "own": True, **fields}))
    found = RecurringTaskRepository().list_all()
    return next(r for r in found if (r.id == item.id if item else r.id not in before))


def made_by(item: RecurringTask) -> Task:
    return next(t for t in TaskRepository().list_all() if t.recurring_id == item.id)


def access(item: RecurringTask) -> tuple[RecurringAccess, bool, str]:
    rows = ListRecurringService(TODAY).handle(ListRecurringRequest(team_view=True)).items
    row = next(r for r in rows if r.id == item.id)
    return row.access, row.self_made, row.created_by_name


STEP = [RecurringStepDTO(title="Lấy số liệu", working_day=2, estimated_hours=2)]


def test_ac119_a_member_declares_for_themselves_only() -> None:
    login("chi")
    item = save(steps=STEP)
    assert (item.created_by, access(item)) == ("chi", (RecurringAccess.ALL, True, "Người chi"))
    assert made_by(item).due_date == d(7, 1) and TaskStepRepository().count() == 1
    refused(lambda: save(assignee_id="an"), ONLY_MINE)
    refused(lambda: save(assignee_id=None), ONLY_MINE)
    changed = save(item, title="Sao lưu file tuần", priority=Priority.HIGH, is_active=False)
    assert (changed.title, changed.is_active, changed.created_by) == ("Sao lưu file tuần", False, "chi")
    refused(lambda: save(changed, assignee_id="an"), ONLY_MINE)
    login("la")  # no member
    refused(save, ONLY_MINE)
    assert RecurringTaskRepository().count() == 1


def test_ac120_only_the_steps_of_what_a_manager_gave() -> None:
    login("lead")
    item = save(title="Doanh thu Đan")
    login("chi")
    assert access(item) == (RecurringAccess.STEPS, False, "Người lead")
    changed = save(item, steps=STEP)
    assert [s.title for s in changed.steps] == ["Lấy số liệu"] and changed.created_by == "lead"
    save(item, estimated_hours=3)
    for fields in (
        {"title": "Tên khác"},
        {"description": "Ghi thêm"},
        {"due_working_day": 6},
        {"repeat": RepeatKind.MONTHLY, "due_day": 5},
        {"priority": Priority.HIGH},
        {"is_active": False},
        {"assignee_id": "an"},
    ):
        refused(lambda fields=fields: save(item, steps=STEP, **fields), ONLY_STEPS)
    assert RecurringTaskRepository().get(item.id).title == "Doanh thu Đan"


def test_ac121_a_colleague_looks_and_old_declarations_belong_to_a_manager() -> None:
    old = RecurringTaskRepository().add(RecurringTask(title="Khai báo cũ", assignee_id="chi", due_day=5))
    login("an")
    assert access(old) == (RecurringAccess.NONE, False, "")
    refused(lambda: save(old), ONLY_MINE)
    login("chi")
    assert access(old)[0] == RecurringAccess.STEPS
    assert len(save(old, steps=STEP).steps) == 1
    refused(lambda: save(old, title="Tên khác"), ONLY_STEPS)


def change(item: Task, **fields) -> None:
    now = stored(item)
    names = ("title", "category", "assignee_id", "planned_date", "due_date", "priority")
    values = {n: getattr(now, n) for n in names} | fields
    UpdateTaskService(TODAY).handle(UpdateTaskRequest(task_id=item.id, **values))


def cancel(item: Task) -> None:
    ChangeStatusService(TODAY).handle(ChangeStatusRequest(task_ids=[item.id], status=TaskStatus.CANCELLED))


def test_ac122_the_tasks_of_an_own_declaration_are_ones_own() -> None:
    login("chi")
    mine = made_by(save())
    change(mine, due_date=d(8, 1))
    cancel(mine)
    assert (stored(mine).due_date, stored(mine).status) == (d(8, 1), TaskStatus.CANCELLED)
    login("lead")
    given = made_by(save(title="Doanh thu Đan"))
    login("chi")
    refused(lambda: change(given, due_date=d(8, 1)), "Bạn không được sửa thông tin này")
    refused(lambda: cancel(given), "Việc được giao chỉ sếp hoặc trưởng team")


def test_ac123_a_declaration_handed_over_and_the_button_of_the_managers() -> None:
    login("chi")
    item = save()
    login("lead")
    item = save(item, assignee_id="an")
    login("chi")
    assert access(item)[0] == RecurringAccess.NONE
    refused(lambda: save(item), ONLY_MINE)
    refused(lambda: CreateDueRecurringService(TODAY).handle(EmptyRequest()), MANAGERS_ONLY)
    login("an")
    assert access(item) == (RecurringAccess.STEPS, False, "Người chi")
    refused(lambda: SaveRecurringService(TODAY).handle(SaveRecurringRequest(title="Cách cũ")), MANAGERS_ONLY)


def test_ac124_managers_change_everything_as_before() -> None:
    login("chi")
    item = save()
    login("sep")
    assert access(item)[0] == RecurringAccess.ALL
    for own in (True, False):
        item = save(item, title=f"Sếp sửa {own}", due_working_day=5, own=own)
        assert (item.title, item.due_working_day, item.created_by) == (f"Sếp sửa {own}", 5, "chi")
