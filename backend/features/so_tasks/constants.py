"""Constants of feature "Công việc phòng SO" (UPPER_CASE values only, no classes)."""

from decimal import Decimal
from typing import Final

from backend.features.so_tasks.models.enums import TaskGroup

FEATURE_KEY: Final = "so_tasks"

APP_AUTHOR: Final = "Ứng dụng"  # who created the recurring tasks (section 4.3)
TEAM_LABEL: Final = "Cả team"  # last row of the summary table

NOT_A_MEMBER: Final = "Bạn chưa có trong danh sách thành viên. Hãy nhờ trưởng team thêm ở màn hình Cài đặt."  # UC-01

GROUP_LABELS: Final = {
    TaskGroup.LATE: "Trễ hạn",
    TaskGroup.TODAY: "Hôm nay",
    TaskGroup.WEEK: "Tuần này",
    TaskGroup.LATER: "Sắp tới",
    TaskGroup.DONE: "Đã xong",
}  # BR-11

# Lengths and limits of section 4
TITLE_MIN: Final = 3
TITLE_MAX: Final = 200
RECURRING_TITLE_MAX: Final = 180
DESCRIPTION_MAX: Final = 2000
WAITING_MAX: Final = 200
NOTE_MAX: Final = 2000
REASON_MIN: Final = 3
REASON_MAX: Final = 500
USERNAME_MAX: Final = 50
FULL_NAME_MAX: Final = 100
EMAIL_MAX: Final = 200
SORT_ORDER_MAX: Final = 999
HOLIDAY_NAME_MAX: Final = 100
LINK_NAME_MAX: Final = 100
LINK_ADDRESS_MAX: Final = 2000
LINKS_PER_TASK: Final = 20
STEP_TITLE_MIN: Final = 2
STEP_TITLE_MAX: Final = 200
STEPS_PER_TASK: Final = 30  # BR-42
HOURS_MAX: Final = Decimal(200)

DONE_WINDOW_DAYS: Final = 30  # BR-11: finished tasks stay listed this long after their deadline
RECURRING_LEAD_DAYS: Final = 15  # BR-19: a monthly task appears this many days before its deadline
WEEKLY_LEAD_DAYS: Final = 6  # BR-38: a weekly one, so that one task a week is on the board
OVERLOAD_HOURS: Final = Decimal(8)  # BR-23
FIRST_STEP_LEAD_DAYS: Final = 7  # BR-49: a monthly task also appears this many days before its first step
QUARTER: Final = 15  # BR-45: minutes between two choices of a start
FREE_PLACE_DAYS: Final = 10  # BR-47: working days searched for a free place
HALF_DAY_MINUTES: Final = 240  # BR-47: shorter work is never put across the lunch break
PROGRESS_WEEKS: Final = 6  # BR-36

# Prepared mails (BR-59, BR-60)
TEMPLATE_NAME_MIN: Final = 3
TEMPLATE_NAME_MAX: Final = 100
MAIL_SUBJECT_MAX: Final = 200
MAIL_TEXT_MAX: Final = 4000
MAIL_PARTS_MAX: Final = 20
MAIL_COLUMNS_MAX: Final = 12
MAIL_ROWS_MAX: Final = 200
MAIL_RECIPIENTS_MAX: Final = 100
