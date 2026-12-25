"""Lists of values of the business document (values = the Vietnamese labels)."""

from enum import StrEnum


class RoleCode(StrEnum):
    QUAN_LY = "QUAN_LY"


class TaskCategory(StrEnum):
    AD_HOC = "Phát sinh"
    RECURRING = "Định kỳ"
    PROJECT = "Dự án"


class TaskStatus(StrEnum):
    TODO = "Chưa làm"
    DOING = "Đang làm"
    WAITING = "Chờ người khác"
    DONE = "Hoàn thành"
    CANCELLED = "Hủy"


class Priority(StrEnum):
    HIGH = "Cao"
    MEDIUM = "Trung bình"
    LOW = "Thấp"


class RepeatKind(StrEnum):
    MONTHLY = "Hằng tháng"
    WORKING_DAY = "Ngày làm việc trong tháng"  # BR-44, see RecurringTask.kind
    WEEKLY = "Hằng tuần"


class Weekday(StrEnum):
    """The working days, Monday first (BR-38)."""

    MONDAY = "Thứ 2"
    TUESDAY = "Thứ 3"
    WEDNESDAY = "Thứ 4"
    THURSDAY = "Thứ 5"
    FRIDAY = "Thứ 6"


class ProjectStatus(StrEnum):
    ACTIVE = "Đang làm"
    DONE = "Hoàn thành"
    CANCELLED = "Hủy"


class DateKind(StrEnum):
    PLANNED = "Ngày kế hoạch"
    DUE = "Deadline"


class MoveMode(StrEnum):
    NEXT_DAY = "Lùi 1 ngày"
    PREVIOUS_DAY = "Sớm 1 ngày"
    NEXT_WEEK = "Sang tuần sau"
    PICK_DATE = "Dời"  # one chosen date for every ticked task
    EACH = "Sửa ngày trong bảng"  # its own new date for each task


class TaskGroup(StrEnum):
    """Groups of "Việc của tôi" (BR-11), in display order."""

    LATE = "LATE"
    TODAY = "TODAY"
    WEEK = "WEEK"
    LATER = "LATER"
    DONE = "DONE"
