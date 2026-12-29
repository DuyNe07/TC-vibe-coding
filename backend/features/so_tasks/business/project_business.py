"""Projects: values and closing (BR-18), progress (BR-17), who sees, changes and closes which project (BR-07, BR-39, BR-40)."""

import datetime as dt
import unicodedata
from decimal import ROUND_HALF_UP, Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule, stamp_of
from backend.features.so_tasks.business.access_business import (
    CloseProjectRule,
    ManagerRule,
    OwnerRule,
    PlanProjectRule,
    TeamViewRule,
)
from backend.features.so_tasks.business.board_business import BoardBusiness, sort_members
from backend.features.so_tasks.business.task_rules import ensure_description
from backend.features.so_tasks.constants import PROGRESS_WEEKS, TITLE_MAX, TITLE_MIN
from backend.features.so_tasks.models.checks import ProjectAccess, ProjectChange, ProjectCheck
from backend.features.so_tasks.models.entities import Project, Task
from backend.features.so_tasks.models.enums import ProjectStatus, TaskStatus
from backend.features.so_tasks.models.views import ProgressRow, ProgressView, ProjectView


class ProjectRule(BaseBusinessRule[ProjectCheck]):
    code = "BR-18"
    message = (
        "Tên dự án phải có từ 3 đến 200 ký tự và không trùng; ngày kết thúc không trước ngày bắt đầu; "
        "dự án còn việc đang mở thì chưa đóng được."
    )
    field = "name"

    def is_satisfied_by(self, target: ProjectCheck) -> bool:
        return (
            TITLE_MIN <= len(target.name.strip()) <= TITLE_MAX
            and not target.name_taken
            and target.start_date is not None
            and target.end_date is not None
            and target.end_date >= target.start_date
            and not (target.closing and target.open_tasks)
        )


class ProjectBusiness(BaseBusiness[ProjectCheck]):
    def __init__(self, board: BoardBusiness) -> None:
        self.board = board

    def rules(self) -> tuple[ProjectRule]:
        return (ProjectRule(),)

    # ---- rights ----
    def ensure_planner(self, project: Project) -> None:
        """BR-39."""
        PlanProjectRule().check(self._access(project))

    def _access(self, project: Project) -> ProjectAccess:
        return ProjectAccess(viewer=self.board.viewer, project=project)

    def ensure_rights(self, values: ProjectChange, stored: Project | None) -> None:
        """BR-39, BR-40 before anything is saved."""
        if values.owner_id is None:  # an older caller, without the person in charge: managers only, as before
            self.board.ensure_manager()
        elif stored is None:
            TeamViewRule().check(self.board.viewer)
        else:
            self.ensure_planner(stored)
        if values.owner_id is not None:
            OwnerRule().check(self.board.members.get(values.owner_id))
            if stored is not None and values.owner_id != stored.owner_id:
                ManagerRule().check(self.board.viewer)
        was = stored.status if stored else ProjectStatus.ACTIVE
        if values.status != was:
            CloseProjectRule().check(self._access(stored or Project(**self._fields(values))))

    @staticmethod
    def _fields(values: ProjectChange) -> dict[str, object]:
        return values.model_dump(exclude={"owner_id"} if values.owner_id is None else set())

    def changed(self, values: ProjectChange, stored: Project | None) -> Project:
        """The project to store, after BR-18."""
        others = {_same(p.name) for p in self.board.data.projects if stored is None or p.id != stored.id}
        was = stored.status if stored else ProjectStatus.ACTIVE
        self.ensure_valid(
            ProjectCheck(
                name=values.name,
                start_date=values.start_date,
                end_date=values.end_date,
                closing=was == ProjectStatus.ACTIVE and values.status != ProjectStatus.ACTIVE,
                open_tasks=sum(t.is_open for t in self.tasks_of(stored)) if stored else 0,
                name_taken=_same(values.name) in others,
            )
        )
        ensure_description(values.description)
        fields = self._fields(values)
        if stored:
            return stored.model_copy(update=fields)
        viewer = self.board.viewer
        return Project(**fields, created_by=viewer.username, created_by_name=viewer.name)

    def tasks_of(self, project: Project) -> list[Task]:
        return self.board.day.ordered(t for t in self.board.data.tasks if t.project_id == project.id)

    def progress(self, tasks: list[Task]) -> int:
        """BR-17 done / not cancelled, in whole percent (0 without tasks)."""
        counted = [t for t in tasks if not t.is_cancelled]
        if not counted:
            return 0
        done = sum(t.status == TaskStatus.DONE for t in counted)
        return int((Decimal(done * 100) / len(counted)).quantize(Decimal(1), rounding=ROUND_HALF_UP))

    def visible(self, *, team_view: bool = False) -> list[Project]:
        """BR-39 every project when the screen asks for it, else BR-07: a member only gets the joined ones."""
        if team_view:
            TeamViewRule().check(self.board.viewer)
        every = team_view or self.board.viewer.is_manager
        found = [p for p in self.board.data.projects if every or p.id in self.board.joined]
        return sorted(found, key=lambda p: (p.end_date, p.name.casefold()))

    def timeline(self, project: Project, first_week: dt.date | None) -> ProgressView:
        """BR-36 every task that is not cancelled over a few weeks: from its planned date to its deadline."""
        monday = _monday(first_week or self._first_week(project))
        mondays = [monday + dt.timedelta(weeks=i) for i in range(PROGRESS_WEEKS)]
        tasks = sorted((t for t in self.tasks_of(project) if not t.is_cancelled), key=lambda t: t.planned_date)
        return ProgressView(
            mondays=mondays,
            this_monday=_monday(self.board.today),
            rows=[
                ProgressRow(
                    task=self.board.view(t),
                    weeks=[
                        _monday(self._begin(t)) <= week <= _monday(max(self._begin(t), t.due_date)) for week in mondays
                    ],
                )
                for t in tasks
            ],
        )

    def _begin(self, task: Task) -> dt.date:
        """BR-46 the first day of all its dated steps, done or not."""
        return min(part.date for part in self.board.parts_of(task))

    def _first_week(self, project: Project) -> dt.date:
        """BR-36 last week; the start of a project to come; the last weeks of a project that is over."""
        if self.board.today < project.start_date:
            return project.start_date
        if self.board.today > project.end_date:
            return project.end_date - dt.timedelta(weeks=PROGRESS_WEEKS - 1)
        return self.board.today - dt.timedelta(weeks=1)

    def view(self, project: Project) -> ProjectView:
        tasks = self.tasks_of(project)
        busy = {person for t in tasks if not t.is_cancelled for person in t.people}
        owner, access = self.board.members.get(project.owner_id or ""), self._access(project)
        return ProjectView(
            **project.model_dump(
                include={"id", "name", "description", "start_date", "end_date", "status", "owner_id", "created_by_name"}
            ),
            data_stamp=stamp_of([project]),
            owner_name=owner.full_name if owner else "",
            can_plan=PlanProjectRule().is_satisfied_by(access),
            can_close=CloseProjectRule().is_satisfied_by(access),
            task_count=sum(not t.is_cancelled for t in tasks),
            late_count=sum(self.board.day.is_late(t) for t in tasks),
            risk_count=len(self.board.risks(tasks)),
            progress_percent=self.progress(tasks),
            done_count=sum(t.status == TaskStatus.DONE for t in tasks),
            people=[m.full_name for m in sort_members(m for m in self.board.data.members if m.id in busy)],
        )


def _monday(day: dt.date) -> dt.date:
    return day - dt.timedelta(days=day.weekday())


def _same(name: str) -> str:
    return " ".join(unicodedata.normalize("NFC", name).split()).casefold()
