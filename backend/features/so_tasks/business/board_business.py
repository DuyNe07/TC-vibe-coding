"""The team's data as one person sees it on one day: who they are, what they may open, tasks ready for the screen."""

import datetime as dt
from collections.abc import Iterable
from decimal import Decimal
from functools import cached_property

from backend.core.base import BaseBusiness, RuleViolation, stamp_of
from backend.core.current_user import CurrentUser
from backend.features.so_tasks.business.access_business import (
    AccessBusiness,
    CancelTaskRule,
    EditTaskRule,
    TeamViewRule,
    ViewTaskRule,
)
from backend.features.so_tasks.business.calendar_business import CalendarBusiness
from backend.features.so_tasks.business.move_business import MoveBusiness
from backend.features.so_tasks.business.task_business import TaskBusiness
from backend.features.so_tasks.constants import OVERLOAD_HOURS
from backend.features.so_tasks.exceptions import NothingSelectedError, TaskNotFoundError
from backend.features.so_tasks.models.checks import StatusChange, TaskAccess
from backend.features.so_tasks.models.clock import WorkSpan
from backend.features.so_tasks.models.entities import DateChange, Member, Overtime, Project, Task, TaskStep
from backend.features.so_tasks.models.enums import DateKind, ProjectStatus, TaskStatus
from backend.features.so_tasks.models.views import (
    Draft,
    FormOptions,
    NamedOption,
    OvertimeView,
    RiskView,
    TaskView,
    WorkPart,
    Workspace,
)


class BoardBusiness(BaseBusiness[Task]):
    def __init__(self, data: Workspace, user: CurrentUser | None, today: dt.date) -> None:
        self.data = data
        self.user = user
        self.today = today
        self.access = AccessBusiness()
        self.viewer = self.access.viewer(user, data.members)
        self.day = TaskBusiness(today)
        self.members = {m.id: m for m in data.members}
        self.projects = {p.id: p for p in data.projects}
        self.tasks = {t.id: t for t in data.tasks}
        self.calendar = CalendarBusiness(h.date for h in data.holidays)
        self.overtime = {(o.member_id, o.date): o for o in data.overtime}
        self.templates = {t.id: t for t in data.templates}
        self.emails = {e.id: e for e in data.emails}

    @cached_property
    def joined(self) -> frozenset[str]:
        """Projects this person takes part in: has a task in them, or leads them."""
        return self.access.joined_projects(self.viewer, self.data.tasks) | self.led

    @cached_property
    def led(self) -> frozenset[str]:
        """BR-39."""
        return self.access.led_projects(self.viewer, self.data.projects)

    @cached_property
    def move_counts(self) -> dict[str, int]:
        return MoveBusiness().move_counts(self.data.changes)

    @cached_property
    def _steps(self) -> dict[str, list[TaskStep]]:
        found: dict[str, list[TaskStep]] = {}
        for step in sorted(self.data.steps, key=lambda s: (s.position, s.created_at)):
            found.setdefault(step.task_id, []).append(step)
        return found

    def steps_of(self, task_id: str) -> list[TaskStep]:
        """BR-42 in their order."""
        return self._steps.get(task_id, [])

    def after(self, draft: Draft) -> "BoardBusiness":
        """The same board as it will be once ``draft`` is stored."""
        steps = {s.id: s for s in self.data.steps} | draft.steps
        for step_id in draft.removed_steps:
            steps.pop(step_id, None)
        update = {"tasks": list((self.tasks | draft.tasks).values()), "steps": list(steps.values())}
        return BoardBusiness(self.data.model_copy(update=update), self.user, self.today)

    # ---- parts of the calendar (BR-46) ----
    def dated_steps(self, task_id: str) -> list[TaskStep]:
        return [s for s in self.steps_of(task_id) if s.planned_date is not None]

    def step_hours(self, task_id: str) -> Decimal | None:
        """BR-46 the sum of the steps, None when no step has hours."""
        hours = [s.estimated_hours for s in self.steps_of(task_id) if s.estimated_hours]
        return sum(hours, Decimal(0)) if hours else None

    def hours_of(self, task: Task) -> Decimal | None:
        return self.step_hours(task.id) or task.estimated_hours

    def parts_of(self, task: Task) -> list[WorkPart]:
        """BR-46 its dated steps, else the task itself."""
        dated = self.dated_steps(task.id)
        if not dated:
            return [
                WorkPart(
                    task=task,
                    date=task.planned_date,
                    start_time=task.start_time,
                    hours=self.hours_of(task),
                    people=task.people,
                    is_open=task.is_open,
                )
            ]
        return [
            WorkPart(
                task=task,
                step=step,
                date=step.planned_date,
                start_time=step.start_time,
                hours=step.estimated_hours,
                people=self.people_of(task, step),
                is_open=task.is_open and not step.is_done,
            )
            for step in dated
        ]

    @staticmethod
    def people_of(task: Task, step: TaskStep) -> tuple[str, ...]:
        return (step.assignee_id,) if step.assignee_id in task.people else task.people

    # ---- one mail for several tasks (BR-61) ----
    @cached_property
    def _email_steps(self) -> dict[str, list[TaskStep]]:
        found: dict[str, list[TaskStep]] = {}
        for task in self.day.ordered(t for t in self.data.tasks if not t.is_cancelled):
            for step in self.steps_of(task.id):
                if step.email_id:
                    found.setdefault(step.email_id, []).append(step)
        return found

    def email_steps(self, email_id: str) -> list[TaskStep]:
        """The steps done by this mail; those of cancelled tasks do not count."""
        return self._email_steps.get(email_id, [])

    def open_email_steps(self, email_id: str) -> list[TaskStep]:
        return [s for s in self.email_steps(email_id) if not s.is_done and self.tasks[s.task_id].is_open]

    def sibling_to_edit(self, task: Task, step: TaskStep | None, field: str) -> Task:
        """The task itself, or another one with the same mail when only that one is this person's to change."""
        others = [self.tasks[s.task_id] for s in self.email_steps(step.email_id)] if step and step.email_id else []
        return next((t for t in [task, *others] if self.may_edit(t, field)), task)

    def merged(self, parts: Iterable[WorkPart], person_id: str | None = None) -> list[WorkPart]:
        """Every person sees a mail once, with its name and its hours counted once. ``person_id`` = the parts are
        those of one person."""
        parts = list(parts)
        groups: dict[tuple[str, dt.date], list[WorkPart]] = {}
        for part in parts:
            if part.email_id:
                groups.setdefault((part.email_id, part.date), []).append(part)
        shown: dict[str, WorkPart] = {}
        for group in groups.values():
            template = self.templates.get(group[0].step.template_id or "")
            hours = max((p.hours for p in group if p.hours), default=None)
            covered: set[str] = set()
            for part in sorted(group, key=lambda p: not p.is_open):
                wanted = part.people if person_id is None else (person_id,)
                people = tuple(p for p in wanted if p not in covered)
                covered.update(people)
                if people:
                    update = {"people": people, "hours": hours, "label": template.name if template else ""}
                    shown[part.id] = part.model_copy(update=update)
        return [shown.get(p.id, p) for p in parts if not p.email_id or p.id in shown]

    def current_part(self, task: Task) -> WorkPart:
        """BR-48 what the buttons of a task move: the first step to do, the last one when all are done."""
        parts = self.parts_of(task)
        left = [p for p in parts if p.step is None or not p.step.is_done]
        return min(left, key=part_order) if left else max(parts, key=lambda p: p.date)

    @cached_property
    def parts(self) -> list[WorkPart]:
        """Every part of the calendar, in the order of the tasks (BR-11)."""
        tasks = [t for t in self.day.ordered(self.data.tasks) if not t.is_cancelled]
        return self.merged(p for t in tasks for p in self.parts_of(t))

    @cached_property
    def clashing(self) -> frozenset[str]:
        """BR-47 parts whose time overlaps another one of the same person."""
        found = frozenset().union(*self.clashes_of.values())
        emails = {p.email_id for p in self.parts if p.id in found and p.email_id}
        return found | {s.id for email_id in emails for s in self.email_steps(email_id)}

    @cached_property
    def clashes_of(self) -> dict[str, set[str]]:
        """BR-47 the same for each person."""
        found: dict[str, set[str]] = {}
        days: dict[tuple[str, dt.date], list[WorkPart]] = {}
        for part in self.parts:
            if part.is_open and part.start_time is not None:
                for person in part.people:
                    days.setdefault((person, part.date), []).append(part)
        for (person, _), parts in days.items():
            for number, part in enumerate(parts):
                for other in parts[number + 1 :]:
                    if part.span.overlaps(other.span):
                        found.setdefault(person, set()).update((part.id, other.id))
        return found

    # ---- days off and overtime (BR-53, BR-54) ----
    def limit_on(self, person_id: str, day: dt.date) -> Decimal:
        """BR-54 hours one person can work that day. A day off without overtime keeps the 8 hours: only tasks planned
        before it became a day off are there."""
        extra = self.overtime.get((person_id, day))
        if extra is None:
            return OVERLOAD_HOURS
        return extra.hours + (OVERLOAD_HOURS if self.calendar.is_working_day(day) else 0)

    def day_violation(self, people: Iterable[str], day: dt.date) -> RuleViolation | None:
        """BR-05, BR-54 a working day, or a day off for which every one of these people declared overtime."""
        refused = self.calendar.working_day.evaluate(day)
        doers = list(people) if refused else []
        missing = [p for p in doers if (p, day) not in self.overtime]
        if not refused or (doers and not missing):
            return None
        if len(missing) == len(doers):
            return refused
        names = ", ".join(self.members[p].full_name for p in missing if p in self.members)
        return refused.model_copy(update={"message": f"{refused.message} {names} chưa khai tăng ca ngày này."})

    def overtime_view(self, item: Overtime) -> OvertimeView:
        member = self.members.get(item.member_id)
        return OvertimeView(
            data_stamp=stamp_of([item]),
            **item.model_dump(include={"id", "member_id", "date", "start_time", "note"}),
            hours=float(item.hours),
            full_name=member.full_name if member else "",
            time_text=WorkSpan(start=item.start_time, hours=float(item.hours)).text,
            can_edit=self.viewer.is_manager or item.member_id == self.viewer.member_id,
        )

    def overtime_views(self, first: dt.date, last: dt.date | None = None) -> list[OvertimeView]:
        found = [o for o in self.data.overtime if first <= o.date and (last is None or o.date <= last)]
        return [self.overtime_view(o) for o in sorted(found, key=lambda o: (o.date, o.start_time))]

    # ---- planned after the deadline (BR-51) ----
    def risks(self, tasks: Iterable[Task]) -> list[RiskView]:
        found = []
        for task in tasks:
            if not task.is_open or self.day.is_late(task):
                continue
            after = [p for p in self.parts_of(task) if p.is_open and p.date > task.due_date]
            if not after:
                continue
            part = max(after, key=lambda p: p.date)
            view, move = self.view(task, part), self.last_push(task)
            found.append(
                RiskView(
                    task_id=task.id,
                    title=part.title,
                    project_name=view.project_name,
                    people_names=view.people_names,
                    due_date=task.due_date,
                    new_date=part.date,
                    moved_by=move.changed_by_name if move else "",
                    moved_at=move.changed_at if move else None,
                    reason=move.reason if move else "",
                )
            )
        return sorted(found, key=lambda r: (r.due_date, r.title.casefold()))

    def pushes(self, task: Task) -> list[DateChange]:
        """BR-52 its moves beyond the deadline that were not undone, oldest first."""
        found = [
            c
            for c in self._changes.get(task.id, ())
            if c.kind == DateKind.PLANNED and not c.is_undone and c.new_date > task.due_date
        ]
        return sorted(found, key=lambda c: (c.changed_at, c.created_at))

    def last_push(self, task: Task) -> DateChange | None:
        return next(reversed(self.pushes(task)), None)

    @cached_property
    def _changes(self) -> dict[str, list[DateChange]]:
        found: dict[str, list[DateChange]] = {}
        for change in self.data.changes:
            found.setdefault(change.task_id, []).append(change)
        return found

    # ---- rights ----
    def ensure_manager(self) -> None:
        """BR-04."""
        self.access.ensure_valid(self.viewer)

    def ensure_reader(self, *, team_view: bool) -> None:
        """BR-37 every member when the screen only looks, else BR-04."""
        if team_view:
            TeamViewRule().check(self.viewer)
        else:
            self.ensure_manager()

    def task_or_raise(self, task_id: str) -> Task:
        task = self.tasks.get(task_id)
        if task is None:
            raise TaskNotFoundError()
        return task

    def visible_task(self, task_id: str) -> Task:
        """BR-07 the task, when this person may see it."""
        task = self.task_or_raise(task_id)
        ViewTaskRule().check(self._access(task))
        return task

    def readable_task(self, task_id: str) -> Task:
        """BR-37 any task of the team, to look only."""
        TeamViewRule().check(self.viewer)
        return self.task_or_raise(task_id)

    def may_write_note(self, task: Task) -> bool:
        return ViewTaskRule().is_satisfied_by(self._access(task))

    def _access(self, task: Task) -> TaskAccess:
        return TaskAccess(viewer=self.viewer, task=task, joined_projects=self.joined)

    def selected(self, task_ids: Iterable[str]) -> list[Task]:
        """The ticked tasks, each once."""
        tasks = [self.task_or_raise(task_id) for task_id in dict.fromkeys(task_ids)]
        if not tasks:
            raise NothingSelectedError()
        return tasks

    def ensure_editable(self, task: Task, fields: Iterable[str]) -> None:
        """BR-08, BR-39."""
        EditTaskRule().check(self._edit(task, fields))

    def edit_violation(self, task: Task, fields: Iterable[str]) -> RuleViolation | None:
        return EditTaskRule().evaluate(self._edit(task, fields))

    def may_edit(self, task: Task, *fields: str) -> bool:
        return EditTaskRule().is_satisfied_by(self._edit(task, fields))

    def _edit(self, task: Task, fields: Iterable[str]) -> TaskAccess:
        return TaskAccess(viewer=self.viewer, task=task, fields=frozenset(fields), plans_project=self.plans_task(task))

    def plans_task(self, task: Task) -> bool:
        """BR-39 a task of a project one leads, except the tasks of a Trưởng phòng / Trưởng team."""
        if task.project_id not in self.led:
            return False
        assignee = self.members.get(task.assignee_id)
        return task.assignee_id == self.viewer.member_id or assignee is None or not assignee.is_lead

    def status_change(self, task: Task, status: TaskStatus) -> StatusChange:
        return StatusChange(viewer=self.viewer, task=task, status=status, plans_project=self.plans_task(task))

    # ---- lists ----
    def my_tasks(self) -> list[Task]:
        me = self.viewer.member_id
        return [t for t in self.data.tasks if me is not None and me in t.people]

    def team(self) -> list[Member]:
        """Active members in the order of the settings screen."""
        return sort_members(m for m in self.data.members if m.is_active)

    def choosable_projects(self) -> list[Project]:
        """BR-02 / BR-03 running projects this person may put a task in."""
        found = [
            p
            for p in self.data.projects
            if p.status == ProjectStatus.ACTIVE and (self.viewer.is_manager or p.id in self.joined)
        ]
        return sorted(found, key=lambda p: p.name.casefold())

    # ---- views ----
    def options(self) -> FormOptions:
        return FormOptions(
            is_manager=self.viewer.is_manager,
            is_member=self.viewer.member_id is not None,
            my_member_id=self.viewer.member_id,
            my_name=self.viewer.name,
            members=[
                NamedOption(id=m.id, name=m.full_name, username=m.username, is_lead=m.is_lead) for m in self.team()
            ],
            projects=[
                NamedOption(id=p.id, name=p.name, can_assign=self.viewer.is_manager or p.id in self.led)
                for p in self.choosable_projects()
            ],
            today=self.today,
            default_planned_date=self.calendar.on_or_after(self.today),
            overtime=self.overtime_views(self.today),
        )

    def view(self, task: Task, part: WorkPart | None = None) -> TaskView:
        """``part`` = the one shown on a day of the calendar; by default the next one to do."""
        people = part.people if part else task.people
        part = part or self.current_part(task)
        hours = self.hours_of(task)
        member, project = self.members.get(task.assignee_id), self.projects.get(task.project_id or "")
        cancel = self.status_change(task, TaskStatus.CANCELLED)
        steps = self.steps_of(task.id)
        return TaskView(
            **task.model_dump(
                include={
                    "id", "title", "description", "category", "project_id", "assignee_id", "co_worker_ids", "created_by_name",
                    "planned_date", "start_time", "due_date", "status", "waiting_for", "priority", "completed_date",
                }
            ),
            data_stamp=stamp_of([task]),
            project_name=project.name if project else "",
            assignee_name=member.full_name if member else "",
            people_names=", ".join(self.members[i].full_name for i in people if i in self.members),
            estimated_hours=float(hours) if hours is not None else None,
            is_late=self.day.is_late(task),
            days_late=self.day.days_late(task),
            plan_after_due=part.is_open and part.date > task.due_date,
            move_count=self.move_counts.get(task.id, 0),
            is_mine=self.viewer.member_id is not None and self.viewer.member_id in task.people,
            can_edit_all=self.may_edit(task, "title"),
            can_edit_plan=self.may_edit(task, "planned_date"),
            can_cancel=self.may_edit(task, "status") and CancelTaskRule().is_satisfied_by(cancel),
            step_count=len(steps),
            steps_done=sum(s.is_done for s in steps),
            next_step=next((s.title for s in steps if not s.is_done), ""),
            step_id=part.step.id if part.step else None,
            part_title=part.title,
            part_date=part.date,
            part_start=part.start_time,
            part_hours=float(part.hours) if part.hours is not None else None,
            part_open=part.is_open,
            time_text=part.span.text if part.span else "",
            clashes=part.id in self.clashing,
            has_step_hours=self.step_hours(task.id) is not None,
        )  # fmt: skip

    def views(self, tasks: Iterable[Task]) -> list[TaskView]:
        return [self.view(task) for task in tasks]

    def part_views(self, parts: Iterable[WorkPart]) -> list[TaskView]:
        """The entries of one day, those with a start first (BR-45)."""
        return [self.view(p.task, p) for p in sorted(parts, key=time_order)]

    def day_views(self, person_id: str, tasks: Iterable[Task]) -> list[TaskView]:
        """BR-46 what this person has to do today of these tasks: the steps up to today, not those of later days."""
        shown: list[WorkPart] = []
        for task in tasks:
            mine = [p for p in self.parts_of(task) if p.is_open and person_id in p.people]
            now = [p for p in mine if p.step is None or p.date <= self.today]
            if not now and task.due_date == self.today:
                now = [self.current_part(task)]
            shown += now
        return self.part_views(self.merged(shown, person_id))


def time_order(part: WorkPart) -> tuple[bool, dt.time]:
    """BR-45 by start, the parts without one last."""
    return part.start_time is None, part.start_time or dt.time()


def part_order(part: WorkPart) -> tuple[dt.date, bool, dt.time]:
    return part.date, *time_order(part)


def sort_members(members: Iterable[Member]) -> list[Member]:
    return sorted(members, key=lambda m: (m.sort_order, m.full_name.casefold()))
