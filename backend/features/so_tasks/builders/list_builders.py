"""Projects, recurring declarations and settings -> response DTOs (UC-10, UC-13, UC-19)."""

from collections.abc import Sequence

from backend.core.base import BaseBuilder, stamp_of
from backend.features.so_tasks.builders.email_builders import EmailTemplateBuilder
from backend.features.so_tasks.builders.task_builders import FormOptionsBuilder, TaskRowBuilder
from backend.features.so_tasks.dto.common_dto import RiskDTO
from backend.features.so_tasks.dto.project_dto import ProgressDTO, ProgressRowDTO, ProjectRowDTO, ProjectsResponse
from backend.features.so_tasks.dto.recurring_dto import RecurringListResponse, RecurringRowDTO, RecurringStepDTO
from backend.features.so_tasks.dto.settings_dto import HolidayDTO, MemberDTO, SettingsResponse
from backend.features.so_tasks.models.entities import Holiday, Member, RecurringTask
from backend.features.so_tasks.models.views import (
    FormOptions,
    ProgressView,
    ProjectView,
    RecurringView,
    RiskView,
    TaskView,
    TemplateView,
)


class ProjectsResponseBuilder(BaseBuilder[ProjectsResponse]):
    def __init__(
        self,
        options: FormOptions,
        projects: list[ProjectView],
        selected: ProjectView | None,
        tasks: list[TaskView],
        progress: ProgressView | None = None,
        risks: Sequence[RiskView] = (),
        tasks_stamp: str = "",
    ) -> None:
        self.options = options
        self.projects = projects
        self.selected = selected
        self.tasks = tasks
        self.progress = progress
        self.risks = risks
        self.tasks_stamp = tasks_stamp

    def build(self) -> ProjectsResponse:
        return ProjectsResponse(
            options=FormOptionsBuilder(self.options).build(),
            projects=[ProjectRowDTO(**p.model_dump()) for p in self.projects],
            selected=ProjectRowDTO(**self.selected.model_dump()) if self.selected else None,
            tasks=[TaskRowBuilder(view).build() for view in self.tasks],
            progress=self._progress(self.progress) if self.progress else None,
            risks=[RiskDTO(**r.model_dump()) for r in self.risks],
            tasks_stamp=self.tasks_stamp,
        )

    def _progress(self, view: ProgressView) -> ProgressDTO:
        return ProgressDTO(
            mondays=view.mondays,
            this_monday=view.this_monday,
            rows=[ProgressRowDTO(task=TaskRowBuilder(row.task).build(), weeks=row.weeks) for row in view.rows],
        )


class RecurringListBuilder(BaseBuilder[RecurringListResponse]):
    def __init__(
        self, options: FormOptions, items: list[RecurringView], templates: Sequence[TemplateView] = ()
    ) -> None:
        self.options = options
        self.items = items
        self.templates = templates

    def build(self) -> RecurringListResponse:
        fields = {
            "id",
            "title",
            "description",
            "assignee_id",
            "due_day",
            "due_working_day",
            "due_weekday",
            "priority",
            "is_active",
            "start_time",
            "created_by_name",
        }
        return RecurringListResponse(
            options=FormOptionsBuilder(self.options).build(),
            templates=[EmailTemplateBuilder(view).build() for view in self.templates],
            items=[
                RecurringRowDTO(
                    **view.item.model_dump(include=fields),
                    data_stamp=stamp_of([view.item]),
                    repeat=view.item.kind,
                    estimated_hours=float(view.item.estimated_hours) if view.item.estimated_hours else None,
                    total_hours=_total_hours(view.item),
                    access=view.access,
                    self_made=view.self_made,
                    steps=[
                        RecurringStepDTO(
                            **s.model_dump(exclude={"estimated_hours"}),
                            estimated_hours=float(s.estimated_hours) if s.estimated_hours else None,
                        )
                        for s in view.item.steps
                    ],
                    assignee_name=view.assignee_name,
                    next_due_date=view.next_due_date,
                )
                for view in self.items
            ],
        )


def _total_hours(item: RecurringTask) -> float | None:
    """The hours of the steps when they have some (BR-46), else those of the declaration."""
    steps = [s.estimated_hours for s in item.steps if s.estimated_hours]
    total = sum(steps) if steps else item.estimated_hours
    return float(total) if total else None


class SettingsResponseBuilder(BaseBuilder[SettingsResponse]):
    def __init__(self, members: list[Member], holidays: list[Holiday]) -> None:
        self.members = members
        self.holidays = holidays

    def build(self) -> SettingsResponse:
        return SettingsResponse(
            members=[MemberDTO(**m.model_dump(exclude={"created_at", "updated_at"})) for m in self.members],
            holidays=[HolidayDTO(id=h.id, date=h.date, name=h.name) for h in self.holidays],
            members_stamp=stamp_of(self.members),
            holidays_stamp=stamp_of(self.holidays),
        )
