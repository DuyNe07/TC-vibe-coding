"""Projects, recurring declarations and settings -> response DTOs (UC-10, UC-13, UC-19)."""

from backend.core.base import BaseBuilder
from backend.features.so_tasks.builders.task_builders import FormOptionsBuilder, TaskRowBuilder
from backend.features.so_tasks.dto.project_dto import ProgressDTO, ProgressRowDTO, ProjectRowDTO, ProjectsResponse
from backend.features.so_tasks.dto.recurring_dto import RecurringListResponse, RecurringRowDTO
from backend.features.so_tasks.dto.settings_dto import HolidayDTO, MemberDTO, SettingsResponse
from backend.features.so_tasks.models.entities import Holiday, Member
from backend.features.so_tasks.models.views import FormOptions, ProgressView, ProjectView, RecurringView, TaskView


class ProjectsResponseBuilder(BaseBuilder[ProjectsResponse]):
    def __init__(
        self,
        options: FormOptions,
        projects: list[ProjectView],
        selected: ProjectView | None,
        tasks: list[TaskView],
        progress: ProgressView | None = None,
    ) -> None:
        self.options = options
        self.projects = projects
        self.selected = selected
        self.tasks = tasks
        self.progress = progress

    def build(self) -> ProjectsResponse:
        return ProjectsResponse(
            options=FormOptionsBuilder(self.options).build(),
            projects=[ProjectRowDTO(**p.model_dump()) for p in self.projects],
            selected=ProjectRowDTO(**self.selected.model_dump()) if self.selected else None,
            tasks=[TaskRowBuilder(view).build() for view in self.tasks],
            progress=self._progress(self.progress) if self.progress else None,
        )

    def _progress(self, view: ProgressView) -> ProgressDTO:
        return ProgressDTO(
            mondays=view.mondays,
            this_monday=view.this_monday,
            rows=[ProgressRowDTO(task=TaskRowBuilder(row.task).build(), weeks=row.weeks) for row in view.rows],
        )


class RecurringListBuilder(BaseBuilder[RecurringListResponse]):
    def __init__(self, options: FormOptions, items: list[RecurringView]) -> None:
        self.options = options
        self.items = items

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
        }
        return RecurringListResponse(
            options=FormOptionsBuilder(self.options).build(),
            items=[
                RecurringRowDTO(
                    **view.item.model_dump(include=fields),
                    repeat=view.item.kind,
                    estimated_hours=float(view.item.estimated_hours) if view.item.estimated_hours else None,
                    assignee_name=view.assignee_name,
                    next_due_date=view.next_due_date,
                )
                for view in self.items
            ],
        )


class SettingsResponseBuilder(BaseBuilder[SettingsResponse]):
    def __init__(self, members: list[Member], holidays: list[Holiday]) -> None:
        self.members = members
        self.holidays = holidays

    def build(self) -> SettingsResponse:
        return SettingsResponse(
            members=[MemberDTO(**m.model_dump(exclude={"created_at", "updated_at"})) for m in self.members],
            holidays=[HolidayDTO(id=h.id, date=h.date, name=h.name) for h in self.holidays],
        )
