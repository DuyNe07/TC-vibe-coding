"""Extension 2026-12-25 (4): recurring tasks due on the N-th working day of the month (BR-44), AC-84..88."""

import datetime as dt

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import BusinessRuleViolation
from backend.features.so_tasks.dto.recurring_dto import SaveRecurringRequest
from backend.features.so_tasks.models.entities import RecurringTask
from backend.features.so_tasks.models.enums import RepeatKind, TaskStatus, Weekday
from backend.features.so_tasks.repositories.master_repositories import RecurringTaskRepository
from backend.features.so_tasks.repositories.task_repositories import TaskRepository
from backend.features.so_tasks.services.create_due_recurring_service import CreateDueRecurringService
from backend.features.so_tasks.services.list_recurring_service import ListRecurringService
from backend.features.so_tasks.services.save_recurring_service import SaveRecurringService
from backend.features.so_tasks.tests.helpers import d, holiday, login, start

NOW = d(25)


@pytest.fixture(autouse=True)
def _start():
    start()
    login("lead")
    yield
    login(None)


def save(nth: int | None = 2, today: dt.date = NOW, **fields):
    values = {
        "title": "Doanh thu Sợi",
        "assignee_id": "an",
        "repeat": RepeatKind.WORKING_DAY,
        "due_working_day": nth,
        **fields,
    }
    return SaveRecurringService(today).handle(SaveRecurringRequest(**values))


def run(today: dt.date) -> int:
    return CreateDueRecurringService(today).handle(EmptyRequest()).count


def made() -> dict[str, dt.date]:
    return {t.title.removeprefix("Doanh thu Sợi "): t.due_date for t in TaskRepository().list_all()}


def rows(today: dt.date = NOW):
    return ListRecurringService(today).handle(EmptyRequest()).items


def test_ac84_saving_creates_the_task_of_january_on_its_second_working_day() -> None:
    holiday(d(1, 1))
    assert save().message == "Đã lưu việc định kỳ. Đã tạo 1 việc."
    [item] = TaskRepository().list_all()
    assert (item.title, item.due_date, item.planned_date) == ("Doanh thu Sợi tháng 01/2027", d(5, 1), d(5, 1))
    [row] = rows()
    assert (row.repeat, row.due_working_day, row.next_due_date) == (RepeatKind.WORKING_DAY, 2, d(5, 1))


def test_ac85_february_appears_fifteen_days_before_and_only_once() -> None:
    holiday(d(1, 1))
    save()
    assert run(d(17, 1)) == 0
    assert run(d(18, 1)) == 1 and run(d(18, 1)) == 0
    assert made() == {"tháng 01/2027": d(5, 1), "tháng 02/2027": d(2, 2)}


def test_br44_one_task_a_month_even_when_it_was_cancelled() -> None:
    save()
    [item] = TaskRepository().list_all()
    TaskRepository().save(item.model_copy(update={"status": TaskStatus.CANCELLED}))
    assert run(NOW) == 0


def test_ac86_a_long_holiday_is_skipped() -> None:
    for day in range(5, 12):
        holiday(d(day, 2))
    save(5, today=d(1, 2))
    assert made() == {"tháng 02/2027": d(12, 2)}


def test_ac86_a_month_with_fewer_working_days_ends_on_its_last_one() -> None:
    for day in range(1, 10):  # 20 weekdays in February 2027, 7 of them off
        holiday(d(day, 2))
    save(20, today=d(20, 2))
    assert made() == {"tháng 02/2027": d(26, 2)}


def test_br44_a_month_without_a_working_day_has_no_task() -> None:
    for day in range(1, 29):
        holiday(d(day, 2))
    save(1, today=d(1, 2))
    assert rows(d(1, 2))[0].next_due_date == d(1, 3)
    assert "tháng 02/2027" not in made()


def test_ac87_a_monthly_declaration_changes_kind_without_a_second_task() -> None:
    save(None, repeat=RepeatKind.MONTHLY, due_day=5)
    [stored] = RecurringTaskRepository().list_all()
    [before] = TaskRepository().list_all()
    assert save(2, recurring_id=stored.id).count == 0
    assert TaskRepository().list_all() == [before]
    stored = RecurringTaskRepository().get_or_raise(stored.id)
    assert (stored.repeat, stored.due_day, stored.due_working_day) == (RepeatKind.MONTHLY, 5, 2), "old versions read it"
    assert rows()[0].repeat == RepeatKind.WORKING_DAY


@pytest.mark.parametrize("nth", [None, 0, 21])
def test_ac87_the_number_is_required_from_1_to_20(nth: int | None) -> None:
    with pytest.raises(BusinessRuleViolation, match="Ngày làm việc thứ mấy của tháng phải từ 1 đến 20"):
        save(nth)
    assert RecurringTaskRepository().list_all() == []


def test_br44_going_back_to_another_kind_forgets_the_working_day() -> None:
    save()
    [item] = RecurringTaskRepository().list_all()
    save(2, recurring_id=item.id, repeat=RepeatKind.WEEKLY, due_weekday=Weekday.FRIDAY)
    stored = RecurringTaskRepository().get_or_raise(item.id)
    assert (stored.kind, stored.due_working_day) == (RepeatKind.WEEKLY, None)
    save(2, recurring_id=item.id, repeat=RepeatKind.MONTHLY, due_day=7)
    stored = RecurringTaskRepository().get_or_raise(item.id)
    assert (stored.kind, stored.due_day, stored.due_working_day) == (RepeatKind.MONTHLY, 7, None)


def test_ac88_declarations_stored_before_keep_their_kind_and_order() -> None:
    common = {"assignee_id": "an"}
    add = RecurringTaskRepository().add
    add(RecurringTask(title="Tuần", due_day=1, repeat=RepeatKind.WEEKLY, due_weekday=Weekday.MONDAY, **common))
    add(RecurringTask(title="Ngày làm việc", due_day=1, due_working_day=1, **common))
    add(RecurringTask.model_validate({"title": "Tháng", "due_day": 31, **common}))
    assert [(r.title, r.repeat, r.next_due_date) for r in rows()] == [
        ("Tháng", RepeatKind.MONTHLY, d(31)),
        ("Ngày làm việc", RepeatKind.WORKING_DAY, d(1, 1)),
        ("Tuần", RepeatKind.WEEKLY, d(28)),
    ]
