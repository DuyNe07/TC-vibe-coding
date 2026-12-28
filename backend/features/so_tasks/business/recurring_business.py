"""Recurring declarations and the tasks they create (monthly BR-19, on a working day of the month BR-44, weekly BR-38, with their steps BR-49, BR-58, BR-59)."""

import datetime as dt
from collections.abc import Collection, Iterator, Sequence

from backend.core.base import BaseBusiness, BaseBusinessRule, RuleViolation
from backend.core.exceptions import BusinessRuleViolation
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.schedule_business import DayEndRule
from backend.features.so_tasks.business.task_rules import (
    AssignmentRule,
    DurationRule,
    HoursRule,
    TitleRule,
    ensure_description,
    to_hours,
)
from backend.features.so_tasks.constants import (
    APP_AUTHOR,
    FIRST_STEP_LEAD_DAYS,
    RECURRING_LEAD_DAYS,
    RECURRING_TITLE_MAX,
    STEP_TITLE_MAX,
    STEP_TITLE_MIN,
    STEPS_PER_TASK,
    WEEKLY_LEAD_DAYS,
)
from backend.features.so_tasks.models.checks import Assignment, RecurringStepValues, RecurringValues
from backend.features.so_tasks.models.clock import WorkSpan
from backend.features.so_tasks.models.entities import RecurringStep, RecurringTask, Task, TaskStep
from backend.features.so_tasks.models.enums import RecurringAccess, RepeatKind, TaskCategory, Weekday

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


class RecurringStepsRule(BaseBusinessRule[RecurringValues]):
    """Every step has a name and a day of the month or week that is not after the deadline."""

    code = "BR-49"
    message = "Mỗi bước phải có tên từ 2 đến 200 ký tự và ngày làm không sau hạn của việc."
    field = "steps"

    def is_satisfied_by(self, target: RecurringValues) -> bool:
        return len(target.steps) <= STEPS_PER_TASK and all(self._is_right(step, target) for step in target.steps)

    def describe_violation(self, target: RecurringValues) -> str:
        return self.message if len(target.steps) <= STEPS_PER_TASK else f"Mỗi việc tối đa {STEPS_PER_TASK} bước."

    @staticmethod
    def _is_right(step: RecurringStepValues, item: RecurringValues) -> bool:
        if not STEP_TITLE_MIN <= len(step.title.strip()) <= STEP_TITLE_MAX:
            return False
        if item.repeat == RepeatKind.WEEKLY:
            days = list(Weekday)
            return step.weekday is not None and (
                item.due_weekday is None or days.index(step.weekday) <= days.index(item.due_weekday)
            )
        if step.previous_day is not None:
            return step.working_day is None  # its own rule looks at the number
        last = item.due_working_day if item.repeat == RepeatKind.WORKING_DAY else None
        return step.working_day is not None and 1 <= step.working_day <= min(last or 20, 20)


class PreviousMonthRule(BaseBusinessRule[RecurringValues]):
    code = "BR-58"
    message = "Ngày của tháng trước phải từ 1 đến 31."
    field = "steps"

    def is_satisfied_by(self, target: RecurringValues) -> bool:
        return target.repeat == RepeatKind.WEEKLY or all(
            step.previous_day is None or 1 <= step.previous_day <= 31 for step in target.steps
        )


class EmailChoiceRule(BaseBusinessRule[tuple[list[str], set[str]]]):
    """(the templates of the steps, those that may be chosen)."""

    code = "BR-59"
    message = "Mỗi việc định kỳ chỉ có một bước gửi email, theo một mẫu còn dùng."
    field = "steps"

    def is_satisfied_by(self, target: tuple[list[str], set[str]]) -> bool:
        return len(target[0]) <= 1 and set(target[0]) <= target[1]


class RecurringOwnerRule(BaseBusinessRule[tuple[RecurringAccess, bool]]):
    """(what the person may change, whether more than the steps changes)."""

    code = "BR-56"
    message = "Bạn chỉ tạo và sửa được việc định kỳ của mình."
    field = "assignee_id"

    def is_satisfied_by(self, target: tuple[RecurringAccess, bool]) -> bool:
        access, beyond_steps = target
        return access == RecurringAccess.ALL or (access == RecurringAccess.STEPS and not beyond_steps)

    def describe_violation(self, target: tuple[RecurringAccess, bool]) -> str:
        if target[0] == RecurringAccess.STEPS:
            return "Việc này do sếp hoặc trưởng team giao: bạn chỉ sửa được các bước, giờ bắt đầu và thời lượng."
        return self.message


class RecurringBusiness(BaseBusiness[RecurringTask]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    # ---- rights (BR-56) ----
    def is_self_made(self, item: RecurringTask) -> bool:
        """Declared by the person who does it."""
        doer = self.board.members.get(item.assignee_id)
        return doer is not None and item.created_by != "" and item.created_by == doer.login

    def access(self, item: RecurringTask) -> RecurringAccess:
        viewer = self.board.viewer
        if viewer.is_manager:
            return RecurringAccess.ALL
        if viewer.member_id is None or item.assignee_id != viewer.member_id:
            return RecurringAccess.NONE
        return RecurringAccess.ALL if self.is_self_made(item) else RecurringAccess.STEPS

    def ensure_own(self, values: RecurringValues, stored: RecurringTask | None) -> None:
        """BR-56 a member declares for themselves only, and plans the steps of what a manager gave them."""
        viewer = self.board.viewer
        if viewer.is_manager:
            return
        mine = viewer.member_id is not None and values.assignee_id == viewer.member_id
        access = RecurringAccess.ALL if stored is None else self.access(stored)
        if access == RecurringAccess.ALL and not mine:  # for somebody else
            access = RecurringAccess.NONE
        RecurringOwnerRule().check((access, self._beyond(values, stored)))

    @staticmethod
    def _beyond(values: RecurringValues, stored: RecurringTask | None) -> bool:
        """Something else than the steps, the start and the duration changes."""
        if stored is None:
            return True
        due = {
            RepeatKind.MONTHLY: (values.due_day, stored.due_day),
            RepeatKind.WORKING_DAY: (values.due_working_day, stored.due_working_day),
            RepeatKind.WEEKLY: (values.due_weekday, stored.due_weekday),
        }[values.repeat]
        same = ("title", "description", "assignee_id", "priority", "is_active")
        return (
            values.repeat != stored.kind
            or due[0] != due[1]
            or any(getattr(values, n) != getattr(stored, n) for n in same)
        )

    def ensure_values(self, values: RecurringValues, stored: RecurringTask | None) -> None:
        """BR-01, BR-03 (active assignee), BR-19, BR-38 or BR-44, BR-22. Switching off never needs a new assignee."""
        assignee = self.board.members.get(values.assignee_id or "")
        found = [
            TitleRule(RECURRING_TITLE_MAX).evaluate(values.title),
            self._due_violation(values),
            HoursRule().evaluate(to_hours(values.estimated_hours)),
            RecurringStepsRule().evaluate(values),
            PreviousMonthRule().evaluate(values),
            EmailChoiceRule().evaluate(
                (
                    [s.template_id for s in values.steps if s.template_id],
                    {t.id for t in self.board.data.templates if t.is_active},
                )
            ),
            *self._time_violations(values),
        ]
        if values.is_active or stored is None or stored.assignee_id != values.assignee_id:
            found.append(AssignmentRule().evaluate(Assignment(viewer=self.board.viewer, assignee=assignee)))
        violations = [v for v in found if v is not None]
        if violations:
            raise BusinessRuleViolation(violations)
        ensure_description(values.description)

    @staticmethod
    def _time_violations(values: RecurringValues) -> list[RuleViolation | None]:
        """BR-22, BR-45 of the task without steps, or of every step."""
        found = [HoursRule().evaluate(to_hours(step.estimated_hours)) for step in values.steps]
        for item in values.steps or [values]:
            if item.start_time is not None:
                found.append(DayEndRule().evaluate(WorkSpan(start=item.start_time, hours=item.estimated_hours)))
                found.append(DurationRule().evaluate((item.start_time, item.estimated_hours)))
        return found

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
        weekly = values.repeat == RepeatKind.WEEKLY
        fields["steps"] = [
            RecurringStep(
                title=step.title.strip(),
                working_day=None if weekly else step.working_day,
                weekday=step.weekday if weekly else None,
                previous_day=None if weekly else step.previous_day,
                template_id=step.template_id or None,
                start_time=step.start_time,
                estimated_hours=to_hours(step.estimated_hours),
            )
            for step in values.steps
        ]
        if values.repeat != RepeatKind.MONTHLY:
            fields["due_day"] = stored.due_day if stored else values.due_working_day or 1
        if values.repeat != RepeatKind.WEEKLY:
            fields |= {"repeat": RepeatKind.MONTHLY, "due_weekday": None}
        if values.repeat != RepeatKind.WORKING_DAY:
            fields["due_working_day"] = None
        if stored:
            return stored.model_copy(update=fields)
        viewer = self.board.viewer
        return RecurringTask(**fields, created_by=viewer.username, created_by_name=viewer.name)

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
            self._task(item, period, due, min([due, *self._step_days(item, period, due)]))
            for period, due in self.deadlines(item)
            if self._first_day(item, period, due, lead) <= self.board.today <= due and (item.id, period) not in existing
        ]

    def _first_day(self, item: RecurringTask, period: str, due: dt.date, lead: dt.timedelta) -> dt.date:
        """BR-19, BR-49 when the task appears: also a week before the first step of a monthly one."""
        days = self._step_days(item, period, due)
        if not days or item.repeat == RepeatKind.WEEKLY:
            return due - lead
        return min(due - lead, min(days) - dt.timedelta(days=FIRST_STEP_LEAD_DAYS))

    def _step_days(self, item: RecurringTask, period: str, due: dt.date) -> list[dt.date]:
        """BR-49 the day of every step in that month or week, never after the deadline."""
        calendar, (year, part) = self.board.calendar, period.split("-")
        if item.repeat == RepeatKind.WEEKLY:
            monday = dt.date.fromisocalendar(int(year), int(part[1:]), 1)
            days = [calendar.weekly_deadline(monday, list(Weekday).index(s.weekday)) for s in item.steps if s.weekday]
        else:
            years, month = divmod(int(year) * 12 + int(part) - 2, 12)  # the month before (BR-58)
            days = [
                calendar.monthly_deadline(years, month + 1, s.previous_day)
                if s.previous_day
                else calendar.nth_working_day(int(year), int(part), s.working_day or 1)
                for s in item.steps
            ]
        return [min(day or due, due) for day in days]

    def steps_of(self, items: Collection[RecurringTask], tasks: Sequence[Task]) -> list[TaskStep]:
        """BR-49 the steps of the tasks just created, one id per task and place: a second run makes none twice."""
        by_id = {item.id: item for item in items}
        found = []
        for task in tasks:
            item = by_id[task.recurring_id or ""]
            days = self._step_days(item, task.period, task.due_date)
            for number, (step, day) in enumerate(zip(item.steps, days, strict=True), start=1):
                found.append(
                    TaskStep(
                        id=f"{task.id}-{number}",
                        task_id=task.id,
                        title=step.title,
                        position=number,
                        start_time=step.start_time,
                        estimated_hours=step.estimated_hours,
                        **self._mail_fields(step, day, task.due_date),
                    )
                )
        return found

    def _mail_fields(self, step: RecurringStep, day: dt.date, due: dt.date) -> dict[str, object]:
        """BR-61 the day of a step; one that sends a mail joins the tasks that already share it, where that mail was
        moved to, and is done when the mail has gone."""
        if step.template_id is None:
            return {"planned_date": day}
        email_id = f"{step.template_id}-{day:%Y%m%d}"
        others, email = self.board.open_email_steps(email_id), self.board.emails.get(email_id)
        if others and others[0].planned_date is not None:
            day = min(others[0].planned_date, due)
        fields: dict[str, object] = {"planned_date": day, "template_id": step.template_id, "email_id": email_id}
        if email is not None and email.is_sent:
            fields |= {"done_at": email.sent_at, "done_by": email.sent_by}
        return fields

    def next_mail_day(self, items: Collection[RecurringTask], template_id: str) -> dt.date | None:
        """The next day a step sends this mail (preview of the template)."""
        found = []
        for item in items:
            wanted = [n for n, step in enumerate(item.steps) if step.template_id == template_id]
            if item.is_active and wanted:
                days = (self._step_days(item, period, due)[wanted[0]] for period, due in self.deadlines(item))
                found.append(next((day for day in days if day >= self.board.today), None))
        return min((day for day in found if day is not None), default=None)

    def _task(self, item: RecurringTask, period: str, due: dt.date, planned: dt.date) -> Task:
        return Task(
            id=f"{item.id}-{period}",  # one id per declaration and period: two runs at once can not make two tasks
            title=f"{item.title} {period_name(period)}",
            description=item.description,
            category=TaskCategory.RECURRING,
            recurring_id=item.id,
            period=period,
            assignee_id=item.assignee_id,
            created_by_name=APP_AUTHOR,
            declared_by=item.created_by if self.is_self_made(item) else "",
            planned_date=planned,
            start_time=None if item.steps else item.start_time,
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
