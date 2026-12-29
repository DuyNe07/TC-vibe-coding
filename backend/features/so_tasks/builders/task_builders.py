"""Views of the business layer -> DTOs of the task screens, and requests -> typed values."""

from collections.abc import Sequence

from backend.core.base import BaseBuilder
from backend.features.so_tasks.builders.email_builders import TaskEmailBuilder
from backend.features.so_tasks.dto.common_dto import (
    FormOptionsDTO,
    MemberOptionDTO,
    OvertimeDTO,
    PersonTodayDTO,
    ProjectOptionDTO,
    RiskDTO,
    TaskRowDTO,
)
from backend.features.so_tasks.dto.project_dto import PlanRowDTO
from backend.features.so_tasks.dto.task_dto import (
    AddTaskRequest,
    BoardSummaryDTO,
    DateChangeDTO,
    LinkDTO,
    MyTasksResponse,
    NoteDTO,
    StepDTO,
    TaskDetailResponse,
    TaskGroupDTO,
    UpdateTaskRequest,
)
from backend.features.so_tasks.dto.week_dto import (
    MonthDayDTO,
    MonthDTO,
    WeekCellDTO,
    WeekDayDTO,
    WeekResponse,
    WeekRowDTO,
)
from backend.features.so_tasks.models.checks import PlanRow, TaskValues
from backend.features.so_tasks.models.entities import DateChange, Task, TaskLink, TaskNote
from backend.features.so_tasks.models.enums import Priority, TaskCategory
from backend.features.so_tasks.models.views import (
    BoardSummary,
    FormOptions,
    GroupView,
    MonthView,
    OvertimeView,
    PersonToday,
    RiskView,
    StepView,
    TaskEmailView,
    TaskView,
    WeekView,
)


class TaskRowBuilder(BaseBuilder[TaskRowDTO]):
    def __init__(self, view: TaskView) -> None:
        self.view = view

    def build(self) -> TaskRowDTO:
        return TaskRowDTO(**self.view.model_dump())


class FormOptionsBuilder(BaseBuilder[FormOptionsDTO]):
    def __init__(self, options: FormOptions) -> None:
        self.options = options

    def build(self) -> FormOptionsDTO:
        options = self.options
        return FormOptionsDTO(
            **options.model_dump(exclude={"members", "projects", "overtime"}),
            overtime=[OvertimeDTO(**o.model_dump()) for o in options.overtime],
            members=[
                MemberOptionDTO(id=m.id, username=m.username, full_name=m.name, is_lead=m.is_lead)
                for m in options.members
            ],
            projects=[ProjectOptionDTO(id=p.id, name=p.name, can_assign=p.can_assign) for p in options.projects],
        )


class TaskGroupBuilder(BaseBuilder[TaskGroupDTO]):
    def __init__(self, group: GroupView) -> None:
        self.group = group

    def build(self) -> TaskGroupDTO:
        rows = [TaskRowBuilder(view).build() for view in self.group.tasks]
        return TaskGroupDTO(code=self.group.code, label=self.group.label, count=len(rows), tasks=rows)


class MyTasksResponseBuilder(BaseBuilder[MyTasksResponse]):
    """``order``: ids of every task of the groups, in the order of the cards (BR-35)."""

    def __init__(
        self,
        options: FormOptions,
        notice: str,
        groups: list[GroupView],
        order: list[str],
        summary: BoardSummary,
        people: list[PersonToday],
        risks: Sequence[RiskView] = (),
    ) -> None:
        self.options = options
        self.notice = notice
        self.groups = groups
        self.order = order
        self.summary = summary
        self.people = people
        self.risks = risks

    def build(self) -> MyTasksResponse:
        groups = [TaskGroupBuilder(group).build() for group in self.groups]
        rows = {row.id: row for group in groups for row in group.tasks}
        return MyTasksResponse(
            options=FormOptionsBuilder(self.options).build(),
            notice=self.notice,
            groups=groups,
            tasks=[rows[task_id] for task_id in self.order],
            summary=BoardSummaryDTO(**self.summary.model_dump()),
            risks=[RiskDTO(**r.model_dump()) for r in self.risks],
            people=[
                PersonTodayDTO(
                    **person.model_dump(exclude={"tasks"}),
                    tasks=[TaskRowBuilder(view).build() for view in person.tasks],
                )
                for person in self.people
            ],
        )


class TaskValuesBuilder(BaseBuilder[TaskValues]):
    """Form of UC-02 / UC-03 -> values to check."""

    def __init__(self, request: AddTaskRequest | UpdateTaskRequest, default_assignee: str | None = None) -> None:
        self.request = request
        self.default_assignee = default_assignee

    def build(self) -> TaskValues:
        values = TaskValues(**self.request.model_dump(include=set(TaskValues.model_fields)))
        return values if values.assignee_id else values.model_copy(update={"assignee_id": self.default_assignee})


class PlanRowBuilder(BaseBuilder[PlanRow]):
    """Row of the plan table (UC-12). A priority alone does not make a row: the table fills it by default."""

    def __init__(self, row: PlanRowDTO, project_id: str, stored: Task | None) -> None:
        self.row = row
        self.project_id = project_id
        self.stored = stored

    def build(self) -> PlanRow:
        row = self.row
        typed = (row.title, row.assignee_id, row.planned_date, row.due_date)
        return PlanRow(
            task_id=row.task_id or None,
            is_blank=not any(typed) and row.estimated_hours is None,
            values=TaskValues(
                title=row.title or "",
                category=TaskCategory.PROJECT,
                project_id=self.project_id,
                assignee_id=row.assignee_id,
                co_worker_ids=row.co_worker_ids,
                planned_date=row.planned_date,
                due_date=row.due_date,
                priority=row.priority or (self.stored.priority if self.stored else Priority.MEDIUM),
                estimated_hours=row.estimated_hours,
            ),
        )


class TaskDetailBuilder(BaseBuilder[TaskDetailResponse]):
    """``removable``: link ids this person may remove; ``web``: link ids that open in the browser."""

    def __init__(
        self,
        options: FormOptions,
        task: TaskView,
        notes: list[TaskNote],
        history: list[DateChange],
        links: list[TaskLink],
        *,
        can_add_link: bool,
        can_add_note: bool,
        can_edit_steps: bool,
        steps: list[StepView],
        unplanned_hours: float,
        removable: set[str],
        web: set[str],
        email: TaskEmailView | None = None,
        steps_stamp: str = "",
    ) -> None:
        self.options = options
        self.task = task
        self.notes = notes
        self.history = history
        self.links = links
        self.can_add_link = can_add_link
        self.can_add_note = can_add_note
        self.can_edit_steps = can_edit_steps
        self.steps = steps
        self.unplanned_hours = unplanned_hours
        self.removable = removable
        self.web = web
        self.email = email
        self.steps_stamp = steps_stamp

    def build(self) -> TaskDetailResponse:
        return TaskDetailResponse(
            options=FormOptionsBuilder(self.options).build(),
            task=TaskRowBuilder(self.task).build(),
            can_add_link=self.can_add_link,
            can_add_note=self.can_add_note,
            can_edit_steps=self.can_edit_steps,
            steps=[StepDTO(**s.model_dump()) for s in self.steps],
            unplanned_hours=self.unplanned_hours,
            steps_stamp=self.steps_stamp,
            email=TaskEmailBuilder(self.email).build() if self.email else None,
            notes=[
                NoteDTO(author=n.author, written_at=n.written_at, content=n.content, is_auto=n.is_auto)
                for n in self.notes
            ],
            history=[
                DateChangeDTO(
                    changed_by=c.changed_by_name,
                    step_title=self._step_title(c),
                    **c.model_dump(
                        include={
                            "changed_at",
                            "kind",
                            "old_date",
                            "new_date",
                            "reason",
                            "is_undone",
                            "old_time",
                            "new_time",
                        }
                    ),
                )
                for c in self.history
            ],
            links=[
                LinkDTO(
                    id=link.id,
                    name=link.name,
                    address=link.address,
                    is_web=link.id in self.web,
                    added_by=link.added_by_name,
                    added_at=link.added_at,
                    can_remove=link.id in self.removable,
                )
                for link in self.links
            ],
        )

    def _step_title(self, change: DateChange) -> str:
        if change.step_id is None:
            return ""
        return next((s.title for s in self.steps if s.id == change.step_id), "Bước đã xóa")


class WeekResponseBuilder(BaseBuilder[WeekResponse]):
    def __init__(
        self,
        options: FormOptions,
        week: WeekView,
        notice: str,
        month: MonthView | None = None,
        overtime: Sequence[OvertimeView] = (),
    ) -> None:
        self.options = options
        self.week = week
        self.notice = notice
        self.month = month
        self.overtime = overtime

    def build(self) -> WeekResponse:
        week = self.week
        rows = [
            WeekRowDTO(
                member_id=row.member_id,
                full_name=row.full_name,
                cells=[
                    WeekCellDTO(
                        **cell.model_dump(exclude={"tasks"}),
                        tasks=[TaskRowBuilder(view).build() for view in cell.tasks],
                    )
                    for cell in row.cells
                ],
            )
            for row in week.rows
        ]
        return WeekResponse(
            options=FormOptionsBuilder(self.options).build(),
            notice=self.notice,
            monday=week.monday,
            friday=week.friday,
            is_this_week=week.is_this_week,
            days=[WeekDayDTO(**day.model_dump()) for day in week.days],
            rows=rows,
            task_count=sum(len(cell.tasks) for row in rows for cell in row.cells),
            month=self._month(self.month) if self.month else None,
            overtime=[OvertimeDTO(**o.model_dump()) for o in self.overtime],
        )

    def _month(self, month: MonthView) -> MonthDTO:
        return MonthDTO(
            first=month.first,
            is_this_month=month.is_this_month,
            weeks=[
                [
                    MonthDayDTO(
                        **day.model_dump(exclude={"tasks"}),
                        tasks=[TaskRowBuilder(view).build() for view in day.tasks],
                    )
                    for day in days
                ]
                for days in month.weeks
            ],
            task_count=sum(len(day.tasks) for days in month.weeks for day in days),
        )
