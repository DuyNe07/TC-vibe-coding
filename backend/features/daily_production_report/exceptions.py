"""Errors of feature "Báo cáo sản xuất hằng ngày". Messages are shown to users."""

from backend.core.exceptions import AppError, FileProcessingError


class DailyProductionReportError(AppError):
    code = "DAILY_PRODUCTION_REPORT_ERROR"
    default_message = "Có lỗi trong chức năng Báo cáo sản xuất hằng ngày."


class ApproverRequiredError(AppError):
    code = "APPROVER_REQUIRED"
    default_message = "Chỉ người duyệt báo cáo được làm việc này."


class UnknownUnitError(AppError):
    code = "UNKNOWN_UNIT"
    default_message = "Đơn vị không có trong danh sách."


class NotSewingUnitError(AppError):
    code = "NOT_SEWING_UNIT"
    default_message = "Chỉ đơn vị May dùng file số May."


class ReportFileError(FileProcessingError):
    """File uploaded with the wrong format / template (BR-70..BR-73)."""

    code = "REPORT_FILE_ERROR"
    default_message = "File không đúng mẫu."


class ReportNotAvailableError(AppError):
    code = "REPORT_NOT_AVAILABLE"
    default_message = "Không có báo cáo cho ngày này."
