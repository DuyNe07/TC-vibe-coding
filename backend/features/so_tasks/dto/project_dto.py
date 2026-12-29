"""Input / output of the project screen (UC-10, UC-11, UC-12)."""

import datetime as dt

from backend.core.base import BaseDTO, BaseRequestDTO, BaseResponseDTO
from backend.features.so_tasks.dto.common_dto import FormOptionsDTO, RiskDTO, TaskRowDTO
from backend.features.so_tasks.models.enums import Priority, ProjectStatus


class GetProjectsRequest(BaseRequestDTO):
    status: ProjectStatus | None = ProjectStatus.ACTIVE  # None = every status
    project_id: str | None = None
    first_week: dt.date | None = None  # any day of the first week of the progress table, None = BR-36
    team_view: bool = False  # BR-39: every project, to every member


class ProjectRowDTO(BaseDTO):
    id: str
    name: str
    description: str
    start_date: dt.date
    end_date: dt.date
    status: ProjectStatus
    task_count: int  # cancelled tasks are not counted
    late_count: int
    risk_count: int = 0  # BR-51
    progress_percent: int
    done_count: int = 0
    people: list[str] = []  # who has tasks in the project
    owner_id: str | None = None
    owner_name: str = ""
    created_by_name: str = ""
    can_plan: bool = False  # BR-39: change it, plan it, give its tasks
    can_close: bool = False  # BR-40: change its status
    data_stamp: str = ""  # goes back with the save request


class ProgressRowDTO(BaseDTO):
    task: TaskRowDTO
    weeks: list[bool]  # one per week of the table: the task runs in that week


class ProgressDTO(BaseDTO):
    """BR-36 the tasks of the project over a few weeks."""

    mondays: list[dt.date]
    this_monday: dt.date
    rows: list[ProgressRowDTO]


class ProjectsResponse(BaseResponseDTO):
    options: FormOptionsDTO
    projects: list[ProjectRowDTO]
    selected: ProjectRowDTO | None = None
    tasks: list[TaskRowDTO] = []  # every task of the selected project, finished and cancelled ones too
    progress: ProgressDTO | None = None
    risks: list[RiskDTO] = []  # of the selected project
    tasks_stamp: str = ""  # goes back with the plan table


class SaveProjectRequest(BaseRequestDTO):
    project_id: str | None = None
    name: str = ""
    description: str = ""
    start_date: dt.date | None
    end_date: dt.date | None
    status: ProjectStatus = ProjectStatus.ACTIVE
    owner_id: str | None = None  # None = an older caller that knows no owner, "" = nobody chosen (BR-40)
    data_stamp: str = ""  # stored version the form was opened with; refused when somebody else saved in between


class SaveProjectResponse(BaseResponseDTO):
    message: str
    project_id: str


class PlanRowDTO(BaseDTO):
    task_id: str | None = None  # None = a new row
    title: str | None = None
    assignee_id: str | None = None
    co_worker_ids: list[str] | None = None  # BR-41, None = not said: they stay as they are
    planned_date: dt.date | None = None
    due_date: dt.date | None = None
    priority: Priority | None = None  # None on a new row = Trung bình
    estimated_hours: float | None = None


class SaveProjectPlanRequest(BaseRequestDTO):
    project_id: str
    rows: list[PlanRowDTO] = []
    reason: str = ""
    data_stamp: str = ""  # of the stored rows the table was merged with; refused when they are not the newest ones
