"""Recurring declarations and the tasks they create (BR-19)."""

import datetime as dt
from collections.abc import Collection, Iterator

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.core.exceptions import BusinessRuleViolation
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.task_rules import (
    AssignmentRule,
    HoursRule,
    TitleRule,
    ensure_description,
    to_hours,
)
from backend.features.so_tasks.constants import APP_AUTHOR, RECURRING_LEAD_DAYS, RECURRING_TITLE_MAX
from backend.features.so_tasks.models.checks import Assignment, RecurringValues
from backend.features.so_tasks.models.entities import RecurringTask, Task
from backend.features.so_tasks.models.enums import TaskCategory

# Months looked at from this one on: the lead time crosses at most one month end, holidays before the raw deadline
# (a long Tết break) may push it one or two further.
MONTHS_AHEAD = 4


class DueDayRule(BaseBusinessRule[int | None]):
    code = "BR-19"
    message = "Ngày hạn hằng tháng phải từ 1 đến 31."
    field = "due_day"

    def is_satisfied_by(self, target: int | None) -> bool:
        return target is not None and 1 <= target <= 31


class RecurringBusiness(BaseBusiness[RecurringTask]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def ensure_values(self, values: RecurringValues, stored: RecurringTask | None) -> None:
        """BR-01, BR-03 (active assignee), BR-19, BR-22. Switching a declaration off never needs a new assignee."""
        assignee = self.board.members.get(values.assignee_id or "")
        found = [
            TitleRule(RECURRING_TITLE_MAX).evaluate(values.title),
            DueDayRule().evaluate(values.due_day),
            HoursRule().evaluate(to_hours(values.estimated_hours)),
        ]
        if values.is_active or stored is None or stored.assignee_id != values.assignee_id:
            found.append(AssignmentRule().evaluate(Assignment(viewer=self.board.viewer, assignee=assignee)))
        violations = [v for v in found if v is not None]
        if violations:
            raise BusinessRuleViolation(violations)
        ensure_description(values.description)

    def to_entity(self, values: RecurringValues, stored: RecurringTask | None) -> RecurringTask:
        fields = {**values.model_dump(), "estimated_hours": to_hours(values.estimated_hours)}
        return stored.model_copy(update=fields) if stored else RecurringTask(**fields)

    def deadlines(self, item: RecurringTask) -> Iterator[tuple[str, dt.date]]:
        """BR-19 (period "YYYY-MM", deadline) of this month and the next ones."""
        today = self.board.today
        for offset in range(MONTHS_AHEAD):
            years, month = divmod(today.month - 1 + offset, 12)
            year, month = today.year + years, month + 1
            yield f"{year:04d}-{month:02d}", self.board.calendar.monthly_deadline(year, month, item.due_day)

    def next_due_date(self, item: RecurringTask) -> dt.date | None:
        """BR-19 the first deadline from today on (None when the declaration is switched off)."""
        if not item.is_active:
            return None
        return next((due for _, due in self.deadlines(item) if due >= self.board.today), None)

    def missing_tasks(self, item: RecurringTask, existing: Collection[tuple[str | None, str]]) -> list[Task]:
        """BR-19 tasks whose time has come (deadline - 15 days <= today <= deadline) and that were never created,
        cancelled ones included in ``existing`` (recurring id, period)."""
        assignee = self.board.members.get(item.assignee_id)
        if not item.is_active or assignee is None or not assignee.is_active:
            return []
        lead = dt.timedelta(days=RECURRING_LEAD_DAYS)
        return [
            self._task(item, period, due)
            for period, due in self.deadlines(item)
            if due - lead <= self.board.today <= due and (item.id, period) not in existing
        ]

    @staticmethod
    def _task(item: RecurringTask, period: str, due: dt.date) -> Task:
        year, month = period.split("-")
        return Task(
            id=f"{item.id}-{period}",  # one id per declaration and month: two runs at once can not make two tasks
            title=f"{item.title} tháng {month}/{year}",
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
