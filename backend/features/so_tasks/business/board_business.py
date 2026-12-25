"""The team's data as one person sees it on one day: who they are, what they may open, tasks ready for the screen."""

import datetime as dt
from collections.abc import Iterable
from functools import cached_property

from backend.core.base import BaseBusiness, RuleViolation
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
from backend.features.so_tasks.exceptions import NothingSelectedError, TaskNotFoundError
from backend.features.so_tasks.models.checks import StatusChange, TaskAccess
from backend.features.so_tasks.models.entities import Member, Project, Task, TaskStep
from backend.features.so_tasks.models.enums import ProjectStatus, TaskStatus
from backend.features.so_tasks.models.views import FormOptions, NamedOption, TaskView, Workspace


class BoardBusiness(BaseBusiness[Task]):
    def __init__(self, data: Workspace, user: CurrentUser | None, today: dt.date) -> None:
        self.data = data
        self.today = today
        self.access = AccessBusiness()
        self.viewer = self.access.viewer(user, data.members)
        self.day = TaskBusiness(today)
        self.members = {m.id: m for m in data.members}
        self.projects = {p.id: p for p in data.projects}
        self.tasks = {t.id: t for t in data.tasks}
        self.calendar = CalendarBusiness(h.date for h in data.holidays)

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
        )

    def view(self, task: Task) -> TaskView:
        member, project = self.members.get(task.assignee_id), self.projects.get(task.project_id or "")
        cancel = self.status_change(task, TaskStatus.CANCELLED)
        steps = self.steps_of(task.id)
        return TaskView(
            **task.model_dump(
                include={
                    "id", "title", "description", "category", "project_id", "assignee_id", "co_worker_ids", "created_by_name",
                    "planned_date", "due_date", "status", "waiting_for", "priority", "completed_date",
                }
            ),
            project_name=project.name if project else "",
            assignee_name=member.full_name if member else "",
            people_names=", ".join(self.members[i].full_name for i in task.people if i in self.members),
            estimated_hours=float(task.estimated_hours) if task.estimated_hours is not None else None,
            is_late=self.day.is_late(task),
            days_late=self.day.days_late(task),
            plan_after_due=self.day.plan_after_due(task),
            move_count=self.move_counts.get(task.id, 0),
            is_mine=self.viewer.member_id is not None and self.viewer.member_id in task.people,
            can_edit_all=self.may_edit(task, "title"),
            can_edit_plan=self.may_edit(task, "planned_date"),
            can_cancel=self.may_edit(task, "status") and CancelTaskRule().is_satisfied_by(cancel),
            step_count=len(steps),
            steps_done=sum(s.is_done for s in steps),
            next_step=next((s.title for s in steps if not s.is_done), ""),
        )  # fmt: skip

    def views(self, tasks: Iterable[Task]) -> list[TaskView]:
        return [self.view(task) for task in tasks]


def sort_members(members: Iterable[Member]) -> list[Member]:
    return sorted(members, key=lambda m: (m.sort_order, m.full_name.casefold()))
