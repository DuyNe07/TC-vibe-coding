"""Fix 2026-12-29: two people change the same project, task or table row; who saves last is told."""

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import StaleDataError
from backend.features.so_tasks.dto.project_dto import GetProjectsRequest, SaveProjectRequest
from backend.features.so_tasks.dto.settings_dto import MemberInputDTO, SaveMembersRequest
from backend.features.so_tasks.dto.task_dto import GetTaskRequest, UpdateTaskRequest
from backend.features.so_tasks.models.enums import TaskCategory
from backend.features.so_tasks.services.get_projects_service import GetProjectsService
from backend.features.so_tasks.services.get_settings_view_service import GetSettingsViewService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.save_members_service import SaveMembersService
from backend.features.so_tasks.services.save_project_service import SaveProjectService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService
from backend.features.so_tasks.tests.helpers import TODAY, d, login, project, start, task


def test_a_project_and_a_task() -> None:
    start()
    project()
    item = task()
    login("lead")
    seen = GetProjectsService(TODAY).handle(GetProjectsRequest()).projects[0]
    form = {"project_id": seen.id, "start_date": d(1), "end_date": d(31)}
    first = {"name": "Tên mới", "data_stamp": seen.data_stamp}
    SaveProjectService(TODAY).handle(SaveProjectRequest(**form, **first))
    with pytest.raises(StaleDataError):
        SaveProjectService(TODAY).handle(SaveProjectRequest(**form, **first | {"name": "Tên khác"}))

    opened = GetTaskService(TODAY).handle(GetTaskRequest(task_id=item.id)).task
    fields = {
        "task_id": item.id, "category": TaskCategory.AD_HOC, "assignee_id": "an", "planned_date": opened.planned_date,
        "due_date": opened.due_date, "priority": opened.priority, "data_stamp": opened.data_stamp,
    }  # fmt: skip
    UpdateTaskService(TODAY).handle(UpdateTaskRequest(title="Người 1 sửa", **fields))
    with pytest.raises(StaleDataError):
        UpdateTaskService(TODAY).handle(UpdateTaskRequest(title="Việc thử", description="Người 2", **fields))
    assert GetTaskService(TODAY).handle(GetTaskRequest(task_id=item.id)).task.title == "Người 1 sửa"


def test_the_member_table() -> None:
    start()
    login("sep")
    seen = GetSettingsViewService(TODAY).handle(EmptyRequest())
    rows = [MemberInputDTO(**m.model_dump()) for m in seen.members]
    changed = [rows[0].model_copy(update={"full_name": "Tên mới"}), *rows[1:]]
    SaveMembersService(TODAY).handle(SaveMembersRequest(rows=changed, data_stamp=seen.members_stamp))
    with pytest.raises(StaleDataError):
        SaveMembersService(TODAY).handle(SaveMembersRequest(rows=rows, data_stamp=seen.members_stamp))
