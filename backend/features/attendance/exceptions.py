"""Errors of feature "Chấm công". Messages are shown to users."""

from backend.core.exceptions import AppError


class AttendanceError(AppError):
    code = "ATTENDANCE_ERROR"
    default_message = "Có lỗi trong ứng dụng Chấm công."


class AttendanceFileError(AttendanceError):
    code = "ATTENDANCE_FILE_ERROR"
    default_message = "Không đọc được file chấm công. Hãy dùng đúng file HR xuất ra."
