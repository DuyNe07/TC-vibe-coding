"""Lists of values of the feature (sections 4 and 7 of the business document)."""

from enum import StrEnum


class RoleCode(StrEnum):
    SALES = "SALES"
    TRUONG_TEAM = "TRUONG_TEAM"
    TRUONG_DON_VI = "TRUONG_DON_VI"
    SO = "SO"
    PD = "PD"
    FS1 = "FS1"
    FS2 = "FS2"
    DET = "DET"  # 2026-12-14 team Dệt (BR-188)
    GCN = "GCN"  # 2026-12-22 team Gia công nhuộm (BR-209)
    KIEM_GCN = "KIEM_GCN"  # 2026-12-24 an FS account that makes dyeing job orders too (BR-222), not a team
    NGANH_NHUOM_HCM = "NGANH_NHUOM_HCM"  # 2026-12-02 department review (BR-110)
    NGANH_NHUOM_TCDN = "NGANH_NHUOM_TCDN"
    NGANH_DET_HCM = "NGANH_DET_HCM"  # 2026-12-02 revenue report of the HCM weaving department (BR-119)
    # 2026-12-03 phase 2 - quotes of the TCDN dyeing plant (BR-145)
    TCDN_BAO_GIA_HC = "TCDN_BAO_GIA_HC"
    TCDN_BAO_GIA_QT = "TCDN_BAO_GIA_QT"
    TRUONG_NGANH_TCDN = "TRUONG_NGANH_TCDN"


class Team(StrEnum):
    FS1 = "FS1"
    FS2 = "FS2"
    DET = "DET"  # 2026-12-14 team Dệt (BR-188), shown "Dệt"
    SO = "SO"  # costsheets made by a user with only the SO role (BR-51)


class CustomerTeam(StrEnum):
    FS1 = "FS1"
    FS2 = "FS2"
    CHUNG = "Chung"


class FabricSource(StrEnum):
    PEACE = "Peace"
    WFX = "WFX"
    MANUAL = "Nhập tay"


class YarnDirection(StrEnum):
    WARP = "WARP"
    WEFT = "WEFT"


class YarnKind(StrEnum):
    SINGLE = "Sợi đơn"
    TWISTED = "Sợi se"


class CostsheetStatus(StrEnum):
    NHAP = "Nháp"
    CHO_DUYET = "Chờ duyệt"
    TRA_LAI = "Trả lại"
    DA_DUYET = "Đã duyệt"
    DA_CHOT_DON = "Đã chốt đơn"
    HUY = "Hủy"
    DA_THAY_THE = "Đã thay thế"


class CostsheetAction(StrEnum):
    RECALCULATE = "RECALCULATE"
    SAVE_DRAFT = "SAVE_DRAFT"
    SUBMIT = "SUBMIT"
    APPROVE = "APPROVE"
    RETURN = "RETURN"
    COPY = "COPY"
    NEW_VERSION = "NEW_VERSION"
    SAVE_OC = "SAVE_OC"
    CLOSE_ORDER = "CLOSE_ORDER"
    CANCEL = "CANCEL"
    PRINT_LABEL = "PRINT_LABEL"
    CONFIRM_YARN_PRICES = "CONFIRM_YARN_PRICES"
    EDIT_FABRIC = "EDIT_FABRIC"
    ADD_CUSTOMER = "ADD_CUSTOMER"
    RECALL = "RECALL"  # UC-49 / UC-50 (2026-11-30)


class HistoryAction(StrEnum):
    CREATE = "Tạo"
    SAVE = "Lưu"
    SUBMIT = "Gửi duyệt"
    APPROVE = "Duyệt"
    AUTO_APPROVE = "Duyệt tự động"
    RETURN = "Trả lại"
    NEW_VERSION = "Tạo phiên bản mới"
    CLOSE_ORDER = "Chốt đơn"
    EDIT_OC = "Sửa OC"
    CANCEL = "Hủy"
    COPY = "Sao chép"
    RECALL = "Rút lại"  # UC-49 (2026-11-30)


class DyePlant(StrEnum):
    HCM = "HCM"
    TCDN = "TCDN"


class Market(StrEnum):
    EXPORT = "Xuất Khẩu"
    DOMESTIC = "Nội Địa"


class OrderType(StrEnum):
    TRIAL = "Thí Nghiệm"
    PRODUCTION = "Sản Xuất"
    STOCK = "Dự Trữ"
    OUTSOURCE = "Gia Công"


class SaleForm(StrEnum):
    GREIGE = "Mộc"
    FINISHED = "Vải Thành Phẩm"
    DYED = "Vải Nhuộm"
    WEAVING_JOB = "Gia công dệt"  # BR-89 (2026-11-25): customer gives the yarn
    DYEING_JOB = "Gia công nhuộm"  # BR-90 (2026-11-25): customer gives the greige


# sale forms without dyeing (BR-89: Gia công dệt sells greige like Mộc) / without yarn + weaving (BR-90)
NO_DYEING_FORMS = (SaleForm.GREIGE, SaleForm.WEAVING_JOB)
NO_WEAVING_FORMS = (SaleForm.DYED, SaleForm.DYEING_JOB)
JOB_FORMS = (SaleForm.WEAVING_JOB, SaleForm.DYEING_JOB)
# 4.6.2 rows that must exist (BR-88) and the row a missing job row falls back to (BR-16, 2026-11-25)
REQUIRED_BC_FORMS = (SaleForm.GREIGE, SaleForm.FINISHED, SaleForm.DYED)
BC_FALLBACK = {SaleForm.WEAVING_JOB: SaleForm.GREIGE, SaleForm.DYEING_JOB: SaleForm.DYED}


class Currency(StrEnum):
    USD = "USD"
    VND = "VND"


class PriceType(StrEnum):
    FOB = "FOB"
    CIF = "CIF"
    EXW = "EXW"
    CPT = "CPT"
    CIP = "CIP"
    FCA = "FCA"


class BatchFileStatus(StrEnum):
    """BR-184 (2026-12-10): state of one file of a multi-file costsheet upload (UC-103)."""

    READY = "Sẵn sàng"
    NEED_CUSTOMER = "Cần chọn khách hàng"
    NEED_SHEET = "Cần chọn trang tính giá"
    ERROR = "Lỗi"
    # BR-244 (2026-12-30): uploads that make drafts to adjust
    NEED_HEADER = "Cần chọn thông tin đơn"
    TO_ADJUST = "Cần điều chỉnh"
    REFUSED = "Không tạo được"


class ShrinkageException(StrEnum):
    NONE = "Không"
    STABLE_GREIGE = "Mộc khách đã ổn định"
    PRE_SETTING = "Có pre-setting"


class FiberSystem(StrEnum):
    FILAMENT = "Filament"
    SPUN = "Spun"


class FactorStage(StrEnum):
    TWIST = "Se"
    SIZING = "Mắc Hồ"
    WARPING = "Mắc"
    CONE = "Cone"
    WEAVING = "Dệt"
    CHECKING = "Kiểm"


class CostItem(StrEnum):
    LABOR = "Nhân công"
    DEPRECIATION = "Khấu hao"
    POWER = "Điện"
    MATERIAL = "Vật tư"
    FUEL = "Nhiên liệu"
    CHEMICAL = "Hóa chất"
    OVERHEAD = "CPQL"


class ExtraCostType(StrEnum):
    DYEING = "Nhuộm"
    PARTIAL = "Partial"


class ImportResult(StrEnum):
    NEW = "Mới"
    CHANGED = "Thay đổi"
    UNCHANGED = "Không đổi"
    MISSING_YARN = "Thiếu sợi"
    ERROR = "Lỗi"


class HolidayAction(StrEnum):
    ADD = "ADD"
    DELETE = "DELETE"


class CustomerImportResult(StrEnum):
    ADDED = "Thêm"
    DUPLICATE = "Trùng"


class WarningSection(StrEnum):
    """Screen 2 tab that shows a warning at its top (UI change 2026-11-23)."""

    YARN = "Sợi"
    WEAVING = "Ngành Dệt"
    DYEING = "Nhuộm"
    PRICE = "Giá bán & lợi nhuận"
    FABRIC = "Thông số vải"
    OTHER = "Khác"


class ParamGroup(StrEnum):
    """4.6 (2026-11-25): department of a parameter (sub-tabs of Screen 5 and groups of block G)."""

    YARN = "Sợi"
    WEAVING = "Dệt"
    HCM = "Nhuộm HCM"
    TCDN = "Nhuộm TCDN"
    PRICE = "Giá bán & chung"


class DiscountDepartment(StrEnum):
    """4.6.1 department of a quantity discount row."""

    WEAVING = "Dệt"
    HCM = "Nhuộm HCM"
    TCDN = "Nhuộm TCDN"


class DiscountCondition(StrEnum):
    """4.6.1 order kind / condition of a quantity discount row."""

    MASS = "Đại trà"
    TRIAL = "Thí nghiệm"
    DYEING = "Nhuộm"
    PARTIAL = "Partial"


class QuantityUnit(StrEnum):
    """4.6.1 unit of the quantity of a discount row (fixed by the department)."""

    GREIGE_M = "m mộc"
    FINISHED_KG = "kg TP"
    FINISHED_M = "m TP"


# ---- 2026-12-02 department review ("duyệt giá ngành", 4.27..4.29, BR-110..BR-118) ----------------------------------
class Department(StrEnum):
    HCM = "Nhuộm HCM"
    TCDN = "Nhuộm TCDN"
    WEAVING_HCM = "Dệt HCM"  # BR-125 (2026-12-02)


class ReviewStatus(StrEnum):
    WAITING = "Chờ kiểm"
    APPROVED = "Đã duyệt"
    REJECTED = "Từ chối"


class ReviewDocType(StrEnum):
    COSTSHEET = "Costsheet"
    JOB = "Phiếu gia công"


class ReviewSource(StrEnum):
    LIST = "Danh sách"
    SEARCH = "Tìm OC"
    FILE = "File OC"
    REPORT = "Báo cáo doanh thu"  # UC-105 (2026-12-21)


class RequestKind(StrEnum):
    PRICE_OC = "Tính giá cho OC"
    ENTER_OC = "Nhập OC cho phiếu"


class RequestStatus(StrEnum):
    WAITING = "Chờ Sales"
    DONE = "Sales đã hoàn thiện"
    CLOSED = "Đã đóng"


# ---- 2026-12-02 department revenue report ("báo cáo doanh thu ngành", 4.30, BR-119..BR-124) --------------------
class ReportDepartment(StrEnum):
    HCM = "Nhuộm HCM"
    TCDN = "Nhuộm TCDN"
    WEAVING_HCM = "Dệt HCM"


class ReportStatus(StrEnum):
    DRAFT = "Nháp"
    LOCKED = "Đã chốt"


class ReportType(StrEnum):
    """BR-203 (2026-12-21): one actual report per department x month, many plan versions."""

    ACTUAL = "Thực tế"
    PLAN = "Kế hoạch"


# ---- 2026-12-03 phase 2: quotes of the TCDN dyeing plant (4.32..4.35, BR-132..BR-147) ------------------------------
class QuoteKind(StrEnum):
    COATING = "Coating"
    SANTA = "Santa"
    BONDING = "Bonding"
    FEATURE = "Tính năng đặc biệt"
    DYE = "Thuốc nhuộm đặc biệt"  # BR-147 (sheet Cation&AK)


QUOTE_PREFIXES = {
    QuoteKind.COATING: "CT", QuoteKind.SANTA: "SA", QuoteKind.BONDING: "BD", QuoteKind.FEATURE: "DB", QuoteKind.DYE: "TN",
}  # fmt: skip


class QuoteStatus(StrEnum):
    DRAFT = "Nháp"
    WAITING = "Chờ duyệt"
    APPROVED = "Đã duyệt"
    RETURNED = "Trả lại"
    STOPPED = "Ngưng dùng"


class QuoteSource(StrEnum):
    FILE = "File ban đầu"
    APP = "Lập trên app"
    REQUEST = "Yêu cầu báo giá"


class QuoteRequestKind(StrEnum):
    CHEMICAL = "Hóa chất"
    PROCESS = "Quy trình"


class QuoteRequestStatus(StrEnum):
    NEW = "Mới"
    WORKING = "Đang báo giá"
    WAITING = "Chờ duyệt"
    DONE = "Đã có giá"
    REJECTED = "Từ chối"
    CANCELLED = "Hủy"


OPEN_REQUEST_STATUSES = (QuoteRequestStatus.NEW, QuoteRequestStatus.WORKING, QuoteRequestStatus.WAITING)


class DyeBath(StrEnum):
    """BR-147 dyeing machine of a special-dye recipe line."""

    HIGH_PRESSURE = "Nhuộm Cao áp"
    KUSTER = "Nhuộm Kuster"


class YarnPairStatus(StrEnum):
    """4.43 (2026-12-30, BR-237)."""

    WAITING = "Chờ SO xác nhận"
    ACTIVE = "Đang dùng"
    REJECTED = "Từ chối"
    REMOVED = "Đã bỏ"


class StandardStatus(StrEnum):
    """4.44 (2026-12-30, BR-239, BR-240)."""

    AUTO = "Tự điền"
    LOCKED = "Đã chốt"
    REVIEW = "Cần xem lại"
    OPEN = "Chưa chốt"
    NAMES = "Chờ xác nhận tên sợi"
    MISSING = "Thiếu số"


class AdjustKind(StrEnum):
    """4.45 (2026-12-30, BR-242)."""

    NEW_FABRIC = "Mã vải chưa có"
    FILE_YARN = "Sợi trong file không khớp"
    MISSING_YARN = "File thiếu sợi"
    NO_PRICE = "Chưa có giá sợi"
    NOT_IN_LIST = "Không có trong danh sách"
    BAD_CELL = "Số, ngày sai"


class AdjustAction(StrEnum):
    """BR-243: what the user does with an item of 4.45."""

    USE = "Dùng cho sợi"
    DONE = "Đã xử lý"


class YarnNameAction(StrEnum):
    """UC-116, UC-117."""

    ACCEPT = "Cùng một sợi"
    REJECT = "Khác sợi"
    REMOVE = "Bỏ ghép"
