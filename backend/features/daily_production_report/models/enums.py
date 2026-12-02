"""Lists of values of the feature (section 3 and 4 of docs/business/daily_production_report.md)."""

from enum import StrEnum


class UnitCode(StrEnum):
    KNIT_HCM = "KNIT_HCM"
    KNIT_DN = "KNIT_DN"
    WEAVING = "WEAVING"
    DYE_HCM = "DYE_HCM"
    SEW_XM2 = "SEW_XM2"
    SEW_XM3 = "SEW_XM3"
    SEW_XM5 = "SEW_XM5"
    SEW_XM1VL = "SEW_XM1VL"
    SPIN_1 = "SPIN_1"
    SPIN_4 = "SPIN_4"
    DYE_DN = "DYE_DN"


class EntryStatus(StrEnum):
    NOT_SUBMITTED = "Chưa gửi"
    SUBMITTED = "Đã gửi"
    NO_PRODUCTION = "Không sản xuất"
    RETURNED = "Trả lại"


class DisplayStatus(StrEnum):
    """BR-19: status shown on Screen 2."""

    SUBMITTED = "Đã gửi"
    LATE = "Gửi trễ"
    NO_PRODUCTION = "Không sản xuất"
    RETURNED = "Trả lại"
    NOT_SUBMITTED = "Chưa gửi"
    OVERDUE = "Quá hạn"


class EntrySource(StrEnum):
    SCREEN = "Màn hình"
    SEWING_FILE = "File May"
    HISTORY = "Lịch sử"


class ReportStatus(StrEnum):
    RECEIVING = "Đang nhận số"
    APPROVED = "Đã duyệt"
    HISTORY = "Lịch sử"


class ActionType(StrEnum):
    SUBMIT = "Gửi số"
    EDIT = "Sửa số"
    NO_PRODUCTION = "Không sản xuất"
    RETURN = "Trả lại"
    EDIT_NOTE = "Sửa ghi chú báo cáo"
    APPROVE = "Duyệt"
    REOPEN = "Mở lại"
    HISTORY = "Đưa lịch sử"


class Comparison(StrEnum):
    BELOW = "dưới"
    ABOVE = "trên"
    MORE_THAN = "nhiều hơn"


class HistoryFileKind(StrEnum):
    TEMPLATE = "File mẫu lịch sử"
    KNITTING = "File cũ Dệt kim HCM"
    DYEING = "File cũ Nhuộm HCM"
    SPINNING = "File cũ Sợi"


class HistoryResult(StrEnum):
    NEW = "Thêm mới"
    OVERWRITE = "Ghi đè"
    SKIP = "Bỏ qua"
