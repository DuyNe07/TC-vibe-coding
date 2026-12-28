"""Adding and changing tasks (UC-02, UC-03, UC-12): which rules apply to which change."""

import datetime as dt
from collections.abc import Collection

from backend.core.base import BaseBusiness, RuleViolation
from backend.core.exceptions import BusinessRuleViolation
from backend.features.so_tasks.business.board_business import BoardBusiness
from backend.features.so_tasks.business.schedule_business import DayEndRule
from backend.features.so_tasks.business.task_rules import (
    AssignmentRule,
    CategoryRule,
    CoWorkerRule,
    DueAfterPlanRule,
    DurationRule,
    HoursRule,
    MovableRule,
    ReasonRule,
    StepDatesRule,
    StepHoursRule,
    TitleRule,
    to_hours,
)
from backend.features.so_tasks.constants import DESCRIPTION_MAX
from backend.features.so_tasks.models.checks import Assignment, CategoryChoice, DateSpan, TaskValues, TeamChoice
from backend.features.so_tasks.models.clock import WorkSpan
from backend.features.so_tasks.models.entities import Given, Task
from backend.features.so_tasks.models.enums import TaskCategory

ALL_FIELDS = frozenset(TaskValues.model_fields)


class TaskEditBusiness(BaseBusiness[TaskValues]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def new_task(self, values: TaskValues) -> Task:
        """The task to store, after every rule of UC-02."""
        self.raise_if_any(self.violations(values, ALL_FIELDS))
        return self.build(values)

    def build(self, values: TaskValues) -> Task:
        viewer = self.board.viewer
        return Task(**self._fields(values), created_by=viewer.username, created_by_name=viewer.name)

    def edited(self, task: Task, values: TaskValues) -> Task:
        new = task.model_copy(update=self._fields(values))
        if values.co_worker_ids is None and new.assignee_id in new.co_worker_ids:  # one of them takes the task over
            left = [person for person in new.co_worker_ids if person != new.assignee_id]
            return new.model_copy(update={"co_worker_ids": left})
        return new

    def given(self, new: Task, old: Task | None, at: dt.datetime) -> Task:
        """BR-55 who gets the task from somebody else, and when."""
        me, had = self.board.viewer, old.people if old else ()
        added = [p for p in new.people if p not in had and p != me.member_id]
        kept = [g for g in new.given if g.member_id in new.people and g.member_id not in added]
        if not added and len(kept) == len(new.given):
            return new
        lines = [*kept, *(Given(member_id=p, at=at, by_name=me.name) for p in added)]
        return new.model_copy(update={"given": lines})

    def rights(self, task: Task, changed: Collection[str]) -> frozenset[str]:
        """BR-50 who may plan a task may also say how long it takes, as long as nobody did."""
        filled = {"estimated_hours"} if task.estimated_hours is None else set()
        return frozenset(changed) - filled | ({"planned_date"} if filled & set(changed) else set())

    def settled(self, task: Task, values: TaskValues) -> TaskValues:
        """BR-46 the screens show the hours of the steps: sent back unchanged they are no change of the task."""
        shown = self.board.step_hours(task.id)
        if shown is None or to_hours(values.estimated_hours) != shown:
            return values
        typed = float(task.estimated_hours) if task.estimated_hours is not None else None
        return values.model_copy(update={"estimated_hours": typed})

    def changed(self, task: Task, values: TaskValues) -> frozenset[str]:
        """BR-08 only what really changes needs the right to change it."""
        return frozenset(name for name, value in self._fields(values).items() if getattr(task, name) != value)

    def violations(self, values: TaskValues, changed: Collection[str], task: Task | None = None) -> list[RuleViolation]:
        """Broken rules of the changed fields (``task`` None = a new task). BR-13 is asked separately (reason)."""
        board, found = self.board, []
        if "title" in changed:
            found.append(TitleRule().evaluate(values.title))
        if "description" in changed and len(values.description) > DESCRIPTION_MAX:
            found.append(_missing("description", f"Mô tả tối đa {DESCRIPTION_MAX} ký tự."))
        project_id = _project_id(values)
        into_project = bool({"category", "project_id"} & set(changed)) and project_id is not None
        if {"category", "project_id"} & set(changed):
            project = board.projects.get(project_id or "")
            choice = CategoryChoice(category=values.category, project=project, previous=task.category if task else None)
            found.append(CategoryRule().evaluate(choice))
        moved = bool({"category", "project_id"} & set(changed))  # out of a project counts too: who may keep the task?
        if "assignee_id" in changed or (moved and not board.viewer.is_manager):
            assignment = Assignment(
                viewer=board.viewer,
                assignee=board.members.get(values.assignee_id or ""),
                foreign_project=into_project and project_id not in board.joined,
                plans_project=project_id in board.led,
            )
            found.append(AssignmentRule().evaluate(assignment))
        found.append(self._co_worker_violation(values, task, moved=moved))
        found += self._date_violations(values, changed, task)
        if "estimated_hours" in changed:
            found.append(HoursRule().evaluate(to_hours(values.estimated_hours)))
            if task is not None:
                found.append(StepHoursRule().evaluate(board.step_hours(task.id)))
        if {"start_time", "estimated_hours"} & set(changed) and values.start_time is not None:
            found.append(DayEndRule().evaluate(WorkSpan(start=values.start_time, hours=values.estimated_hours)))
        dated = task is not None and board.dated_steps(task.id)
        if {"planned_date", "start_time", "estimated_hours"} & set(changed) and not dated:
            found.append(DurationRule().evaluate((values.start_time, values.estimated_hours)))
        return [v for v in found if v is not None]

    def _co_worker_violation(self, values: TaskValues, task: Task | None, *, moved: bool) -> RuleViolation | None:
        """BR-41 only who is added or taken off is checked, everybody when the task goes to another project."""
        project_id = _project_id(values)
        if project_id is None:
            return None  # they are dropped with the project
        before = task.co_worker_ids if task else []
        chosen = before if values.co_worker_ids is None else values.co_worker_ids
        changed = set(chosen) if moved else set(chosen) ^ set(before)
        return CoWorkerRule().evaluate(
            TeamChoice(
                viewer=self.board.viewer,
                assignee_id=values.assignee_id if values.co_worker_ids is not None else None,
                chosen=chosen,
                changed=[self.board.members.get(person) for person in sorted(changed)],
                plans_project=project_id in self.board.led,
            )
        )

    def _date_violations(
        self, values: TaskValues, changed: Collection[str], task: Task | None
    ) -> list[RuleViolation | None]:
        found: list[RuleViolation | None] = []
        if task is not None and {"planned_date", "start_time"} & set(changed):
            found.append(StepDatesRule().evaluate(len(self.board.dated_steps(task.id))))
        if values.planned_date is None:
            found.append(_missing("planned_date", "Hãy nhập ngày kế hoạch."))
        elif "planned_date" in changed:
            found.append(self.board.day_violation(self._people(values, task), values.planned_date))
            if task is not None:
                found.append(MovableRule().evaluate(task))
        elif task is not None and {"assignee_id", "co_worker_ids"} & set(changed):
            found += self._day_off_violations(values, task)
        if values.due_date is None:
            found.append(_missing("due_date", "Hãy nhập deadline."))
        elif task is None and values.planned_date is not None:
            found.append(
                DueAfterPlanRule().evaluate(DateSpan(planned_date=values.planned_date, due_date=values.due_date))
            )
        return found

    @staticmethod
    def _people(values: TaskValues, task: Task | None) -> list[str]:
        """Who will do the task with these values."""
        team = values.co_worker_ids if values.co_worker_ids is not None else (task.co_worker_ids if task else [])
        others = team if _project_id(values) is not None else []
        return list(dict.fromkeys(p for p in (values.assignee_id, *others) if p))

    def _day_off_violations(self, values: TaskValues, task: Task) -> list[RuleViolation | None]:
        """BR-54 other people on a day off that the ones before had declared."""
        people = self._people(values, task)
        found = []
        for part in self.board.parts_of(task):
            doers = [part.step.assignee_id] if part.step and part.step.assignee_id in people else people
            if part.is_open and self.board.day_violation(part.people, part.date) is None:
                found.append(self.board.day_violation(doers, part.date))
        return found[:1] if not any(found) else [next(v for v in found if v)]

    def ensure_reason(self, new: Task, changed: Collection[str], reason: str) -> None:
        """BR-13 moving the planned date after the deadline needs a reason."""
        if "planned_date" in changed:
            ReasonRule().check(self.span(new, reason))
        else:  # not asked for, only kept in the history: still at most 500 characters
            ReasonRule().check(DateSpan(planned_date=new.due_date, due_date=new.due_date, reason=reason))

    @staticmethod
    def span(task: Task, reason: str) -> DateSpan:
        return DateSpan(planned_date=task.planned_date, due_date=task.due_date, reason=reason)

    @staticmethod
    def raise_if_any(violations: list[RuleViolation]) -> None:
        if violations:
            raise BusinessRuleViolation(violations)

    @staticmethod
    def _fields(values: TaskValues) -> dict[str, object]:
        """The values as stored: no project, no co-workers outside the category Dự án, hours with 2 decimals."""
        project_id = _project_id(values)
        team = [] if project_id is None else values.co_worker_ids
        return {
            **({} if team is None else {"co_worker_ids": list(team)}),
            "title": values.title,
            "description": values.description,
            "category": values.category,
            "project_id": project_id,
            "assignee_id": values.assignee_id,
            "planned_date": values.planned_date,
            "start_time": values.start_time,
            "due_date": values.due_date,
            "priority": values.priority,
            "estimated_hours": to_hours(values.estimated_hours),
        }


def _project_id(values: TaskValues) -> str | None:
    return (values.project_id or None) if values.category == TaskCategory.PROJECT else None


def _missing(field: str, message: str) -> RuleViolation:
    return RuleViolation(rule_code="INPUT", message=message, field=field)
