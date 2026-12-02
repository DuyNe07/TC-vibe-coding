"""Top layer of feature "Báo cáo sản xuất hằng ngày". Pages call it through gateway.open(...).

One method = one use case = one service.
"""

from backend.core.base import BaseController, EmptyRequest, FileDownloadDTO, cached_query
from backend.features.daily_production_report.dto.common_dto import ActionResponse, ReportDateRequest
from backend.features.daily_production_report.dto.entry_dto import (
    EntryFormResponse,
    NoProductionRequest,
    OpenEntryFormRequest,
    PreviewEntryRequest,
    PreviewEntryResponse,
    ReadSewingFileRequest,
    ReadSewingFileResponse,
    SaveDyeingPlanRequest,
    SewingTemplateRequest,
    SubmitEntryRequest,
)
from backend.features.daily_production_report.dto.history_dto import (
    HistoryCommitResponse,
    HistoryFileRequest,
    HistoryPreviewResponse,
)
from backend.features.daily_production_report.dto.ping_dto import PingRequest, PingResponse
from backend.features.daily_production_report.dto.report_dto import (
    ActionLogResponse,
    DailyReportResponse,
    ListReportDaysRequest,
    MailContentResponse,
    ReopenReportRequest,
    ReportDaysResponse,
    SaveSectionNoteRequest,
)
from backend.features.daily_production_report.dto.settings_dto import (
    MailSettingsDTO,
    SaveFixedTargetsRequest,
    SaveHolidaysRequest,
    SaveNoteTemplatesRequest,
    SaveThresholdsRequest,
    SettingsResponse,
)
from backend.features.daily_production_report.dto.status_dto import ReturnEntryRequest, SubmissionStatusResponse
from backend.features.daily_production_report.services.approve_report_service import ApproveReportService
from backend.features.daily_production_report.services.commit_history_service import CommitHistoryService
from backend.features.daily_production_report.services.download_history_template_service import (
    DownloadHistoryTemplateService,
)
from backend.features.daily_production_report.services.download_sewing_template_service import (
    DownloadSewingTemplateService,
)
from backend.features.daily_production_report.services.export_report_excel_service import ExportReportExcelService
from backend.features.daily_production_report.services.get_daily_report_service import GetDailyReportService
from backend.features.daily_production_report.services.get_mail_content_service import GetMailContentService
from backend.features.daily_production_report.services.get_settings_service import GetSettingsService
from backend.features.daily_production_report.services.get_submission_status_service import (
    GetSubmissionStatusService,
)
from backend.features.daily_production_report.services.list_action_log_service import ListActionLogService
from backend.features.daily_production_report.services.list_report_days_service import ListReportDaysService
from backend.features.daily_production_report.services.open_entry_form_service import OpenEntryFormService
from backend.features.daily_production_report.services.ping_service import PingService
from backend.features.daily_production_report.services.preview_entry_service import PreviewEntryService
from backend.features.daily_production_report.services.preview_history_service import PreviewHistoryService
from backend.features.daily_production_report.services.read_sewing_file_service import ReadSewingFileService
from backend.features.daily_production_report.services.reopen_report_service import ReopenReportService
from backend.features.daily_production_report.services.report_no_production_service import (
    ReportNoProductionService,
)
from backend.features.daily_production_report.services.return_entry_service import ReturnEntryService
from backend.features.daily_production_report.services.save_dyeing_plan_service import SaveDyeingPlanService
from backend.features.daily_production_report.services.save_fixed_targets_service import SaveFixedTargetsService
from backend.features.daily_production_report.services.save_holidays_service import SaveHolidaysService
from backend.features.daily_production_report.services.save_mail_settings_service import SaveMailSettingsService
from backend.features.daily_production_report.services.save_note_templates_service import SaveNoteTemplatesService
from backend.features.daily_production_report.services.save_section_note_service import SaveSectionNoteService
from backend.features.daily_production_report.services.save_thresholds_service import SaveThresholdsService
from backend.features.daily_production_report.services.submit_entry_service import SubmitEntryService


class DailyProductionReportController(BaseController):
    def ping(self, request: PingRequest) -> PingResponse:
        """Kiểm tra kết nối backend (scaffold)."""
        return PingService().handle(request)

    # ---- Screen 1 ----
    def open_entry_form(self, request: OpenEntryFormRequest) -> EntryFormResponse:
        """UC-01 Mở phiếu nhập số của đơn vị."""
        return OpenEntryFormService().handle(request)

    @cached_query
    def preview_entry(self, request: PreviewEntryRequest) -> PreviewEntryResponse:
        """UC-25 Xem trước số tính và ngưỡng."""
        return PreviewEntryService().handle(request)

    def submit_entry(self, request: SubmitEntryRequest) -> ActionResponse:
        """UC-02 Gửi số (gửi lần đầu hoặc sửa)."""
        return SubmitEntryService().handle(request)

    def report_no_production(self, request: NoProductionRequest) -> ActionResponse:
        """UC-03 Báo không sản xuất."""
        return ReportNoProductionService().handle(request)

    @cached_query
    def download_sewing_template(self, request: SewingTemplateRequest) -> FileDownloadDTO:
        """UC-04 Tải file mẫu số May."""
        return DownloadSewingTemplateService().handle(request)

    def read_sewing_file(self, request: ReadSewingFileRequest) -> ReadSewingFileResponse:
        """UC-05 Đọc file số May vào phiếu."""
        return ReadSewingFileService().handle(request)

    def save_dyeing_plan(self, request: SaveDyeingPlanRequest) -> ActionResponse:
        """UC-06 Nhập mục tiêu tháng Nhuộm HCM."""
        return SaveDyeingPlanService().handle(request)

    # ---- Screen 2 ----
    def get_submission_status(self, request: ReportDateRequest) -> SubmissionStatusResponse:
        """UC-07 Xem tình trạng gửi số."""
        return GetSubmissionStatusService().handle(request)

    def return_entry(self, request: ReturnEntryRequest) -> ActionResponse:
        """UC-09 Trả lại số cho đơn vị."""
        return ReturnEntryService().handle(request)

    # ---- Screens 3 and 4 ----
    def get_daily_report(self, request: ReportDateRequest) -> DailyReportResponse:
        """UC-08 Xem báo cáo ngày."""
        return GetDailyReportService().handle(request)

    def save_section_note(self, request: SaveSectionNoteRequest) -> ActionResponse:
        """UC-10 Sửa ghi chú báo cáo."""
        return SaveSectionNoteService().handle(request)

    def approve_report(self, request: ReportDateRequest) -> ActionResponse:
        """UC-11 Duyệt báo cáo."""
        return ApproveReportService().handle(request)

    def reopen_report(self, request: ReopenReportRequest) -> ActionResponse:
        """UC-12 Mở lại báo cáo."""
        return ReopenReportService().handle(request)

    def get_mail_content(self, request: ReportDateRequest) -> MailContentResponse:
        """UC-13 Lấy nội dung mail."""
        return GetMailContentService().handle(request)

    def export_report_excel(self, request: ReportDateRequest) -> FileDownloadDTO:
        """UC-14 Xuất Excel báo cáo ngày."""
        return ExportReportExcelService().handle(request)

    def list_action_log(self, request: ReportDateRequest) -> ActionLogResponse:
        """UC-24 Xem nhật ký thao tác."""
        return ListActionLogService().handle(request)

    def list_report_days(self, request: ListReportDaysRequest) -> ReportDaysResponse:
        """UC-27 Danh sách ngày báo cáo."""
        return ListReportDaysService().handle(request)

    # ---- Screen 5 ----
    @cached_query
    def get_settings(self, request: EmptyRequest) -> SettingsResponse:
        """UC-26 Xem cài đặt."""
        return GetSettingsService().handle(request)

    def save_fixed_targets(self, request: SaveFixedTargetsRequest) -> ActionResponse:
        """UC-15 Sửa mục tiêu cố định."""
        return SaveFixedTargetsService().handle(request)

    def save_thresholds(self, request: SaveThresholdsRequest) -> ActionResponse:
        """UC-16 Sửa ngưỡng ghi chú."""
        return SaveThresholdsService().handle(request)

    def save_note_templates(self, request: SaveNoteTemplatesRequest) -> ActionResponse:
        """UC-17 Quản lý câu ghi chú mẫu."""
        return SaveNoteTemplatesService().handle(request)

    def save_holidays(self, request: SaveHolidaysRequest) -> ActionResponse:
        """UC-18 Quản lý ngày lễ."""
        return SaveHolidaysService().handle(request)

    def save_mail_settings(self, request: MailSettingsDTO) -> ActionResponse:
        """UC-19 Sửa cài đặt mail."""
        return SaveMailSettingsService().handle(request)

    # ---- Screen 6 ----
    @cached_query
    def download_history_template(self, request: EmptyRequest) -> FileDownloadDTO:
        """UC-21 Tải file mẫu lịch sử."""
        return DownloadHistoryTemplateService().handle(request)

    def preview_history(self, request: HistoryFileRequest) -> HistoryPreviewResponse:
        """UC-22 Kiểm tra file lịch sử (chưa lưu)."""
        return PreviewHistoryService().handle(request)

    def commit_history(self, request: HistoryFileRequest) -> HistoryCommitResponse:
        """UC-23 Lưu lịch sử."""
        return CommitHistoryService().handle(request)
