"""Extension 2026-12-25 (5): starts, dated steps, overlaps, recurring steps (BR-45 .. BR-49), AC-89 .. AC-103."""

import datetime as dt

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError
from backend.features.so_tasks.builders.mail_builders import ReminderMailBuilder
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.mail_business import MailBusiness
from backend.features.so_tasks.dto.project_dto import PlanRowDTO, SaveProjectPlanRequest
from backend.features.so_tasks.dto.recurring_dto import RecurringStepDTO, SaveRecurringRequest
from backend.features.so_tasks.dto.task_dto import (
    GetTaskRequest,
    ListMyTasksRequest,
    MoveTasksRequest,
    PartMoveDTO,
    StepInputDTO,
    UpdateTaskRequest,
)
from backend.features.so_tasks.dto.week_dto import GetWeekRequest, WeekResponse
from backend.features.so_tasks.exceptions import TimeClashError
from backend.features.so_tasks.models.clock import WorkSpan
from backend.features.so_tasks.models.entities import RecurringTask, Task, TaskStep
from backend.features.so_tasks.models.enums import MoveMode, RepeatKind, TaskCategory, TaskGroup, TaskStatus, Weekday
from backend.features.so_tasks.repositories.master_repositories import MemberRepository, RecurringTaskRepository
from backend.features.so_tasks.repositories.task_repositories import TaskRepository, TaskStepRepository
from backend.features.so_tasks.repositories.workspace_data import load_workspace
from backend.features.so_tasks.services.add_task_service import AddTaskService
from backend.features.so_tasks.services.create_due_recurring_service import CreateDueRecurringService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.get_week_service import GetWeekService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.services.move_tasks_service import MoveTasksService
from backend.features.so_tasks.services.save_project_plan_service import SaveProjectPlanService
from backend.features.so_tasks.services.save_recurring_service import SaveRecurringService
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

DAY = d(29)
SIX = d(6, 1)


@pytest.fixture(autouse=True)
def _start():
    start()
    holiday(d(1, 1), "Tết Dương lịch")
    yield
    login(None)


def at(hour: int, minute: int = 0) -> dt.time:
    return dt.time(hour, minute)


def refused(call, message: str) -> AppError:
    with pytest.raises(AppError) as caught:
        call()
    assert message in caught.value.message
    return caught.value


def clash(call) -> list:
    with pytest.raises(TimeClashError) as caught:
        call()
    return caught.value.clashes


def timed(title: str, hour: int, minute: int = 0, hours: float | None = 1, **fields) -> Task:
    values = {"planned_date": DAY, "start_time": at(hour, minute), "estimated_hours": hours, **fields}
    return task(title, **values)


def pick(item: Task, day: dt.date | None, hour: dt.time | None, **fields):
    return move(MoveMode.PICK_DATE, item, target_date=day, change_time=True, target_time=hour, **fields)


def update(item: Task, today: dt.date = TODAY, **changes) -> None:
    now = stored(item)
    names = ("title", "category", "project_id", "assignee_id", "planned_date", "start_time", "due_date", "priority")
    values = {n: getattr(now, n) for n in names} | {"estimated_hours": now.estimated_hours} | changes
    UpdateTaskService(today).handle(UpdateTaskRequest(task_id=item.id, **values))


def opened(item: Task, today: dt.date = TODAY):
    return GetTaskService(today).handle(GetTaskRequest(task_id=item.id))


def week(day: dt.date, today: dt.date = TODAY) -> WeekResponse:
    return GetWeekService(today).handle(GetWeekRequest(any_day=day))


def cell(day: dt.date, person: str = "an", today: dt.date = TODAY):
    row = next(r for r in week(day, today).rows if r.member_id == person)
    return next(c for c in row.cells if c.date == day)


def steps(item: Task) -> dict[str, TaskStep]:
    return {s.title: s for s in TaskStepRepository().find_by(task_id=item.id)}


def revenue(**fields) -> Task:
    """AC-96: three steps on three days."""
    item = task("Doanh thu Đan", assignee="chi", planned_date=d(4, 1), due_date=d(7, 1), estimated_hours=20, **fields)
    update(
        item,
        steps=[
            StepInputDTO(title="Lấy số liệu", planned_date=d(5, 1), start_time=at(8), estimated_hours=5),
            StepInputDTO(title="Phân tích", planned_date=SIX, estimated_hours=4),
            StepInputDTO(title="Xác nhận", planned_date=d(7, 1), estimated_hours=3),
        ],
    )
    return stored(item)


@pytest.mark.parametrize(
    ("start_at", "hours", "text"),
    [
        (at(8, 30), 3, "8:30-11:30"),
        (at(8), 5, "8:00-14:00"),
        (at(11), 1, "11:00-12:00"),
        (at(12), 1, "12:00-13:00"),
        (at(13, 30), None, "13:30"),
        (at(8), 2.25, "8:00-10:15"),
    ],
)
def test_br45_the_end_skips_the_lunch_break(start_at: dt.time, hours: float | None, text: str) -> None:
    assert WorkSpan(start=start_at, hours=hours).text == text


def test_br45_only_ends_after_midnight_are_refused() -> None:
    assert WorkSpan(start=at(21), hours=3).fits_the_day and not WorkSpan(start=at(22), hours=3).fits_the_day
    assert WorkSpan(start=at(17, 30), hours=1).is_outside_hours and not WorkSpan(start=at(8), hours=8).is_outside_hours


@pytest.mark.parametrize(
    ("one", "other", "expected"),
    [
        ((at(8, 30), 1.5), (at(10), 1), False),
        ((at(8, 30), 1.5), (at(9, 45), 1), True),
        ((at(9), None), (at(8), 2), True),
        ((at(10), None), (at(8), 2), False),
        ((at(9), None), (at(9), None), True),
        ((at(9), None), (at(9, 15), 1), False),
    ],
)
def test_br47_what_overlaps(one, other, expected: bool) -> None:
    first, second = (WorkSpan(start=s, hours=h) for s, h in (one, other))
    assert first.overlaps(second) is second.overlaps(first) is expected


def test_ac89_the_day_is_sorted_by_start_and_shows_the_hours() -> None:
    task("Không giờ", planned_date=DAY)
    timed("Chiều", 13, 30, 3)
    AddTaskService(TODAY).handle(
        add_request(title="Training", assignee_id="an", planned_date=DAY, start_time=at(8, 30), estimated_hours=3)
    )
    shown = cell(DAY).tasks
    assert [(t.title, t.time_text) for t in shown] == [
        ("Training", "8:30-11:30"),
        ("Chiều", "13:30-16:30"),
        ("Không giờ", ""),
    ]


def test_ac90_a_day_ends_at_midnight() -> None:
    late = "Giờ làm kéo sang ngày hôm sau"
    login("an")
    refused(lambda: AddTaskService(TODAY).handle(add_request(start_time=at(22), estimated_hours=3)), late)
    AddTaskService(TODAY).handle(add_request(start_time=at(17, 30), estimated_hours=1))
    item = TaskRepository().list_all()[0]
    refused(lambda: update(item, start_time=at(23), estimated_hours=2), late)
    refused(lambda: pick(item, None, at(23, 30)), late)
    assert stored(item).start_time == at(17, 30)


def training() -> tuple[Task, Task, Task]:
    return timed("Training", 13, 30, 3), timed("Họp", 10), timed("Báo cáo", 11)


def test_ac91_the_tasks_in_the_way_get_a_free_place() -> None:
    first, meeting, report = training()
    found = clash(lambda: pick(first, DAY, at(8, 30)))
    assert [(c.title, c.time_text, c.new_date, c.new_start) for c in found] == [
        ("Họp", "10:00-11:00", DAY, at(13)),
        ("Báo cáo", "11:00-12:00", DAY, at(14)),
    ]
    assert stored(first).start_time == at(13, 30), "nothing is stored before the answer"
    places = [PartMoveDTO(part_id=c.part_id, new_date=c.new_date, new_start=c.new_start) for c in found]
    answer = pick(first, DAY, at(8, 30), adjustments=places)
    assert answer.moved == 3
    assert [stored(t).start_time for t in (first, meeting, report)] == [at(8, 30), at(13), at(14)]
    assert not any(t.clashes for t in cell(DAY).tasks)


def test_ac91_an_answer_that_overlaps_again_is_asked_again() -> None:
    first, meeting, report = training()
    places = [PartMoveDTO(part_id=t.id, new_date=DAY, new_start=at(14)) for t in (meeting, report)]
    assert [c.title for c in clash(lambda: pick(first, DAY, at(8, 30), adjustments=places))] == ["Báo cáo"]
    empty = [PartMoveDTO(part_id=meeting.id, new_date=DAY)]
    refused(lambda: pick(first, DAY, at(8, 30), adjustments=empty), "Hãy chọn ngày và giờ mới")
    assert stored(meeting).start_time == at(10)


def test_ac92_undo_gives_every_start_back_and_counts_no_move() -> None:
    items = first, meeting, report = training()
    login("lead")
    places = [
        PartMoveDTO(part_id=meeting.id, new_date=DAY, new_start=at(13)),
        PartMoveDTO(part_id=report.id, new_date=DAY, new_start=at(14)),
    ]
    pick(first, DAY, at(8, 30), adjustments=places)
    assert [len(history(t)) for t in items] == [1, 1, 1]
    assert [opened(t).task.move_count for t in items] == [0, 0, 0]
    assert UndoLastMoveService(TODAY).handle(EmptyRequest()).count == 3
    assert [stored(t).start_time for t in items] == [at(13, 30), at(10), at(11)]


def test_ac93_keeping_the_overlap_moves_only_the_task_itself() -> None:
    first, meeting, report = training()
    clash(lambda: pick(first, DAY, at(8, 30)))
    assert pick(first, DAY, at(8, 30), allow_clash=True).moved == 1
    assert [stored(t).start_time for t in (first, meeting, report)] == [at(8, 30), at(10), at(11)]
    assert {t.title for t in cell(DAY).tasks if t.clashes} == {"Training", "Họp", "Báo cáo"}


def test_ac94_who_and_when_count() -> None:
    timed("Sáng", 8, 30, 1.5)
    timed("Của Bình", 9, assignee="binh")
    timed("Đã xong", 10, status=TaskStatus.DONE, completed_date=TODAY)

    def add(hour: int, **fields) -> None:
        request = add_request(assignee_id="an", planned_date=DAY, start_time=at(hour), estimated_hours=1, **fields)
        AddTaskService(TODAY).handle(request)

    add(10, title="Ngay sau đó")
    assert [c.title for c in clash(lambda: add(9))] == ["Sáng"]
    other = timed("Từ ngày khác", 9, planned_date=d(30))
    assert [c.title for c in clash(lambda: move(MoveMode.PREVIOUS_DAY, other))] == ["Sáng"]
    update(other, title="Đổi tên thôi", planned_date=d(30))
    move(MoveMode.NEXT_DAY, other)
    assert stored(other).start_time == at(9), "another day keeps the start"


def test_br47_editing_a_task_asks_and_moves_the_others_too() -> None:
    item, meeting = timed("Soạn bài", 8, 0, 1), timed("Họp", 10)
    found = clash(lambda: update(item, estimated_hours=3))
    assert [(c.title, c.new_start) for c in found] == [("Họp", at(11))]
    places = [PartMoveDTO(part_id=meeting.id, new_date=DAY, new_start=at(11))]
    update(item, estimated_hours=3, adjustments=places)
    assert stored(meeting).start_time == at(11) and stored(item).estimated_hours == 3


def test_br47_a_full_day_goes_on_the_next_working_day() -> None:
    item, long = timed("Việc ngắn", 16, 0, 1), timed("Việc dài", 8, 0, 8, planned_date=d(30))
    friday = timed("Thứ 5", 9, planned_date=d(31))
    found = clash(lambda: pick(friday, d(30), at(9)))
    assert [(c.title, c.new_date, c.new_start) for c in found] == [("Việc dài", d(31), at(8))]
    pick(friday, d(30), at(9), allow_clash=True)
    timed("Cả ngày", 8, 0, 8, planned_date=d(31))
    found = clash(lambda: move(MoveMode.PICK_DATE, item, target_date=d(30)))
    assert (found[0].part_id, found[0].new_date) == (long.id, d(4, 1)), "01/01 is a holiday"


def test_ac95_a_task_one_may_not_move_is_only_shown() -> None:
    project("Dự án Z", created_by="lead")
    mine = task(
        "Việc chung",
        category=TaskCategory.PROJECT,
        project_id="Dự án Z",
        co_worker_ids=["binh"],
        planned_date=DAY,
        start_time=at(14),
        estimated_hours=1,
    )
    timed("Họp của Bình", 9, assignee="binh")
    login("an")
    found = clash(lambda: pick(mine, DAY, at(9)))
    assert [(c.title, c.can_edit, c.new_start) for c in found] == [("Họp của Bình", False, None)]
    pick(mine, DAY, at(9), allow_clash=True)
    assert stored(mine).start_time == at(9)


def test_ac96_every_step_is_on_its_own_day() -> None:
    item = revenue()
    assert item.planned_date == d(5, 1)
    days = [cell(day, "chi") for day in (d(5, 1), SIX, d(7, 1))]
    assert [(c.hours, c.overloaded, [t.part_title for t in c.tasks]) for c in days] == [
        (5, False, ["Doanh thu Đan: Lấy số liệu"]),
        (4, False, ["Doanh thu Đan: Phân tích"]),
        (3, False, ["Doanh thu Đan: Xác nhận"]),
    ]
    assert days[0].tasks[0].time_text == "8:00-14:00"
    shown = opened(item).task
    assert (shown.estimated_hours, shown.has_step_hours) == (12, True)
    assert stored(item).estimated_hours == 20, "the typed hours stay stored"
    month = GetWeekService(TODAY).handle(GetWeekRequest(month=SIX)).month
    assert [t.step_id for w in month.weeks for day in w if day.date == SIX for t in day.tasks] == [
        steps(item)["Phân tích"].id
    ]


def test_ac97_one_step_moves_alone() -> None:
    item = revenue()
    login("chi")
    middle = steps(item)["Phân tích"].id

    def go(day: dt.date, reason: str = "") -> None:
        request = MoveTasksRequest(mode=MoveMode.PICK_DATE, step_ids=[middle], target_date=day, reason=reason)
        MoveTasksService(TODAY).handle(request)

    go(d(7, 1))
    assert [steps(item)[t].planned_date for t in ("Lấy số liệu", "Phân tích", "Xác nhận")] == [
        d(5, 1), d(7, 1), d(7, 1),
    ]  # fmt: skip
    refused(lambda: go(d(8, 1)), "Hãy ghi lý do")
    go(d(8, 1), "Chờ số kế toán")
    assert opened(item).history[0].step_title == "Phân tích"
    UndoLastMoveService(TODAY).handle(EmptyRequest())
    assert steps(item)["Phân tích"].planned_date == d(7, 1)
    update(item, steps_done={steps(item)["Lấy số liệu"].id: True})
    assert stored(item).planned_date == d(7, 1) and stored(item).status == TaskStatus.DOING
    assert opened(item).task.move_count == 1


def test_br48_the_buttons_of_a_task_move_its_next_step() -> None:
    item = revenue()
    move(MoveMode.NEXT_DAY, item)
    assert [s.planned_date for s in steps(item).values()].count(SIX) == 2 and stored(item).planned_date == SIX
    for step in steps(item).values():
        update(item, steps_done={step.id: True})
    refused(lambda: move(MoveMode.NEXT_DAY, item), "Bước này đã xong")
    assert stored(item).planned_date == d(7, 1)


def test_ac98_the_dates_and_hours_come_from_the_steps() -> None:
    project("Dự án Z", created_by="lead")
    item = revenue(category=TaskCategory.PROJECT, project_id="Dự án Z")
    held = "Việc này đã xếp ngày cho từng bước"
    refused(lambda: update(item, planned_date=d(4, 1)), held)
    refused(lambda: update(item, estimated_hours=8), "tổng số giờ các bước")
    row = {"task_id": item.id, "title": item.title, "assignee_id": "chi", "due_date": item.due_date}

    def plan(**fields) -> None:
        rows = [PlanRowDTO(**row, **fields)]
        SaveProjectPlanService(TODAY).handle(SaveProjectPlanRequest(project_id="Dự án Z", rows=rows))

    refused(lambda: plan(planned_date=d(4, 1), estimated_hours=12), held)
    plan(planned_date=d(5, 1), estimated_hours=12)  # as shown: no change
    update(item, steps=[StepInputDTO(title="Lưu hồ sơ", estimated_hours=1.5)])
    assert opened(item).unplanned_hours == 1.5
    assert opened(item).task.estimated_hours == 13.5


def test_br46_what_a_step_may_hold() -> None:
    item = task("Việc A", estimated_hours=6)

    def add(**fields) -> None:
        update(item, steps=[StepInputDTO(title="Bước 1", **fields)])

    refused(lambda: add(planned_date=d(26)), "không phải ngày làm việc")
    refused(lambda: add(start_time=at(8)), "Hãy chọn ngày làm của bước")
    refused(lambda: add(planned_date=DAY, estimated_hours=0), "Số giờ dự kiến phải lớn hơn 0")
    refused(lambda: add(planned_date=DAY, start_time=at(20), estimated_hours=5), "kéo sang ngày hôm sau")
    refused(lambda: add(planned_date=d(4, 1)), "Hãy ghi lý do")
    timed("Họp", 9)
    assert [c.title for c in clash(lambda: add(planned_date=DAY, start_time=at(8), estimated_hours=2))] == ["Họp"]
    assert steps(item) == {}
    add(planned_date=DAY)
    step = steps(item)["Bước 1"]
    update(item, steps=[StepInputDTO(id=step.id, title="Bước 1")])  # no day any more: the task is one entry again
    assert [t.step_id for t in cell(DAY).tasks if t.id == item.id] == [None]
    update(item, removed_steps=[step.id])
    assert opened(item).task.estimated_hours == 6


def test_ac99_the_day_and_the_mail_show_the_step_of_today() -> None:
    item = revenue()
    update(item, SIX, steps_done={steps(item)["Lấy số liệu"].id: True})
    people = ListMyTasksService(SIX).handle(ListMyTasksRequest(whole_team=True)).people
    chi = next(p for p in people if p.member_id == "chi")
    assert (chi.hours, [t.part_title for t in chi.tasks]) == (4, ["Doanh thu Đan: Phân tích"])
    mail = MailBusiness(BoardBusiness(load_workspace(), None, SIX))
    rows = mail.tasks_of(MemberRepository().get_or_raise("chi"), TaskGroup.TODAY)
    assert [(v.part_title, v.part_hours) for v in rows] == [("Doanh thu Đan: Phân tích", 4)]
    assert next(p for p in mail.people() if p.full_name == "Người chi").today_hours == 4
    html = str(vars(ReminderMailBuilder("Chi", SIX, [], rows).build()))
    assert "Doanh thu Đan: Phân tích" in html and "Giờ" in html


def declare(today: dt.date = TODAY, **fields) -> None:
    values = {"title": "Doanh thu Đan", "assignee_id": "chi", "repeat": RepeatKind.WORKING_DAY, "due_working_day": 4}
    SaveRecurringService(today).handle(SaveRecurringRequest(**{**values, **fields}))


def monthly(*days: int) -> list[RecurringStepDTO]:
    return [RecurringStepDTO(title=f"Bước {n}", working_day=n, start_time=at(8), estimated_hours=n) for n in days]


def test_ac100_every_month_starts_with_its_steps() -> None:
    declare(steps=monthly(2, 3, 4))
    (item,) = TaskRepository().list_all()
    assert (item.title, item.due_date, item.planned_date) == ("Doanh thu Đan tháng 01/2027", d(7, 1), d(5, 1))
    found = [(s.planned_date, s.start_time, s.estimated_hours) for s in steps(item).values()]
    assert found == [(d(5, 1), at(8), 2), (SIX, at(8), 3), (d(7, 1), at(8), 4)]
    assert opened(item).task.estimated_hours == 9
    CreateDueRecurringService(TODAY).handle(EmptyRequest())
    assert TaskRepository().count() == 1 and TaskStepRepository().count() == 3


def test_ac101_wrong_steps_are_refused_and_old_tasks_stay() -> None:
    message = "Mỗi bước phải có tên từ 2 đến 200 ký tự và ngày làm không sau hạn của việc."
    refused(lambda: declare(steps=monthly(5)), message)
    refused(lambda: declare(steps=[RecurringStepDTO(title="", working_day=1)]), message)
    refused(lambda: declare(steps=[RecurringStepDTO(title="Không ngày")]), message)
    refused(lambda: declare(steps=[RecurringStepDTO(title="Giờ sai", working_day=1, estimated_hours=0)]), "Số giờ")
    assert RecurringTaskRepository().count() == 0
    declare(steps=monthly(2))
    (item,) = RecurringTaskRepository().list_all()
    declare(recurring_id=item.id, steps=monthly(3, 4))
    assert [s.title for s in TaskStepRepository().list_all()] == ["Bước 2"]


def test_ac102_early_steps_and_weekly_steps() -> None:
    monthly_28 = {"repeat": RepeatKind.MONTHLY, "due_day": 28, "due_working_day": None, "steps": monthly(2)}
    declare(d(28), title="Cuối tháng", **monthly_28)  # its first step: 05/01, a week later than 29/12
    assert [t.title for t in TaskRepository().list_all()] == ["Cuối tháng tháng 12/2026"]
    CreateDueRecurringService(d(29)).handle(EmptyRequest())
    assert "Cuối tháng tháng 01/2027" in [t.title for t in TaskRepository().list_all()]
    days = [RecurringStepDTO(title="Đầu tuần", weekday=Weekday.MONDAY), RecurringStepDTO(title="Giữa", weekday="Thứ 4")]
    weekly = {"repeat": RepeatKind.WEEKLY, "due_working_day": None, "due_weekday": Weekday.FRIDAY}
    declare(d(4, 1), title="Tuần", steps=days, **weekly)
    item = next(t for t in TaskRepository().list_all() if t.title == "Tuần tuần 04/01/2027")
    assert [s.planned_date for s in steps(item).values()] == [d(4, 1), SIX]
    late = [RecurringStepDTO(title="Sau hạn", weekday=Weekday.FRIDAY)]
    refused(lambda: declare(steps=late, **{**weekly, "due_weekday": Weekday.MONDAY}), "không sau hạn")


def test_br49_a_start_without_steps_goes_to_the_task() -> None:
    declare(start_time=at(9), estimated_hours=2)
    (item,) = TaskRepository().list_all()
    assert (item.start_time, item.planned_date) == (at(9), d(7, 1))


def test_ac103_what_was_stored_before_is_as_it_was() -> None:
    old = Task.model_validate(
        {
            "title": "Việc cũ", "category": "Phát sinh", "assignee_id": "an", "planned_date": "2026-12-29",
            "due_date": "2026-12-31", "estimated_hours": "9",
        }
    )  # fmt: skip
    TaskRepository().add(old)
    TaskStepRepository().add(TaskStep(task_id=old.id, title="Bước cũ", due_date=d(30)))
    timed("Có giờ", 8)
    shown = cell(DAY)
    assert (shown.hours, shown.overloaded) == (10, True)
    view = next(t for t in shown.tasks if t.id == old.id)
    assert (view.time_text, view.clashes, view.step_id, view.estimated_hours) == ("", False, None, 9)
    login("an")
    move(MoveMode.NEXT_DAY, old)
    assert (stored(old).planned_date, opened(old).task.move_count) == (d(30), 1)
    UndoLastMoveService(TODAY).handle(EmptyRequest())
    assert (stored(old).planned_date, opened(old).task.move_count) == (DAY, 0)
    login(None)
    RecurringTaskRepository().add(RecurringTask(title="Báo cáo", assignee_id="chi", due_day=5))
    CreateDueRecurringService(TODAY).handle(EmptyRequest())
    made = next(t for t in TaskRepository().list_all() if t.recurring_id)
    assert (made.planned_date, made.start_time, steps(made)) == (d(5, 1), None, {})
