"""Recurring declarations and the tasks they create (monthly BR-19, on a working day of the month BR-44, weekly BR-38)."""

import datetime as dt
from collections.abc import Collection, Iterator

from backend.core.base import BaseBusiness, BaseBusinessRule, RuleViolation
from backend.core.exceptions import BusinessRuleViolation
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.task_rules import (
    AssignmentRule,
    HoursRule,
    TitleRule,
    ensure_description,
    to_hours,
)
from backend.features.so_tasks.constants import APP_AUTHOR, RECURRING_LEAD_DAYS, RECURRING_TITLE_MAX, WEEKLY_LEAD_DAYS
from backend.features.so_tasks.models.checks import Assignment, RecurringValues
from backend.features.so_tasks.models.entities import RecurringTask, Task
from backend.features.so_tasks.models.enums import RepeatKind, TaskCategory, Weekday

# Months looked at from this one on: the lead time crosses at most one month end, holidays before the raw deadline
# (a long Tết break) may push it one or two further.
MONTHS_AHEAD = 4
WEEKS_AHEAD = 8  # a long Tết break may leave some weeks without a task


class DueDayRule(BaseBusinessRule[int | None]):
    code = "BR-19"
    message = "Ngày hạn hằng tháng phải từ 1 đến 31."
    field = "due_day"

    def is_satisfied_by(self, target: int | None) -> bool:
        return target is not None and 1 <= target <= 31


class DueWorkingDayRule(BaseBusinessRule[int | None]):
    code = "BR-44"
    message = "Ngày làm việc thứ mấy của tháng phải từ 1 đến 20."
    field = "due_working_day"

    def is_satisfied_by(self, target: int | None) -> bool:
        return target is not None and 1 <= target <= 20


class DueWeekdayRule(BaseBusinessRule[Weekday | None]):
    code = "BR-38"
    message = "Hãy chọn thứ là hạn mỗi tuần, từ thứ 2 đến thứ 6."
    field = "due_weekday"

    def is_satisfied_by(self, target: Weekday | None) -> bool:
        return target is not None


class RecurringBusiness(BaseBusiness[RecurringTask]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def ensure_values(self, values: RecurringValues, stored: RecurringTask | None) -> None:
        """BR-01, BR-03 (active assignee), BR-19, BR-38 or BR-44, BR-22. Switching off never needs a new assignee."""
        assignee = self.board.members.get(values.assignee_id or "")
        found = [
            TitleRule(RECURRING_TITLE_MAX).evaluate(values.title),
            self._due_violation(values),
            HoursRule().evaluate(to_hours(values.estimated_hours)),
        ]
        if values.is_active or stored is None or stored.assignee_id != values.assignee_id:
            found.append(AssignmentRule().evaluate(Assignment(viewer=self.board.viewer, assignee=assignee)))
        violations = [v for v in found if v is not None]
        if violations:
            raise BusinessRuleViolation(violations)
        ensure_description(values.description)

    @staticmethod
    def _due_violation(values: RecurringValues) -> RuleViolation | None:
        if values.repeat == RepeatKind.WEEKLY:
            return DueWeekdayRule().evaluate(values.due_weekday)
        if values.repeat == RepeatKind.WORKING_DAY:
            return DueWorkingDayRule().evaluate(values.due_working_day)
        return DueDayRule().evaluate(values.due_day)

    def to_entity(self, values: RecurringValues, stored: RecurringTask | None) -> RecurringTask:
        """Only the deadline of the chosen kind is kept; ``due_day`` always holds a number older versions can read."""
        fields = {**values.model_dump(), "estimated_hours": to_hours(values.estimated_hours)}
        if values.repeat != RepeatKind.MONTHLY:
            fields["due_day"] = stored.due_day if stored else values.due_working_day or 1
        if values.repeat != RepeatKind.WEEKLY:
            fields |= {"repeat": RepeatKind.MONTHLY, "due_weekday": None}
        if values.repeat != RepeatKind.WORKING_DAY:
            fields["due_working_day"] = None
        return stored.model_copy(update=fields) if stored else RecurringTask(**fields)

    def deadlines(self, item: RecurringTask) -> Iterator[tuple[str, dt.date]]:
        """(period, deadline) from this month (BR-19, BR-44) or this week (BR-38) on, those without a working day left out."""
        if item.repeat == RepeatKind.WEEKLY:
            for monday in self._mondays():
                due = self.board.calendar.weekly_deadline(monday, list(Weekday).index(item.due_weekday))
                if due is not None:
                    yield week_period(monday), due
            return
        today = self.board.today
        for offset in range(MONTHS_AHEAD):
            years, month = divmod(today.month - 1 + offset, 12)
            year, month = today.year + years, month + 1
            if item.kind == RepeatKind.WORKING_DAY:
                due = self.board.calendar.nth_working_day(year, month, item.due_working_day)
            else:
                due = self.board.calendar.monthly_deadline(year, month, item.due_day)
            if due is not None:
                yield f"{year:04d}-{month:02d}", due

    def _mondays(self) -> list[dt.date]:
        today = self.board.today
        first = today - dt.timedelta(days=today.weekday())
        return [first + dt.timedelta(weeks=n) for n in range(WEEKS_AHEAD)]

    def next_due_date(self, item: RecurringTask) -> dt.date | None:
        """BR-19, BR-38 the first deadline from today on (None when the declaration is switched off)."""
        if not item.is_active:
            return None
        return next((due for _, due in self.deadlines(item) if due >= self.board.today), None)

    def missing_tasks(self, item: RecurringTask, existing: Collection[tuple[str | None, str]]) -> list[Task]:
        """BR-19, BR-38 tasks whose time has come (deadline - 15 or 6 days <= today <= deadline) and that were never created,
        cancelled ones included in ``existing`` (recurring id, period)."""
        assignee = self.board.members.get(item.assignee_id)
        if not item.is_active or assignee is None or not assignee.is_active:
            return []
        lead = dt.timedelta(days=WEEKLY_LEAD_DAYS if item.repeat == RepeatKind.WEEKLY else RECURRING_LEAD_DAYS)
        return [
            self._task(item, period, due)
            for period, due in self.deadlines(item)
            if due - lead <= self.board.today <= due and (item.id, period) not in existing
        ]

    @staticmethod
    def _task(item: RecurringTask, period: str, due: dt.date) -> Task:
        return Task(
            id=f"{item.id}-{period}",  # one id per declaration and period: two runs at once can not make two tasks
            title=f"{item.title} {period_name(period)}",
            description=item.description,
            category=TaskCategory.RECURRING,
            recurring_id=item.id,
            period=period,
            assignee_id=item.assignee_id,
            created_by_name=APP_AUTHOR,
            planned_date=due,
            due_date=due,
            priority=item.priority,
            estimated_hours=item.estimated_hours,
        )

    def all_missing(self, items: Collection[RecurringTask]) -> list[Task]:
        existing = {(t.recurring_id, t.period) for t in self.board.data.tasks if t.recurring_id}
        return [task for item in items for task in self.missing_tasks(item, existing)]


def week_period(monday: dt.date) -> str:
    year, week, _ = monday.isocalendar()
    return f"{year:04d}-W{week:02d}"


def period_name(period: str) -> str:
    """The end of a task name: "tháng 01/2027" or "tuần 21/12/2026" (its Monday)."""
    year, part = period.split("-")
    if part.startswith("W"):
        return f"tuần {dt.date.fromisocalendar(int(year), int(part[1:]), 1):%d/%m/%Y}"
    return f"tháng {part}/{year}"
