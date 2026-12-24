"""UC-01 .. UC-08: the tasks of one person."""

import datetime as dt

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import BusinessRuleViolation, InvalidInputError
from backend.features.so_tasks.dto.task_dto import (
    AddNoteRequest,
    ChangeStatusRequest,
    GetTaskRequest,
    ListMyTasksRequest,
    TaskDateDTO,
    UpdateTaskRequest,
)
from backend.features.so_tasks.exceptions import (
    NotAMemberError,
    NothingSelectedError,
    ReasonRequiredError,
    TaskNotFoundError,
)
from backend.features.so_tasks.models.entities import Task
from backend.features.so_tasks.models.enums import (
    DateKind,
    MoveMode,
    Priority,
    ProjectStatus,
    TaskCategory,
    TaskStatus,
)
from backend.features.so_tasks.repositories.task_repositories import DateChangeRepository, TaskRepository
from backend.features.so_tasks.services.add_note_service import AddNoteService
from backend.features.so_tasks.services.add_task_service import AddTaskService
from backend.features.so_tasks.services.change_status_service import ChangeStatusService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.services.undo_last_move_service import UndoLastMoveService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService
from backend.features.so_tasks.tests.helpers import (
    TODAY,
    add_request,
    d,
    history,
    holiday,
    login,
    move,
    project,
    start,
    stored,
    task,
)

NOT_ALLOWED = "Bạn không được sửa thông tin này. Hãy nhờ sếp hoặc trưởng team."
NOT_CANCEL = "Việc được giao chỉ sếp hoặc trưởng team được hủy hoặc mở lại sau khi hủy."
NO_UNDO = "Không có lần dời nào để hoàn tác, hoặc ngày của việc đã được đổi tiếp."
NOT_MINE = "Bạn chỉ được thêm việc cho mình, trong dự án mình tham gia."


@pytest.fixture(autouse=True)
def _start():
    start()
    yield
    login(None)


def my_tasks(**filters):
    return ListMyTasksService(TODAY).handle(ListMyTasksRequest(**filters))


def titles(response) -> dict[str, list[str]]:
    return {g.label: [t.title for t in g.tasks] for g in response.groups}


def counts() -> set[int]:
    return {t.move_count for g in my_tasks().groups for t in g.tasks}


def update(item: Task, **changes):
    names = set(UpdateTaskRequest.model_fields) - {"task_id", "reason"}
    values = {**stored(item).model_dump(include=names), "task_id": item.id, **changes}
    return UpdateTaskService(TODAY).handle(UpdateTaskRequest(**values))


def set_status(status: TaskStatus, *tasks: Task, waiting_for: str = ""):
    request = ChangeStatusRequest(task_ids=[t.id for t in tasks], status=status, waiting_for=waiting_for)
    return ChangeStatusService(TODAY).handle(request)


def undo(today: dt.date = TODAY):
    return UndoLastMoveService(today).handle(EmptyRequest())


def detail(item: Task):
    return GetTaskService(TODAY).handle(GetTaskRequest(task_id=item.id))


def note(item: Task, content: str):
    return AddNoteService(TODAY).handle(AddNoteRequest(task_id=item.id, content=content))


# ---- UC-01 ----
def test_ac01_each_task_is_in_its_group() -> None:
    task("Việc A", planned_date=d(22), due_date=d(23))
    task("Việc B", planned_date=d(24), due_date=d(28))
    task("Việc C", planned_date=d(25))
    task("Việc D", planned_date=d(28))
    task("Của Bình", assignee="binh")
    login("an")
    response = my_tasks()
    assert titles(response) == {
        "Trễ hạn": ["Việc A"],
        "Hôm nay": ["Việc B"],
        "Tuần này": ["Việc C"],
        "Sắp tới": ["Việc D"],
        "Đã xong": [],
    }
    assert [g.code for g in response.groups] == ["LATE", "TODAY", "WEEK", "LATER", "DONE"]
    assert response.notice == "" and response.groups[0].count == 1
    assert response.groups[0].tasks[0].days_late == 1


def test_ac02_an_unknown_user_gets_the_notice_and_no_list() -> None:
    task()
    login("la")
    response = my_tasks()
    assert response.notice == "Bạn chưa có trong danh sách thành viên. Hãy nhờ trưởng team thêm ở màn hình Cài đặt."
    assert len(response.groups) == 5 and not any(g.tasks for g in response.groups)
    assert not response.options.is_member and not response.options.projects
    login(None)
    assert my_tasks().notice, "no user: the page still renders"


def test_uc01_filters_order_and_recent_finished_tasks() -> None:
    task("Báo cáo thấp", due_date=d(30), priority=Priority.LOW)
    task("Báo cáo cao", due_date=d(30), priority=Priority.HIGH)
    task("Gọi khách", due_date=d(29), status=TaskStatus.DOING)
    task("Xong mới", due_date=d(24, 11), status=TaskStatus.DONE)
    task("Xong lâu", due_date=d(23, 11), status=TaskStatus.DONE)
    login("an")
    assert titles(my_tasks())["Hôm nay"] == ["Gọi khách", "Báo cáo cao", "Báo cáo thấp"]
    assert titles(my_tasks())["Đã xong"] == ["Xong mới"], "30 days back at most"
    assert titles(my_tasks(keyword="bao CAO"))["Hôm nay"] == ["Báo cáo cao", "Báo cáo thấp"]
    assert titles(my_tasks(status=TaskStatus.DOING))["Hôm nay"] == ["Gọi khách"]
    assert not any(titles(my_tasks(category=TaskCategory.PROJECT)).values())


def test_options_default_planned_date_and_choosable_projects() -> None:
    for name in ("Dự án X", "Dự án Y"):
        project(name)
    project("Dự án Z", status=ProjectStatus.DONE)
    task(category=TaskCategory.PROJECT, project_id="Dự án X")
    task(category=TaskCategory.PROJECT, project_id="Dự án Y", status=TaskStatus.CANCELLED)
    task(category=TaskCategory.PROJECT, project_id="Dự án Z")
    login("an")
    options = my_tasks().options
    assert [p.name for p in options.projects] == ["Dự án X"], "joined (a cancelled task does not count) and running"
    assert (options.is_manager, options.my_member_id, options.my_name) == (False, "an", "Người an")
    assert options.default_planned_date == TODAY
    holiday(d(24))
    holiday(d(25))
    assert my_tasks().options.default_planned_date == d(28), "the next working day (BR-05)"
    login("lead")
    assert [p.name for p in my_tasks().options.projects] == ["Dự án X", "Dự án Y"]


# ---- UC-02 ----
def test_ac03_a_member_adds_a_task_for_themselves() -> None:
    login("an")
    response = AddTaskService(TODAY).handle(add_request(estimated_hours=2.5))
    assert response.message == "Đã thêm việc."
    [saved] = TaskRepository().list_all()
    assert (saved.assignee_id, saved.status, saved.created_by) == ("an", TaskStatus.TODO, "an")
    [row] = my_tasks().groups[1].tasks
    assert row.can_edit_all and row.can_cancel and row.estimated_hours == 2.5


PROJECT_Y = {"category": TaskCategory.PROJECT, "project_id": "Dự án Y"}


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        # AC-04, AC-05, AC-06 first
        ({"planned_date": d(28), "due_date": d(25)}, "Deadline phải bằng hoặc sau ngày kế hoạch."),
        ({"category": TaskCategory.PROJECT}, "Hãy chọn dự án đang làm cho việc loại Dự án."),
        ({"planned_date": d(26)}, "Ngày 26/12/2026 không phải ngày làm việc. Hãy chọn ngày khác."),
        ({"title": "ab"}, "Tên việc phải có từ 3 đến 200 ký tự (việc định kỳ tối đa 180 ký tự)."),
        ({"estimated_hours": 0}, "Số giờ dự kiến phải lớn hơn 0 và không quá 200."),
        ({"assignee_id": "binh"}, NOT_MINE),
        (PROJECT_Y, NOT_MINE),
        ({"description": "x" * 2001}, "Mô tả tối đa 2000 ký tự."),
        ({"planned_date": None}, "Hãy nhập ngày kế hoạch."),
        ({"due_date": None}, "Hãy nhập deadline."),
    ],
)
def test_ac04_ac05_ac06_wrong_values_are_refused_and_not_saved(fields, message) -> None:
    project("Dự án Y")
    login("an")
    with pytest.raises(BusinessRuleViolation) as caught:
        AddTaskService(TODAY).handle(add_request(**fields))
    assert caught.value.message == message and TaskRepository().count() == 0


def test_uc02_recurring_is_refused_and_ad_hoc_keeps_no_project() -> None:
    project("Dự án X")
    login("lead")
    with pytest.raises(BusinessRuleViolation):
        AddTaskService(TODAY).handle(add_request(category=TaskCategory.RECURRING))
    AddTaskService(TODAY).handle(add_request(project_id="Dự án X", assignee_id="chi"))
    [saved] = TaskRepository().list_all()
    assert saved.project_id is None and saved.assignee_id == "chi"


def test_uc02_an_account_outside_the_team_adds_nothing() -> None:
    login("la")
    with pytest.raises(NotAMemberError, match="Bạn chưa có trong danh sách thành viên"):
        AddTaskService(TODAY).handle(add_request())


# ---- UC-03 ----
def test_ac07_only_a_manager_changes_the_deadline_of_a_given_task() -> None:
    item = task()
    login("an")
    with pytest.raises(BusinessRuleViolation) as caught:
        update(item, due_date=d(30))
    assert caught.value.message == NOT_ALLOWED and stored(item).due_date == d(31)
    login("lead")
    assert update(item, due_date=d(30)).message == "Đã lưu thay đổi."
    assert stored(item).due_date == d(30)
    assert [(c.kind, c.old_date, c.new_date) for c in history(item)] == [(DateKind.DUE, d(31), d(30))]


def test_ac08_a_member_changes_their_own_task_but_not_who_does_it() -> None:
    item = task(by="an")
    login("an")
    update(item, due_date=d(30), title="Tên khác")
    assert (stored(item).due_date, stored(item).title) == (d(30), "Tên khác")
    with pytest.raises(BusinessRuleViolation, match="Bạn không được sửa"):
        update(item, assignee_id="binh")


def test_br08_unchanged_fields_need_no_right_and_other_peoples_tasks_are_closed() -> None:
    item, other = task(estimated_hours=2), task(assignee="binh")
    login("an")
    update(item, planned_date=d(25))
    assert stored(item).planned_date == d(25) and len(history(item)) == 1
    update(item)
    assert len(history(item)) == 1, "nothing changed, nothing written"
    with pytest.raises(BusinessRuleViolation, match="Bạn không được sửa"):
        update(other, planned_date=d(25))


def test_br08_a_recurring_task_is_a_given_task_even_when_its_doer_declared_it() -> None:
    item = task(by="an", category=TaskCategory.RECURRING, recurring_id="r", period="2026-12")
    login("an")
    with pytest.raises(BusinessRuleViolation, match="Bạn không được sửa"):
        update(item, title="Tên khác")
    with pytest.raises(BusinessRuleViolation, match="Việc được giao"):
        set_status(TaskStatus.CANCELLED, item)
    login("lead")
    with pytest.raises(BusinessRuleViolation, match="Định kỳ"):
        update(item, category=TaskCategory.AD_HOC)
    update(item, title="Tên khác")
    assert stored(item).recurring_id == "r"


def test_uc03_rules_of_the_changed_fields_only() -> None:
    item = task(planned_date=d(26), by="an")  # not a working day any more: it stays valid until it is changed
    login("an")
    update(item, title="Vẫn lưu được")
    with pytest.raises(BusinessRuleViolation, match="27/12/2026"):
        update(item, planned_date=d(27))
    project("Dự án Y")
    with pytest.raises(BusinessRuleViolation, match="trong dự án mình tham gia"):
        update(item, **PROJECT_Y)
    done = task(by="an", status=TaskStatus.DONE)
    with pytest.raises(BusinessRuleViolation, match="đã xong hoặc đã hủy"):
        update(done, planned_date=d(25))


def test_uc03_reason_only_when_the_plan_moves_after_the_deadline() -> None:
    item = task(planned_date=d(24), due_date=d(25))
    login("lead")
    with pytest.raises(ReasonRequiredError):
        update(item, planned_date=d(28))
    update(item, planned_date=d(28), reason="Chờ số kế toán")
    assert [c.reason for c in history(item)] == ["Chờ số kế toán"]
    update(item, planned_date=d(29), due_date=d(29))
    update(item, due_date=d(28))  # only the deadline moves: no reason asked
    assert stored(item).due_date == d(28)


# ---- UC-04 ----
def test_ac09_the_doer_finishes_a_given_task_alone() -> None:
    item = task(status=TaskStatus.WAITING, waiting_for="Kế toán")
    login("an")
    assert set_status(TaskStatus.DONE, item).message == "Đã đổi trạng thái 1 việc."
    saved = stored(item)
    assert (saved.status, saved.completed_date, saved.waiting_for) == (TaskStatus.DONE, TODAY, "")
    set_status(TaskStatus.DOING, item)
    assert stored(item).completed_date is None


def test_ac10_a_member_does_not_cancel_a_given_task_and_nothing_changes() -> None:
    own, given = task(by="an"), task()
    login("an")
    with pytest.raises(BusinessRuleViolation) as caught:
        set_status(TaskStatus.CANCELLED, own, given)
    assert caught.value.message == NOT_CANCEL
    assert stored(own).status == stored(given).status == TaskStatus.TODO
    set_status(TaskStatus.CANCELLED, own)
    login("lead")
    set_status(TaskStatus.CANCELLED, given)
    login("an")
    with pytest.raises(BusinessRuleViolation, match="mở lại"):
        set_status(TaskStatus.TODO, given)
    set_status(TaskStatus.TODO, own)
    assert stored(own).status == TaskStatus.TODO


def test_uc04_waiting_for_selection_and_foreign_tasks() -> None:
    item, other = task(), task(assignee="binh")
    login("an")
    with pytest.raises(NothingSelectedError, match="Hãy chọn ít nhất một việc."):
        set_status(TaskStatus.DONE)
    set_status(TaskStatus.WAITING, item, waiting_for="Kế toán")
    set_status(TaskStatus.WAITING, item, waiting_for="Dệt")
    assert stored(item).waiting_for == "Dệt"
    assert set_status(TaskStatus.WAITING, item, waiting_for="Dệt").count == 0
    with pytest.raises(InvalidInputError):
        set_status(TaskStatus.WAITING, item, waiting_for="x" * 201)
    with pytest.raises(BusinessRuleViolation, match="Bạn không được sửa"):
        set_status(TaskStatus.DONE, item, other)
    assert stored(item).status == TaskStatus.WAITING
    with pytest.raises(TaskNotFoundError):
        ChangeStatusService(TODAY).handle(ChangeStatusRequest(task_ids=["x"], status=TaskStatus.DONE))


# ---- UC-05 ----
def test_ac11_next_day_skips_the_weekend() -> None:
    item = task(planned_date=d(25))
    login("an")
    response = move(MoveMode.NEXT_DAY, item)
    assert stored(item).planned_date == d(28) == response.first_new_date
    assert response.message == "Đã dời 1 việc." and (response.moved, response.after_due) == (1, 0)
    move(MoveMode.PREVIOUS_DAY, item)
    assert stored(item).planned_date == d(25)


def test_ac12_next_week_skips_a_holiday() -> None:
    holiday(d(1, 1))
    item = task(planned_date=d(25), due_date=d(15, 1))
    login("an")
    move(MoveMode.NEXT_WEEK, item)
    assert stored(item).planned_date == d(4, 1)


def test_ac13_after_the_deadline_a_reason_is_needed() -> None:
    item = task(planned_date=d(25), due_date=d(25))
    login("an")
    with pytest.raises(ReasonRequiredError) as caught:
        move(MoveMode.PICK_DATE, item, target_date=d(28))
    assert caught.value.message == "Ngày mới nằm sau deadline. Hãy ghi lý do (từ 3 đến 500 ký tự)."
    assert stored(item).planned_date == d(25) and history(item) == []
    response = move(MoveMode.PICK_DATE, item, target_date=d(28), reason="Chờ số")
    assert response.message == "Đã dời 1 việc. Có 1 việc nằm sau deadline." and response.after_due == 1
    opened = detail(item)
    assert opened.task.plan_after_due and opened.history[0].reason == "Chờ số"
    assert opened.history[0].changed_by == "Người an"


def test_ac14_three_tasks_move_together() -> None:
    items = [task(f"Việc {i}") for i in range(3)]
    login("an")
    assert move(MoveMode.NEXT_DAY, *items).message == "Đã dời 3 việc."
    assert [stored(t).planned_date for t in items] == [d(25)] * 3
    assert counts() == {1}
    assert len({history(t)[0].batch for t in items}) == 1


def test_ac15_one_finished_task_stops_the_whole_move() -> None:
    open_task, done = task(), task("Đã chốt", status=TaskStatus.DONE)
    login("an")
    with pytest.raises(BusinessRuleViolation) as caught:
        move(MoveMode.NEXT_DAY, open_task, done)
    assert caught.value.message == "Việc 'Đã chốt' đã xong hoặc đã hủy nên không dời ngày được."
    assert stored(open_task).planned_date == TODAY


def test_uc05_dates_typed_in_the_table() -> None:
    first, second, done = task(), task(), task(status=TaskStatus.DONE)
    login("an")
    items = [
        TaskDateDTO(task_id=first.id, new_date=d(29)),
        TaskDateDTO(task_id=second.id, new_date=TODAY),
        TaskDateDTO(task_id=done.id, new_date=TODAY),
    ]
    assert move(MoveMode.EACH, items=items).moved == 1, "rows nobody touched are not moves"
    assert stored(first).planned_date == d(29) and history(second) == []
    with pytest.raises(BusinessRuleViolation, match="26/12/2026"):
        move(MoveMode.EACH, items=[TaskDateDTO(task_id=first.id, new_date=d(26))])
    for items in ([], [TaskDateDTO(task_id=first.id, new_date=None)]):
        with pytest.raises(InvalidInputError):
            move(MoveMode.EACH, items=items)
    with pytest.raises(InvalidInputError, match="Hãy chọn ngày mới."):
        move(MoveMode.PICK_DATE, first)


def test_uc05_a_member_moves_only_their_own_tasks() -> None:
    mine, other = task(), task(assignee="binh")
    login("an")
    with pytest.raises(BusinessRuleViolation, match="Bạn không được sửa"):
        move(MoveMode.NEXT_DAY, mine, other)
    assert stored(mine).planned_date == TODAY
    login("lead")
    assert move(MoveMode.NEXT_DAY, mine, other).moved == 2
    with pytest.raises(NothingSelectedError):
        move(MoveMode.NEXT_DAY)


# ---- UC-06 ----
def test_ac16_undo_gives_the_dates_and_the_counts_back() -> None:
    items = [task(f"Việc {i}", planned_date=day) for i, day in enumerate((d(23), d(24), d(25)))]
    login("an")
    move(MoveMode.NEXT_DAY, *items)
    assert undo().message == "Đã trả lại ngày cũ cho 3 việc."
    assert [stored(t).planned_date for t in items] == [d(23), d(24), d(25)]
    assert counts() == {0}
    assert [c.is_undone for t in items for c in history(t)] == [True] * 3, "the undo is no move of its own"
    with pytest.raises(BusinessRuleViolation) as caught:
        undo()
    assert caught.value.message == NO_UNDO


def test_br16_undo_goes_back_one_move_at_a_time() -> None:
    item = task(planned_date=d(24))
    login("an")
    move(MoveMode.NEXT_DAY, item)
    move(MoveMode.NEXT_DAY, item)
    assert stored(item).planned_date == d(28)
    undo()
    assert stored(item).planned_date == d(25)
    undo()
    assert stored(item).planned_date == d(24)


def test_br16_only_mine_only_today_and_only_when_nobody_moved_it_again() -> None:
    first, second = task(), task()
    login("an")
    move(MoveMode.NEXT_DAY, first, second)
    login("lead")
    with pytest.raises(BusinessRuleViolation, match="Không có lần dời nào"):
        undo()
    move(MoveMode.NEXT_DAY, second)
    move(MoveMode.PREVIOUS_DAY, second)  # same date again, but it was changed in between
    login("an")
    with pytest.raises(BusinessRuleViolation, match="đã được đổi tiếp"):
        undo()
    assert stored(first).planned_date == d(25), "none of the tasks goes back"
    login("lead")
    undo()
    undo()
    login("an")
    with pytest.raises(BusinessRuleViolation, match="Không có lần dời nào"):
        undo(today=d(25))
    undo()
    assert stored(first).planned_date == stored(second).planned_date == TODAY


def test_uc06_a_task_given_to_somebody_else_is_not_undone() -> None:
    item = task()
    login("an")
    move(MoveMode.NEXT_DAY, item)
    login("lead")
    update(item, assignee_id="binh")
    login("an")
    with pytest.raises(BusinessRuleViolation, match="Bạn không được sửa"):
        undo()
    assert not DateChangeRepository().list_all()[0].is_undone


# ---- UC-07, UC-08 ----
def test_ac17_notes_are_newest_first_with_name_and_time() -> None:
    item = task()
    login("lead")
    note(item, "Ghi chú một")
    login("an")
    note(item, "Ghi chú hai")
    notes = detail(item).notes
    assert [(n.author, n.content) for n in notes] == [("Người an", "Ghi chú hai"), ("Người lead", "Ghi chú một")]
    assert notes[0].written_at.date() == TODAY
    for text, message in (("  ", "Hãy nhập nội dung ghi chú."), ("x" * 2001, "Ghi chú tối đa 2000 ký tự.")):
        with pytest.raises(InvalidInputError) as caught:
            note(item, text)
        assert caught.value.message == message


def test_br07_viewing_a_task_and_what_its_reader_may_do() -> None:
    project("Dự án X")
    in_x = {"category": TaskCategory.PROJECT, "project_id": "Dự án X"}
    mine, colleague, private = task(**in_x), task(assignee="binh", **in_x), task(assignee="binh")
    login("an")
    view = detail(mine).task
    assert (view.is_mine, view.can_edit_all, view.can_edit_plan, view.can_cancel) == (True, False, True, False)
    view = detail(colleague).task
    assert (view.is_mine, view.can_edit_all, view.can_edit_plan, view.can_cancel) == (False, False, False, False)
    assert (view.project_name, view.assignee_name) == ("Dự án X", "Người binh")
    note(colleague, "Góp ý")
    for call in (lambda: detail(private), lambda: note(private, "Góp ý")):
        with pytest.raises(BusinessRuleViolation) as caught:
            call()
        assert caught.value.message == "Bạn không có quyền xem việc này."
    login("lead")
    view = detail(private).task
    assert view.can_edit_all and view.can_cancel and not view.is_mine
