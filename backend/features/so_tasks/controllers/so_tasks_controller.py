"""Top layer of feature "Công việc phòng SO". Pages call it through gateway.open(...).

No ``@cached_query`` anywhere: every read depends on who is logged in (BR-07, BR-37) and on today's date (BR-10, BR-11).
"""

from backend.core.base import BaseController, EmptyRequest, FileDownloadDTO
from backend.core.jobs import scheduled
from backend.features.so_tasks.dto.common_dto import MessageResponse
from backend.features.so_tasks.dto.overview_dto import OverviewRequest, OverviewResponse
from backend.features.so_tasks.dto.project_dto import (
    GetProjectsRequest,
    ProjectsResponse,
    SaveProjectPlanRequest,
    SaveProjectRequest,
    SaveProjectResponse,
)
from backend.features.so_tasks.dto.recurring_dto import (
    ListRecurringRequest,
    RecurringListResponse,
    SaveRecurringRequest,
)
from backend.features.so_tasks.dto.settings_dto import SaveHolidaysRequest, SaveMembersRequest, SettingsResponse
from backend.features.so_tasks.dto.task_dto import (
    AddLinkRequest,
    AddNoteRequest,
    AddTaskRequest,
    ChangeStatusRequest,
    GetTaskRequest,
    ListMyTasksRequest,
    MoveTasksRequest,
    MoveTasksResponse,
    MyTasksResponse,
    RemoveLinkRequest,
    TaskDetailResponse,
    UpdateTaskRequest,
)
from backend.features.so_tasks.dto.week_dto import GetWeekRequest, WeekResponse
from backend.features.so_tasks.services.add_link_service import AddLinkService
from backend.features.so_tasks.services.add_note_service import AddNoteService
from backend.features.so_tasks.services.add_task_service import AddTaskService
from backend.features.so_tasks.services.change_status_service import ChangeStatusService
from backend.features.so_tasks.services.create_due_recurring_service import CreateDueRecurringService
from backend.features.so_tasks.services.export_overview_service import ExportOverviewService
from backend.features.so_tasks.services.get_overview_service import GetOverviewService
from backend.features.so_tasks.services.get_projects_service import GetProjectsService
from backend.features.so_tasks.services.get_settings_view_service import GetSettingsViewService
from backend.features.so_tasks.services.get_task_service import GetTaskService
from backend.features.so_tasks.services.get_week_service import GetWeekService
from backend.features.so_tasks.services.list_my_tasks_service import ListMyTasksService
from backend.features.so_tasks.services.list_recurring_service import ListRecurringService
from backend.features.so_tasks.services.move_tasks_service import MoveTasksService
from backend.features.so_tasks.services.remove_link_service import RemoveLinkService
from backend.features.so_tasks.services.save_holidays_service import SaveHolidaysService
from backend.features.so_tasks.services.save_members_service import SaveMembersService
from backend.features.so_tasks.services.save_project_plan_service import SaveProjectPlanService
from backend.features.so_tasks.services.save_project_service import SaveProjectService
from backend.features.so_tasks.services.save_recurring_service import SaveRecurringService
from backend.features.so_tasks.services.send_morning_mail_service import SendMorningMailService
from backend.features.so_tasks.services.undo_last_move_service import UndoLastMoveService
from backend.features.so_tasks.services.update_task_service import UpdateTaskService


class SoTasksController(BaseController):
    def list_my_tasks(self, request: ListMyTasksRequest) -> MyTasksResponse:
        """UC-01 Xem việc."""
        return ListMyTasksService().handle(request)

    def add_task(self, request: AddTaskRequest) -> MessageResponse:
        """UC-02 Thêm việc."""
        return AddTaskService().handle(request)

    def update_task(self, request: UpdateTaskRequest) -> MessageResponse:
        """UC-03 Sửa việc."""
        return UpdateTaskService().handle(request)

    def change_status(self, request: ChangeStatusRequest) -> MessageResponse:
        """UC-04 Đổi trạng thái."""
        return ChangeStatusService().handle(request)

    def move_tasks(self, request: MoveTasksRequest) -> MoveTasksResponse:
        """UC-05 Dời ngày kế hoạch."""
        return MoveTasksService().handle(request)

    def undo_last_move(self, request: EmptyRequest) -> MessageResponse:
        """UC-06 Hoàn tác lần dời gần nhất."""
        return UndoLastMoveService().handle(request)

    def add_note(self, request: AddNoteRequest) -> MessageResponse:
        """UC-07 Thêm ghi chú."""
        return AddNoteService().handle(request)

    def get_task(self, request: GetTaskRequest) -> TaskDetailResponse:
        """UC-08 Xem chi tiết một việc."""
        return GetTaskService().handle(request)

    def get_week(self, request: GetWeekRequest) -> WeekResponse:
        """UC-09 Xem lịch."""
        return GetWeekService().handle(request)

    def get_projects(self, request: GetProjectsRequest) -> ProjectsResponse:
        """UC-10 Xem dự án."""
        return GetProjectsService().handle(request)

    def save_project(self, request: SaveProjectRequest) -> SaveProjectResponse:
        """UC-11 Thêm / sửa dự án."""
        return SaveProjectService().handle(request)

    def save_project_plan(self, request: SaveProjectPlanRequest) -> MessageResponse:
        """UC-12 Lập kế hoạch và phân bổ việc trong dự án."""
        return SaveProjectPlanService().handle(request)

    def list_recurring(self, request: ListRecurringRequest) -> RecurringListResponse:
        """UC-13 Xem việc định kỳ."""
        return ListRecurringService().handle(request)

    def save_recurring(self, request: SaveRecurringRequest) -> MessageResponse:
        """UC-14 Thêm / sửa việc định kỳ."""
        return SaveRecurringService().handle(request)

    @scheduled(at="06:00", title="Tạo việc định kỳ")
    def create_due_recurring(self, request: EmptyRequest) -> MessageResponse:
        """UC-15 Tạo việc định kỳ."""
        return CreateDueRecurringService().handle(request)

    def get_overview(self, request: OverviewRequest) -> OverviewResponse:
        """UC-16 Xem tổng quan."""
        return GetOverviewService().handle(request)

    def export_overview(self, request: OverviewRequest) -> FileDownloadDTO:
        """UC-17 Xuất Excel."""
        return ExportOverviewService().handle(request)

    @scheduled(at="07:30", weekday=("mon", "tue", "wed", "thu", "fri"), title="Email nhắc việc buổi sáng")
    def send_morning_mail(self, request: EmptyRequest) -> MessageResponse:
        """UC-18 Gửi email buổi sáng."""
        return SendMorningMailService().handle(request)

    def get_settings_view(self, request: EmptyRequest) -> SettingsResponse:
        """UC-19 Xem cài đặt."""
        return GetSettingsViewService().handle(request)

    def save_members(self, request: SaveMembersRequest) -> MessageResponse:
        """UC-20 Lưu thành viên."""
        return SaveMembersService().handle(request)

    def save_holidays(self, request: SaveHolidaysRequest) -> MessageResponse:
        """UC-21 Lưu ngày nghỉ."""
        return SaveHolidaysService().handle(request)

    def add_link(self, request: AddLinkRequest) -> MessageResponse:
        """UC-22 Thêm đường dẫn vào việc."""
        return AddLinkService().handle(request)

    def remove_link(self, request: RemoveLinkRequest) -> MessageResponse:
        """UC-23 Gỡ đường dẫn."""
        return RemoveLinkService().handle(request)
