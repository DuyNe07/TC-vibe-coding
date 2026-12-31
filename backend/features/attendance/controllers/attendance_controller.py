"""Top layer of feature "Chấm công". Pages call it through gateway.open(...)."""

from backend.core.base import BaseController, EmptyRequest, FileDownloadDTO, cached_query
from backend.features.attendance.dto.export_dto import ExportOverviewRequest
from backend.features.attendance.dto.import_dto import (
    ImportFilesRequest,
    ImportFilesResponse,
    ImportHistoryResponse,
)
from backend.features.attendance.dto.overview_dto import OverviewRequest, OverviewResponse
from backend.features.attendance.dto.profile_dto import (
    MyProfileResponse,
    SaveMyProfileRequest,
    SaveMyProfileResponse,
)
from backend.features.attendance.dto.timesheet_dto import (
    MyTimesheetRequest,
    PersonTimesheetRequest,
    PersonTimesheetResponse,
)
from backend.features.attendance.dto.wrapped_dto import MyWrappedResponse
from backend.features.attendance.services.commit_import_service import CommitImportService
from backend.features.attendance.services.create_my_wrapped_service import CreateMyWrappedService
from backend.features.attendance.services.export_overview_service import ExportOverviewService
from backend.features.attendance.services.get_my_profile_service import GetMyProfileService
from backend.features.attendance.services.get_my_timesheet_service import GetMyTimesheetService
from backend.features.attendance.services.get_my_wrapped_service import GetMyWrappedService
from backend.features.attendance.services.get_overview_service import GetOverviewService
from backend.features.attendance.services.get_person_timesheet_service import GetPersonTimesheetService
from backend.features.attendance.services.list_imports_service import ListImportsService
from backend.features.attendance.services.preview_import_service import PreviewImportService
from backend.features.attendance.services.save_my_profile_service import SaveMyProfileService


class AttendanceController(BaseController):
    def preview_import(self, request: ImportFilesRequest) -> ImportFilesResponse:
        """UC-01 Kiểm tra file trước khi lưu."""
        return PreviewImportService().handle(request)

    def commit_import(self, request: ImportFilesRequest) -> ImportFilesResponse:
        """UC-02 Lưu file chấm công."""
        return CommitImportService().handle(request)

    @cached_query
    def list_imports(self, request: EmptyRequest) -> ImportHistoryResponse:
        """UC-03 Lịch sử tải lên."""
        return ListImportsService().handle(request)

    def get_my_profile(self, request: EmptyRequest) -> MyProfileResponse:
        """UC-04 Xem mã nhân viên và email của tôi."""
        return GetMyProfileService().handle(request)

    def save_my_profile(self, request: SaveMyProfileRequest) -> SaveMyProfileResponse:
        """UC-05 Lưu mã nhân viên và email của tôi."""
        return SaveMyProfileService().handle(request)

    def get_my_timesheet(self, request: MyTimesheetRequest) -> PersonTimesheetResponse:
        """UC-06 Xem chấm công của tôi."""
        return GetMyTimesheetService().handle(request)

    @cached_query
    def get_overview(self, request: OverviewRequest) -> OverviewResponse:
        """UC-07 Xem dữ liệu chấm công theo kỳ và nhóm."""
        return GetOverviewService().handle(request)

    @cached_query
    def get_person_timesheet(self, request: PersonTimesheetRequest) -> PersonTimesheetResponse:
        """UC-08 Xem chấm công của một nhân viên."""
        return GetPersonTimesheetService().handle(request)

    def export_overview(self, request: ExportOverviewRequest) -> FileDownloadDTO:
        """UC-09 Tải báo cáo Excel."""
        return ExportOverviewService().handle(request)

    def get_my_wrapped(self, request: EmptyRequest) -> MyWrappedResponse:
        """UC-10 Xem Wrapped đi làm của tôi."""
        return GetMyWrappedService().handle(request)

    def create_my_wrapped(self, request: EmptyRequest) -> MyWrappedResponse:
        """UC-11 Khởi tạo Wrapped đi làm của tôi."""
        return CreateMyWrappedService().handle(request)
