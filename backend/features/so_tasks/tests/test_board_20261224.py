"""Extension 2026-12-24: task board, month, project progress, the team today (BR-30 .. BR-36, AC-39 .. AC-51)."""

import datetime as dt

import pytest

from backend.core.exceptions import AppError
from backend.features.so_tasks.dto.project_dto import GetProjectsRequest
from backend.features.so_tasks.dto.task_dto import ChangeStatusRequest, ListMyTasksRequest
from backend.features.so_tasks.dto.week_dto import GetWeekRequest
from backend.features.so_tasks.models.enums import MoveMode, Priority, TaskCategory, TaskStatus
from backend.features.so_tasks.services.change_status_service import ChangeStatusService
from backend.features.so_tasks.services.get_projects_service import GetProjectsService
from backend.features.so_tasks.services.get_week_service import GetWeekService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.tests.helpers import PEOPLE, TODAY, d, holiday, login, move, project, start, stored, task


@pytest.fixture(autouse=True)
def _start():
    start()
    yield
    login(None)


def board(**fields):
    return ListMyTasksService(TODAY).handle(ListMyTasksRequest(**{"whole_team": True, **fields}))


def month(day: dt.date = TODAY, **fields):
    return GetWeekService(TODAY).handle(GetWeekRequest(month=day, **fields)).month


def progress(name: str = "Dự án X", today: dt.date = TODAY, **fields):
    return GetProjectsService(today).handle(GetProjectsRequest(project_id=name, **fields))


def names(tasks) -> list[str]:
    return [t.title for t in tasks]


def test_ac39_a_manager_sees_the_whole_team_or_one_person() -> None:
    for person in PEOPLE:
        task(f"Việc {person}", assignee=person)
    login("lead")
    assert {t.assignee_id for t in board().tasks} == set(PEOPLE)
    one = board(member_id="binh")
    assert names(one.tasks) == ["Việc binh"]
    assert [p.member_id for p in one.people] == ["binh"]


def test_ac40_a_member_only_gets_their_own_tasks_whatever_is_asked() -> None:
    task("Của An")
    task("Của Bình", assignee="binh")
    login("an")
    for answer in (board(), board(member_id="binh")):
        assert names(answer.tasks) == ["Của An"]
        assert answer.people == []


def test_somebody_outside_the_member_list() -> None:
    task()
    login("khach")  # an account without the role
    assert board().notice != ""
    assert board().tasks == []
    login(None)  # system code: a manager who is not a member
    assert board().notice == ""
    assert len(board().tasks) == 1


def test_ac41_every_status_is_in_the_list_and_the_order_is_deadline_then_priority() -> None:
    for status in TaskStatus:
        task(status.value, status=status)
    login("an")
    assert {t.status for t in board().tasks} == set(TaskStatus)
    task("Thấp", due_date=d(20), priority=Priority.LOW)
    task("Cao", due_date=d(20), priority=Priority.HIGH)
    assert names(board().tasks)[:2] == ["Cao", "Thấp"]


def test_ac42_summary_ignores_category_and_keyword() -> None:
    task("Trễ", due_date=d(23))
    task("Hôm nay", due_date=TODAY)
    task("Chờ", status=TaskStatus.WAITING)
    task("Xong", status=TaskStatus.DONE, completed_date=TODAY)
    task("Hủy", status=TaskStatus.CANCELLED)
    task("Xong từ lâu", status=TaskStatus.DONE, due_date=d(1, 10), planned_date=d(1, 10))
    login("lead")
    for answer in (board(), board(category=TaskCategory.RECURRING), board(keyword="không có")):
        assert answer.summary.model_dump() == {"late": 1, "due_today": 1, "waiting": 1, "done": 1}
    assert board(category=TaskCategory.RECURRING).tasks == []
    assert board(member_id="binh").summary.late == 0


def test_ac43_the_status_buttons_of_a_card() -> None:
    item = task()
    login("an")
    for status in (TaskStatus.DOING, TaskStatus.WAITING, TaskStatus.DOING, TaskStatus.DONE, TaskStatus.DOING):
        ChangeStatusService(TODAY).handle(ChangeStatusRequest(task_ids=[item.id], status=status))
        assert stored(item).status == status
    assert stored(item).completed_date is None


def test_ac44_one_day_later_past_the_deadline_needs_a_reason() -> None:
    item = task(planned_date=d(25), due_date=d(25))
    login("an")
    with pytest.raises(AppError) as refused:
        move(MoveMode.NEXT_DAY, item)
    assert refused.value.code == "REASON_REQUIRED"  # the page opens the reason window on this code
    move(MoveMode.NEXT_DAY, item, reason="Chờ khách trả lời")
    assert stored(item).planned_date == d(28)


def test_ac46_month_grid() -> None:
    holiday(d(1, 1), "Tết Dương lịch")
    login("lead")
    view = month()
    days = [day for week in view.weeks for day in week]
    assert (days[0].date, days[-1].date, len(view.weeks)) == (d(30, 11), d(1, 1), 5)
    assert [day.date for day in days if day.is_today] == [TODAY]
    assert days[-1].holiday_name == "Tết Dương lịch"
    assert not days[0].in_month
    assert not days[-1].in_month
    assert view.is_this_month


@pytest.mark.parametrize(
    ("day", "first", "last"),
    [
        (d(15, 8), d(3, 8), d(4, 9)),  # 1/8/2026 is a Saturday: that week has no working day of August
        (d(10, 2), d(1, 2), d(26, 2)),  # February 2027 is exactly four weeks
        (d(1, 5), d(3, 5), d(4, 6)),
    ],
)
def test_month_only_has_weeks_with_a_working_day_of_the_month(day, first, last) -> None:
    weeks = month(day).weeks
    assert (weeks[0][0].date, weeks[-1][-1].date) == (first, last)


def test_ac47_month_tasks_by_planned_date_and_person() -> None:
    for number in range(6):
        task(f"Việc {number}", assignee=PEOPLE[number % 5])
    task("Đã hủy", status=TaskStatus.CANCELLED)
    login("lead")
    assert month().task_count == 6
    assert month(member_id="sep").task_count == 2
    assert month(category=TaskCategory.PROJECT).task_count == 0
    login("an")
    assert {t.assignee_id for week in month().weeks for day in week for t in day.tasks} == {"an"}


def test_the_month_is_only_sent_when_asked() -> None:
    assert GetWeekService(TODAY).handle(GetWeekRequest()).month is None


def in_project(title: str, **fields):
    return task(title, category=TaskCategory.PROJECT, project_id="Dự án X", **fields)


def test_ac48_project_card_and_progress_by_week() -> None:
    project(end_date=d(15, 1))
    in_project("Đang mở", assignee="binh", due_date=d(28))
    for number in range(3):
        in_project(f"Xong {number}", status=TaskStatus.DONE, planned_date=d(8), due_date=d(9))
    in_project("Hủy", assignee="chi", status=TaskStatus.CANCELLED)
    login("lead")
    answer = progress()
    card = answer.selected
    assert (card.done_count, card.task_count, card.progress_percent) == (3, 4, 75)
    assert card.people == ["Người an", "Người binh"]
    table = answer.progress
    assert table.mondays == [d(14) + dt.timedelta(weeks=i) for i in range(6)]
    assert table.this_monday == d(21)
    assert len(table.rows) == 4
    running = next(r for r in table.rows if r.task.title == "Đang mở")
    assert running.weeks == [False, True, True, False, False, False]


def test_br36_first_week_and_a_plan_after_the_deadline() -> None:
    project(start_date=d(1), end_date=d(15, 1))
    in_project("Sau deadline", planned_date=d(30), due_date=d(22))
    assert progress(today=d(20, 11)).progress.mondays[0] == d(30, 11)  # not started: week of the start date
    assert progress(today=d(1, 3)).progress.mondays[-1] == d(11, 1)  # over: the last weeks
    asked = progress(first_week=d(24)).progress
    assert asked.mondays[0] == d(21)
    assert asked.rows[0].weeks == [False, True, False, False, False, False]
    assert progress("không có").progress is None


def test_ac49_the_team_today() -> None:
    task("Đặt sợi", assignee="binh", estimated_hours=9)
    task("Trễ", assignee="binh", planned_date=d(22), due_date=d(23), estimated_hours=3)
    task("Tuần sau", assignee="binh", planned_date=d(29))
    task("Xong", assignee="binh", status=TaskStatus.DONE, estimated_hours=5)
    login("sep")
    people = {p.member_id: p for p in board().people}
    assert list(people) == list(PEOPLE)
    binh = people["binh"]
    assert (binh.hours, binh.limit_hours, binh.overloaded, binh.late_count, binh.open_count) == (9, 8, True, 1, 3)
    assert names(binh.tasks) == ["Trễ", "Đặt sợi"]
    assert people["chi"].tasks == []


def test_ac51_without_the_new_choices_the_answer_is_the_old_one() -> None:
    task("Của trưởng team", assignee="lead")
    task("Của An")
    login("lead")
    answer = ListMyTasksService(TODAY).handle(ListMyTasksRequest())
    assert names(t for g in answer.groups for t in g.tasks) == ["Của trưởng team"]
    assert answer.people == []
