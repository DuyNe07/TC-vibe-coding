"""Extension 2026-12-25 (3): the steps of a task (BR-42) and its progress log (BR-43), AC-76 .. AC-83."""

import datetime as dt

import pytest

from backend.core.exceptions import AppError
from backend.features.so_tasks.dto.overview_dto import OverviewRequest
from backend.features.so_tasks.dto.project_dto import GetProjectsRequest
from backend.features.so_tasks.dto.task_dto import (
    AddNoteRequest,
    ChangeStatusRequest,
    GetTaskRequest,
    ListMyTasksRequest,
    StepInputDTO,
    UpdateTaskRequest,
)
from backend.features.so_tasks.models.entities import Task, TaskNote
from backend.features.so_tasks.models.enums import TaskCategory, TaskStatus
from backend.features.so_tasks.repositories.task_repositories import TaskNoteRepository, TaskStepRepository
from backend.features.so_tasks.services.add_note_service import AddNoteService
from backend.features.so_tasks.services.change_status_service import ChangeStatusService
from backend.features.so_tasks.services.get_overview_service import GetOverviewService
from backend.features.so_tasks.services.get_projects_service import GetProjectsService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService
from backend.features.so_tasks.tests.helpers import TODAY, d, login, project, start, stored, task

FOUR = ("Tính toán ở Excel", "Check lại với ngành", "Nhập mẫu", "Gửi IT update")
WRONG_STEP = "Mỗi bước phải có tên từ 2 đến 200 ký tự"
CLOSED = "Việc đã xong hoặc đã hủy. Hãy mở lại việc trước khi sửa các bước."


@pytest.fixture(autouse=True)
def _start():
    start()
    project("Costing system", created_by="lead")
    yield
    login(None)


def refused(call, message: str) -> AppError:
    with pytest.raises(AppError) as caught:
        call()
    assert message in caught.value.message
    return caught.value


def work(**fields) -> Task:
    """The example of the user: An, with Bình."""
    values = {"category": TaskCategory.PROJECT, "project_id": "Costing system", "co_worker_ids": ["binh"], **fields}
    return task("Cập nhật master chi phí định mức nhuộm", **values)


def update(item: Task, **changes) -> None:
    names = ("title", "category", "project_id", "assignee_id", "planned_date", "due_date", "priority")
    values = {n: getattr(stored(item), n) for n in names}
    UpdateTaskService(TODAY).handle(UpdateTaskRequest(task_id=item.id, **values, **changes))


def add(item: Task, *titles: str, **fields) -> None:
    update(item, steps=[StepInputDTO(title=title, **fields) for title in titles])


def opened(item: Task, **fields):
    return GetTaskService(TODAY).handle(GetTaskRequest(task_id=item.id, **fields))


def tick(item: Task, number: int, done: bool = True) -> None:
    update(item, steps_done={opened(item).steps[number - 1].id: done})


def card(item: Task):
    tasks = ListMyTasksService(TODAY).handle(ListMyTasksRequest(whole_team=True)).tasks
    return next(t for t in tasks if t.id == item.id)


def finish(item: Task, **fields) -> None:
    ChangeStatusService(TODAY).handle(ChangeStatusRequest(task_ids=[item.id], status=TaskStatus.DONE, **fields))


def log(item: Task) -> list[tuple[str, str]]:
    return [(n.author, n.content) for n in opened(item).notes]


def test_ac76_four_steps_in_their_order() -> None:
    item = work()
    login("an")
    add(item, *FOUR)
    assert [s.title for s in opened(item).steps] == list(FOUR)
    shown = card(item)
    assert (shown.steps_done, shown.step_count, shown.next_step) == (0, 4, FOUR[0])
    assert stored(item).status == TaskStatus.TODO and log(item) == []


def test_ac77_a_tick_is_signed_starts_the_task_and_is_in_the_log() -> None:
    item = work()
    login("an")
    add(item, *FOUR)
    login("binh")
    tick(item, 1)
    first = opened(item).steps[0]
    assert (first.is_done, first.done_by, first.done_at.date()) == (True, "Người binh", TODAY)
    assert stored(item).status == TaskStatus.DOING
    assert (card(item).steps_done, card(item).next_step) == (1, FOUR[1])
    assert log(item) == [("Người binh", f'Xong bước "{FOUR[0]}"')]
    tick(item, 1)  # already done: nothing twice
    assert len(log(item)) == 1
    tick(item, 1, done=False)
    assert opened(item).steps[0].done_at is None and opened(item).steps[0].done_by == ""
    assert log(item)[0] == ("Người binh", f'Bỏ đánh dấu xong bước "{FOUR[0]}"')
    assert stored(item).status == TaskStatus.DOING, "a step taken back does not take the task back"


def test_br42_a_waiting_task_keeps_its_status() -> None:
    item = work(status=TaskStatus.WAITING, waiting_for="Ngành")
    login("an")
    add(item, FOUR[0])
    tick(item, 1)
    assert (stored(item).status, stored(item).waiting_for) == (TaskStatus.WAITING, "Ngành")


def test_ac78_changing_moving_and_removing_steps() -> None:
    item = work()
    login("an")
    add(item, *FOUR)
    one, two, three, four = opened(item).steps
    update(item, steps=[StepInputDTO(id=two.id, title="Hỏi ngành", assignee_id="binh", due_date=d(23))])
    changed = opened(item).steps[1]
    assert (changed.title, changed.assignee_name, changed.due_date, changed.is_late) == (
        "Hỏi ngành", "Người binh", d(23), True,
    )  # fmt: skip
    order = [four, one, two, three]
    update(item, steps=[StepInputDTO(id=s.id, title=s.title, position=i) for i, s in enumerate(order, start=1)])
    assert [s.id for s in opened(item).steps] == [s.id for s in order]
    update(item, removed_steps=[four.id])
    assert [s.id for s in opened(item).steps] == [one.id, two.id, three.id]
    assert len(TaskStepRepository().list_deleted()) == 1, "kept with the delete flag"
    add(item, "Bước cuối")
    assert opened(item).steps[-1].title == "Bước cuối"


def test_ac78_wrong_steps_are_refused_and_nothing_is_saved() -> None:
    item = work()
    login("an")
    refused(lambda: add(item, "Đúng", "x"), WRONG_STEP)
    refused(lambda: add(item, "Đúng", assignee_id="chi"), WRONG_STEP)
    refused(lambda: add(item, *[f"Bước {i}" for i in range(31)]), "tối đa 30 bước")
    refused(lambda: update(item, steps_done={"x": True}), "Không tìm thấy bước này")
    refused(lambda: update(item, removed_steps=["x"]), "Không tìm thấy bước này")
    assert TaskStepRepository().count() == 0
    add(item, *[f"Bước {i}" for i in range(30)])
    refused(lambda: add(item, "Bước nữa"), "tối đa 30 bước")
    first = opened(item).steps[0]
    update(item, steps=[StepInputDTO(id=first.id, title="Đổi tên được")])


def test_ac79_finishing_with_open_steps_is_asked_first() -> None:
    item, plain = work(), task("Không có bước")
    login("an")
    add(item, *FOUR[:3])
    tick(item, 1)
    problem = refused(lambda: finish(item), 'Việc "Cập nhật master chi phí định mức nhuộm" còn 2 bước chưa xong.')
    assert problem.code == "STEPS_LEFT" and stored(item).status == TaskStatus.DOING
    both = ChangeStatusRequest(task_ids=[plain.id, item.id], status=TaskStatus.DONE)
    refused(lambda: ChangeStatusService(TODAY).handle(both), "còn 2 bước chưa xong")
    assert stored(plain).status == TaskStatus.TODO, "all or none"
    finish(item, leave_steps=True)
    assert stored(item).status == TaskStatus.DONE
    assert [s.is_done for s in opened(item).steps] == [True, False, False]


def test_ac80_a_colleague_only_looks_and_a_finished_task_is_closed() -> None:
    item = task("Của Bình", assignee="binh")
    login("binh")
    add(item, FOUR[0])
    login("an")
    detail = opened(item, team_view=True)
    assert [s.title for s in detail.steps] == [FOUR[0]] and not detail.can_edit_steps
    refused(lambda: update(item, steps_done={detail.steps[0].id: True}), "Bạn không được sửa thông tin này")
    login("binh")
    assert opened(item).can_edit_steps
    finish(item, leave_steps=True)
    assert not opened(item).can_edit_steps
    refused(lambda: update(item, steps_done={detail.steps[0].id: True}), CLOSED)


def test_ac81_older_notes_stay_in_the_log_with_the_new_lines() -> None:
    item = work()
    before = dt.datetime(2026, 12, 22, 9, tzinfo=dt.UTC)
    old = {"task_id": item.id, "author": "Người lead", "written_at": before, "content": "Đã xin số"}
    TaskNoteRepository().add(TaskNote.model_validate(old))
    login("an")
    add(item, FOUR[0])
    tick(item, 1)
    AddNoteService(TODAY).handle(AddNoteRequest(task_id=item.id, content="Đã nhập 30/80 mã"))
    notes = opened(item).notes
    assert [(n.content, n.is_auto) for n in notes] == [
        ("Đã nhập 30/80 mã", False),
        (f'Xong bước "{FOUR[0]}"', True),
        ("Đã xin số", False),
    ]


def test_ac82_project_and_overview_still_count_whole_tasks() -> None:
    item = work()
    login("an")
    add(item, *FOUR)
    tick(item, 1)
    tick(item, 2)
    login("lead")
    selected = GetProjectsService(TODAY).handle(GetProjectsRequest(project_id="Costing system")).selected
    assert (selected.progress_percent, selected.done_count, selected.task_count) == (0, 0, 1)
    overview = GetOverviewService(TODAY).handle(OverviewRequest())
    assert (overview.total, overview.done, overview.open) == (1, 0, 1)


def test_ac83_a_task_without_steps_is_as_before() -> None:
    item = task()
    login("an")
    shown = card(item)
    assert (shown.step_count, shown.steps_done, shown.next_step) == (0, 0, "")
    finish(item)
    assert stored(item).status == TaskStatus.DONE and log(item) == []


def test_br42_a_step_of_somebody_who_left_the_task_has_no_person() -> None:
    item = work()
    login("lead")
    add(item, FOUR[0], assignee_id="binh")
    update(item, co_worker_ids=[])
    [step] = opened(item).steps
    assert (step.assignee_id, step.assignee_name) == (None, "")
