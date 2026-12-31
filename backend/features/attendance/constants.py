"""Constants of feature "Chấm công" (UPPER_CASE values only, no classes)."""

from datetime import date
from typing import Final

from backend.features.attendance.models.enums import DayStatus, EntryKind, FileKind

FEATURE_KEY: Final = "attendance"

ALLOWED_EXTENSIONS: Final = (".xlsx", ".xls", ".xlsm")
MAX_FILE_MB: Final = 30
MAX_FILES: Final = 30
CHANGES_SHOWN: Final = 500

# Pay cycles (BR-01)
OLD_CYCLE_FIRST_DAY: Final = 16  # until 15/12/2026: from the 16th of the month before to the 15th
OLD_CYCLE_LAST_MONTH: Final = date(2026, 12, 15)  # last day of the last old period
NEW_CYCLE_FROM: Final = date(2027, 1, 1)  # calendar months from here on

# Hours of a full day (BR-03, BR-04)
OFFICE_HOURS: Final = 9.0
LEAVE_HOURS: Final = 8.0
DEFAULT_HOURS: Final = 8.0
HOURS_BY_CODE: Final = {"X_HC": 9.0, "X_BX": 8.5}
HOURS_BY_SHIFT: Final = {"CaHC": 9.0, "SYHC": 9.0, "CAVPM": 9.0, "VLHC": 9.0, "BXKHO": 8.5}
ROTATING_SHIFTS: Final = frozenset({"S_MT", "D_MT", "T7CN*"})  # 12-hour shifts with days off that rotate (BR-06)

NIGHT_CODE: Final = "XN"

ONE_PUNCH_MINUTES: Final = 5  # two punches closer than this are one punch made twice
SMALL_SHORTFALL_MINUTES: Final = 30  # below: "a few minutes", nothing to ask HR for
ACTIVE_GAP_DAYS: Final = 5  # this many blank working days before the first / after the last activity = not working here
LATE_LIMIT_MINUTES: Final = 240  # later than this is a half day, not a late arrival

PUNCH_HEADER: Final = "ma nv"
PUNCH_COLUMNS: Final = {
    "ma nv": "code", "ho ten": "name", "ngay": "day", "ca": "shift", "bp": "dept", "gio vao": "start", "gio ra": "end",
    "gio bam vao": "punch_in", "gio bam ra": "punch_out", "tong gio thuc te": "hours",
}  # fmt: skip
PUNCH_REQUIRED: Final = {"Mã NV": "code", "Ngày": "day", "Giờ bấm vào": "punch_in", "Giờ bấm ra": "punch_out"}
HEADER_SCAN_ROWS: Final = 15

# Totals HR prints at the end of a row of the summary file: normalized header -> field of HrTotals
HR_COLUMNS: Final = {
    "ngay cong quy dinh": "standard_days", "cong huong luong": "paid_days", "ngay phep": "leave_days",
    "cong huong bhxh": "insurance_days", "cong le": "holiday_days",
}  # fmt: skip

# Codes of the summary file: "8,F" = 8 hours of F
ENTRY_CODES: Final[dict[str, tuple[EntryKind, str]]] = {
    "X_HC": (EntryKind.WORK, "Đi làm"),
    "X_BX": (EntryKind.WORK, "Đi làm"),
    "X_SX": (EntryKind.WORK, "Đi làm"),
    "X": (EntryKind.WORK, "Đi làm"),
    "XN": (EntryKind.WORK, "Làm ca đêm"),
    "CT": (EntryKind.WORK, "Công tác"),
    "Cth": (EntryKind.WORK, "Giờ con nhỏ"),
    "CT7": (EntryKind.SATURDAY, "Công sáng thứ 7"),
    "OT15": (EntryKind.OVERTIME, "Tăng ca"),
    "OT15N": (EntryKind.OVERTIME, "Tăng ca đêm"),
    "OT20": (EntryKind.OVERTIME, "Tăng ca ngày nghỉ"),
    "OT20N": (EntryKind.OVERTIME, "Tăng ca đêm ngày nghỉ"),
    "OT30": (EntryKind.OVERTIME, "Tăng ca ngày lễ"),
    "OT30N": (EntryKind.OVERTIME, "Tăng ca đêm ngày lễ"),
    "F": (EntryKind.LEAVE, "Nghỉ phép"),
    "R": (EntryKind.LEAVE, "Việc riêng có lương"),
    "L": (EntryKind.HOLIDAY, "Nghỉ lễ"),
    "Ô": (EntryKind.INSURANCE, "Nghỉ ốm"),
    "CÔ": (EntryKind.INSURANCE, "Con ốm"),
    "HS": (EntryKind.INSURANCE, "Thai sản"),
    "DS": (EntryKind.INSURANCE, "Dưỡng sức"),
    "DSTS": (EntryKind.INSURANCE, "Dưỡng sức sau sinh"),
    "KT": (EntryKind.INSURANCE, "Khám thai"),
    "Ro": (EntryKind.UNPAID, "Nghỉ không lương"),
    "NK": (EntryKind.UNPAID, "Nghỉ không phép"),
}

STATUS_LABELS: Final[dict[DayStatus, str]] = {
    DayStatus.FULL: "Đủ công",
    DayStatus.SLIGHT: "Thiếu giờ",
    DayStatus.SHORT: "Thiếu giờ",
    DayStatus.MISSING_PUNCH: "Thiếu vân tay",
    DayStatus.ABSENT: "Thiếu vân tay",
    DayStatus.LEAVE: "Nghỉ phép",
    DayStatus.ADDED: "HR bổ sung",
    DayStatus.HOLIDAY: "Nghỉ lễ",
    DayStatus.EXTRA: "Làm ngày nghỉ",
    DayStatus.OFF: "Ngày nghỉ",
    DayStatus.INACTIVE: "Không chấm công",
    DayStatus.NO_DATA: "Chưa có dữ liệu",
}
KIND_LABELS: Final[dict[FileKind, str]] = {
    FileKind.PUNCHES: "Chi tiết vào ra",
    FileKind.SUMMARY: "Bảng chấm công HR",
}
WEEKDAYS: Final = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")
TEAM_SEPARATOR: Final = " › "
NO_TEAM: Final = "Chưa rõ nhóm"
ARRIVAL_BIN_MINUTES: Final = 10
ARRIVAL_FROM: Final = 6 * 60 + 30  # the arrival chart: earlier / later arrivals fall into the outer bars
ARRIVAL_TO: Final = 9 * 60
OFFICE_START: Final = "08:00"

# Wrapped 2026 (UC-10, UC-11)
WRAPPED_YEAR: Final = 2026
WRAPPED_VERSION: Final = 2  # raise it when the stored data gets another shape: every Wrapped is then woven again
WRAPPED_WAIT_SECONDS: Final = 600.0  # the others wait while the first person's request works for everybody
WRAPPED_MIN_DAYS: Final = 20  # fewer days than this: the person is left out of the rankings of the others
WRAPPED_MIN_TEAM: Final = 3  # a smaller unit is counted with the unit above it
WRAPPED_GONE_DAYS: Final = 45  # no activity for this long before the newest data: no longer here, not ranked, not named
WRAPPED_EARLY_LIMIT: Final = 240  # a punch further before / after the shift belongs to another shift
WRAPPED_LATE_LIMIT: Final = 480
WRAPPED_CLOSE_SECONDS: Final = 600
WRAPPED_FULL_HOURS: Final = 8.0
WRAPPED_BUDDY_MINUTES: Final = 5
WRAPPED_MILESTONES: Final = (100, 500, 1000, 1500, 2000)  # hours of work since the start of the year
WRAPPED_JOINED_DAYS: Final = 14  # first seen this long after the data starts: joined during the year
WRAPPED_PULSE_LIMIT: Final = 240  # a team spread wider than this works in shifts: no common morning to show
WRAPPED_QUIET_SHARE: Final = 0.6  # a "quiet day" has at most this share of the usual crowd
WRAPPED_TRAIT_DAYS: Final = 3  # a habit seen on fewer days is not a character yet
LEAVE_CODE: Final = "F"
