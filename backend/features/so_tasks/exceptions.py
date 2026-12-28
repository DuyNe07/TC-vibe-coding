"""Errors of feature "Công việc phòng SO". Messages are shown to users."""

from collections.abc import Sequence
from typing import Any

from backend.core.exceptions import AppError, BusinessRuleViolation, InvalidInputError, NotFoundError


class SoTasksError(AppError):
    code = "SO_TASKS_ERROR"
    default_message = "Có lỗi trong chức năng Công việc phòng SO."


class NotAMemberError(SoTasksError):
    code = "NOT_A_MEMBER"


class TaskNotFoundError(NotFoundError):
    default_message = "Không tìm thấy việc này. Hãy tải lại màn hình."


class ProjectNotFoundError(NotFoundError):
    default_message = "Không tìm thấy dự án này. Hãy tải lại màn hình."


class RecurringNotFoundError(NotFoundError):
    default_message = "Không tìm thấy việc định kỳ này. Hãy tải lại màn hình."


class LinkNotFoundError(NotFoundError):
    default_message = "Không tìm thấy đường dẫn này. Hãy tải lại màn hình."


class StepNotFoundError(NotFoundError):
    default_message = "Không tìm thấy bước này. Hãy tải lại màn hình."


class OvertimeNotFoundError(NotFoundError):
    default_message = "Không tìm thấy ngày tăng ca này. Hãy tải lại màn hình."


class TemplateNotFoundError(NotFoundError):
    default_message = "Không tìm thấy mẫu email này. Hãy tải lại màn hình."


class NothingSelectedError(InvalidInputError):
    default_message = "Hãy chọn ít nhất một việc."


class DateRangeError(InvalidInputError):
    default_message = "Từ ngày phải trước hoặc bằng Đến ngày."


class NothingToExportError(SoTasksError):
    code = "NOTHING_TO_EXPORT"
    default_message = "Không có việc nào để xuất. Hãy đổi bộ lọc."


class ReasonRequiredError(BusinessRuleViolation):
    """BR-13: the page recognises ``code``, asks for the reason and calls the same use case again."""

    code = "REASON_REQUIRED"


class StepsLeftError(BusinessRuleViolation):
    """BR-42: the page recognises ``code``, asks "finish anyway?" and calls the same use case again."""

    code = "STEPS_LEFT"


class TimeClashError(BusinessRuleViolation):
    """BR-47: the page recognises ``code``, shows ``clashes`` with a new time for each and calls the same use case again."""

    code = "TIME_CLASH"

    def __init__(self, violations: Sequence[Any], clashes: Sequence[Any]) -> None:
        super().__init__(violations)
        self.clashes = list(clashes)


class EmailConfirmError(SoTasksError):
    """BR-62: the page recognises ``code``, shows the message, asks "send now?" and calls the same use case again."""

    code = "EMAIL_CONFIRM"


class NoMailboxError(SoTasksError):
    code = "NO_MAILBOX"
    default_message = 'Hãy điền hộp thư của bạn ở "Email của tôi" trước khi gửi.'


class EmailNotSentError(SoTasksError):
    code = "EMAIL_NOT_SENT"
    default_message = (
        "Chưa gửi được email, bước này vẫn là chưa xong. "
        'Hãy kiểm tra "Email của tôi" và địa chỉ người nhận rồi gửi lại.'
    )


class RowErrors(BusinessRuleViolation):
    """Wrong rows of an editable table: one "Dòng <n>: ..." line per row, nothing was saved."""

    code = "ROW_ERRORS"


class MorningMailError(SoTasksError):
    code = "MORNING_MAIL_FAILED"
    default_message = "Không gửi được email nào. Hãy kiểm tra hộp thư của ứng dụng."
