"""Extension 2026-12-24 (2): members look at the team's screens (BR-37), weekly recurring tasks (BR-38), AC-52..59."""

import datetime as dt

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import AppError, BusinessRuleViolation
from backend.features.so_tasks.constants import NOT_A_MEMBER
from backend.features.so_tasks.dto.overview_dto import OverviewRequest
from backend.features.so_tasks.dto.recurring_dto import ListRecurringRequest, SaveRecurringRequest
from backend.features.so_tasks.dto.task_dto import AddNoteRequest, GetTaskRequest, ListMyTasksRequest
from backend.features.so_tasks.models.entities import RecurringTask
from backend.features.so_tasks.models.enums import RepeatKind, TaskCategory, TaskStatus, Weekday
from backend.features.so_tasks.repositories.master_repositories import RecurringTaskRepository
from backend.features.so_tasks.repositories.task_repositories import TaskRepository
from backend.features.so_tasks.services.add_note_service import AddNoteService
from backend.features.so_tasks.services.create_due_recurring_service import CreateDueRecurringService
from backend.features.so_tasks.services.export_overview_service import ExportOverviewService
from backend.features.so_tasks.services.get_overview_service import GetOverviewService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.services.list_recurring_service import ListRecurringService
from backend.features.so_tasks.services.save_recurring_service import SaveRecurringService
from backend.features.so_tasks.tests.helpers import PEOPLE, TODAY, d, holiday, login, project, start, task

MANAGERS_ONLY = "Chỉ sếp hoặc trưởng team được làm việc này."


@pytest.fixture(autouse=True)
def _start():
    start()
    yield
    login(None)


def team():
    return ListMyTasksService(TODAY).handle(ListMyTasksRequest(whole_team=True, team_view=True))


def opened(item):
    return GetTaskService(TODAY).handle(GetTaskRequest(task_id=item.id, team_view=True))


def recurring():
    return ListRecurringService(TODAY).handle(ListRecurringRequest(team_view=True))


def overview():
    return GetOverviewService(TODAY).handle(OverviewRequest(team_view=True))


def save(today: dt.date = TODAY, **fields):
    values = {"title": "Báo cáo tồn kho", "assignee_id": "an", "repeat": RepeatKind.WEEKLY, **fields}
    return SaveRecurringService(today).handle(SaveRecurringRequest(**values))


def weekly(day: Weekday = Weekday.FRIDAY, **fields) -> RecurringTask:
    values = {"title": "Báo cáo tồn kho", "assignee_id": "an", "due_day": 1, **fields}
    return RecurringTaskRepository().add(RecurringTask(repeat=RepeatKind.WEEKLY, due_weekday=day, **values))


def run(today: dt.date) -> int:
    return CreateDueRecurringService(today).handle(EmptyRequest()).count


def made() -> dict[str, dt.date]:
    return {t.title.removeprefix("Báo cáo tồn kho "): t.due_date for t in TaskRepository().list_all()}


# ---- BR-37 ----
def test_ac52_a_member_sees_everybodys_day_and_still_only_their_own_board() -> None:
    task("Của An")
    task("Của Bình", assignee="binh", estimated_hours=9)
    login("lead")
    expected = [(p.member_id, p.hours, p.open_count) for p in team().people]
    login("an")
    answer = team()
    assert [(p.member_id, p.hours, p.open_count) for p in answer.people] == expected
    assert [p.member_id for p in answer.people] == list(PEOPLE)
    assert [t.title for t in answer.tasks] == ["Của An"]


def test_ac52_a_member_opens_any_task_to_look_only() -> None:
    other = task("Của Bình", assignee="binh")
    login("an")
    detail = opened(other)
    row = detail.task
    assert (row.can_edit_all, row.can_edit_plan, row.can_cancel) == (False, False, False)
    assert (detail.can_add_link, detail.can_add_note) == (False, False)
    with pytest.raises(BusinessRuleViolation, match="Bạn không có quyền xem"):
        AddNoteService(TODAY).handle(AddNoteRequest(task_id=other.id, content="Góp ý"))


def test_ac52_notes_stay_open_on_ones_own_and_on_joined_projects() -> None:
    project()
    in_x = {"category": TaskCategory.PROJECT, "project_id": "Dự án X"}
    mine, colleague = task(**in_x), task(assignee="binh", **in_x)
    login("an")
    assert opened(mine).can_add_note and opened(colleague).can_add_note


def test_ac53_a_member_reads_the_declarations_and_changes_none() -> None:
    item = weekly()
    login("an")
    assert [r.id for r in recurring().items] == [item.id]
    assert not recurring().options.is_manager
    for call in (save, lambda: run(TODAY)):
        with pytest.raises(AppError) as caught:
            call()
        assert caught.value.message == MANAGERS_ONLY


def test_ac54_same_overview_but_no_excel_file() -> None:
    task(assignee="binh")
    task("Trễ", assignee="chi", planned_date=d(22), due_date=d(23))
    login("lead")
    expected = overview()
    login("an")
    answer = overview()
    assert answer.model_dump(exclude={"options", "late_tasks"}) == expected.model_dump(
        exclude={"options", "late_tasks"}
    )
    assert [t.id for t in answer.late_tasks] == [t.id for t in expected.late_tasks]
    with pytest.raises(AppError) as caught:
        ExportOverviewService(TODAY).handle(OverviewRequest(team_view=True))
    assert caught.value.message == MANAGERS_ONLY


def test_ac55_an_account_outside_the_team_sees_nothing() -> None:
    item = task()
    login("khach")
    for call in (team, recurring, overview, lambda: opened(item)):
        with pytest.raises(AppError) as caught:
            call()
        assert caught.value.message == NOT_A_MEMBER


# ---- BR-38 ----
def test_ac56_saving_a_weekly_declaration_creates_the_task_of_this_week() -> None:
    login("lead")
    assert save(due_weekday=Weekday.FRIDAY).message == "Đã lưu việc định kỳ. Đã tạo 1 việc."
    [item] = TaskRepository().list_all()
    assert (item.title, item.period) == ("Báo cáo tồn kho tuần 21/12/2026", "2026-W52")
    assert item.due_date == item.planned_date == d(25)
    assert item.category == TaskCategory.RECURRING
    [row] = recurring().items
    assert (row.repeat, row.due_weekday, row.next_due_date) == (RepeatKind.WEEKLY, Weekday.FRIDAY, d(25))


def test_ac57_the_window_opens_six_days_before_and_two_runs_make_one_task() -> None:
    weekly()
    assert run(d(26)) == 1 and made() == {"tuần 28/12/2026": d(1, 1)}
    assert run(d(1, 1)) == 0, "the next one is not due to appear yet"
    assert run(d(2, 1)) == 1 and run(d(2, 1)) == 0
    assert made() == {"tuần 28/12/2026": d(1, 1), "tuần 04/01/2027": d(8, 1)}


def test_br38_one_task_a_week_even_when_it_was_cancelled() -> None:
    weekly()
    run(TODAY)
    [item] = TaskRepository().list_all()
    TaskRepository().save(item.model_copy(update={"status": TaskStatus.CANCELLED}))
    assert run(TODAY) == 0


def test_ac58_holidays_keep_the_deadline_inside_the_week() -> None:
    holiday(d(1, 1))
    weekly()
    run(d(28))
    assert made() == {"tuần 28/12/2026": d(31)}


def test_ac58_a_monday_off_moves_to_tuesday() -> None:
    holiday(d(28))
    weekly(Weekday.MONDAY)
    run(d(27))
    assert made() == {"tuần 28/12/2026": d(29)}


def test_ac58_a_week_off_has_no_task() -> None:
    for day in range(4, 9):
        holiday(d(day, 1))
    item = weekly()
    for day in range(2, 9):
        assert run(d(day, 1)) == 0
    login("lead")
    [row] = ListRecurringService(d(4, 1)).handle(EmptyRequest()).items
    assert (row.id, row.next_due_date) == (item.id, d(15, 1))


def test_br38_the_weekday_is_required_and_the_day_of_the_month_is_not() -> None:
    login("lead")
    with pytest.raises(BusinessRuleViolation, match="Hãy chọn thứ là hạn mỗi tuần"):
        save()
    save(due_weekday=Weekday.MONDAY)
    assert RecurringTaskRepository().list_all()[0].due_day == 1, "older versions of the app can still read the row"


def test_ac59_declarations_stored_before_stay_monthly_and_can_become_weekly() -> None:
    old = {"title": "Báo cáo tồn kho", "assignee_id": "an", "due_day": 5}
    item = RecurringTaskRepository().add(RecurringTask.model_validate(old))
    assert (item.repeat, item.due_weekday) == (RepeatKind.MONTHLY, None)
    run(TODAY)
    assert made() == {"tháng 01/2027": d(5, 1)}
    login("lead")
    save(recurring_id=item.id, due_weekday=Weekday.FRIDAY)
    assert made() == {"tháng 01/2027": d(5, 1), "tuần 21/12/2026": d(25)}
    save(recurring_id=item.id, repeat=RepeatKind.MONTHLY, due_day=7, due_weekday=Weekday.FRIDAY)
    stored = RecurringTaskRepository().get_or_raise(item.id)
    assert (stored.repeat, stored.due_day, stored.due_weekday) == (RepeatKind.MONTHLY, 7, None)


def test_monthly_first_then_weekly_by_weekday() -> None:
    weekly(Weekday.FRIDAY, title="Tuần, thứ 6")
    weekly(Weekday.MONDAY, title="Tuần, thứ 2")
    RecurringTaskRepository().add(RecurringTask(title="Tháng", assignee_id="an", due_day=31))
    assert [r.title for r in recurring().items] == ["Tháng", "Tuần, thứ 2", "Tuần, thứ 6"]
