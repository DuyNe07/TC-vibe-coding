"""Roles of the app (BR-51), labels shown on /admin, and the roles allowed per use case."""

from typing import Final

from backend.features.woven_costing.models.enums import RoleCode

ROLE_LABELS: Final = {
    RoleCode.SALES: "Sales",
    RoleCode.TRUONG_TEAM: "Trưởng team",
    RoleCode.TRUONG_DON_VI: "Trưởng đơn vị",
    RoleCode.SO: "Phòng SO",
    RoleCode.PD: "PD",
    RoleCode.FS1: "Team FS1",
    RoleCode.FS2: "Team FS2",
    RoleCode.DET: "Team Dệt",  # 2026-12-14 (BR-188)
    RoleCode.GCN: "Team Gia công nhuộm",  # 2026-12-22 (BR-209)
    RoleCode.KIEM_GCN: "Kiêm gia công nhuộm",  # 2026-12-24 (BR-222)
    RoleCode.NGANH_NHUOM_HCM: "Ngành Nhuộm HCM",
    RoleCode.NGANH_NHUOM_TCDN: "Ngành Nhuộm TCDN",
    RoleCode.NGANH_DET_HCM: "Ngành Dệt HCM",
    RoleCode.TCDN_BAO_GIA_HC: "TCDN - người báo giá hóa chất",
    RoleCode.TCDN_BAO_GIA_QT: "TCDN - người báo giá quy trình",
    RoleCode.TRUONG_NGANH_TCDN: "Trưởng ngành TCDN",
}
# BR-51, BR-188, BR-209 (2026-12-22: + team Gia công nhuộm)
TEAM_ROLES: Final = (RoleCode.FS1.value, RoleCode.FS2.value, RoleCode.DET.value, RoleCode.GCN.value)
_S, _T, _D, _SO, _PD = (
    RoleCode.SALES.value, RoleCode.TRUONG_TEAM.value, RoleCode.TRUONG_DON_VI.value, RoleCode.SO.value, RoleCode.PD.value,
)  # fmt: skip
_HCM, _TCDN = RoleCode.NGANH_NHUOM_HCM.value, RoleCode.NGANH_NHUOM_TCDN.value
# 2026-12-02 department review (BR-110): the two dyeing departments, SO does their work too
DEPARTMENT_ROLES: Final = (_HCM, _TCDN)
REVIEWERS: Final = (_HCM, _TCDN, RoleCode.NGANH_DET_HCM.value, _SO)  # BR-125: + weaving department
REPORTERS: Final = (_HCM, _TCDN, RoleCode.NGANH_DET_HCM.value, _SO)  # BR-119 revenue report
# 2026-12-03 phase 2 (BR-145): quotes of the TCDN dyeing plant
_HC, _QT, _HEAD = RoleCode.TCDN_BAO_GIA_HC.value, RoleCode.TCDN_BAO_GIA_QT.value, RoleCode.TRUONG_NGANH_TCDN.value
QUOTE_STAFF: Final = (_HC, _QT, _HEAD, _SO)  # see quotes in every status, the chemical price list
QUOTE_READERS: Final = (*QUOTE_STAFF, _S, _T, _D)  # Sales: approved quotes only
# BR-51 / BR-85: SO creates and works on costsheets like sales (mostly to try the app)
CREATORS: Final = (_S, _T, _SO)
SO_TEAM: Final = RoleCode.SO.value  # team of a costsheet made by a user with only the SO role (BR-51)
# Section 6 actors: use case -> roles allowed (checked by AccessBusiness; system code and tests pass).
USE_CASE_ROLES: Final = {
    "UC-01": (_SO,),
    "UC-02": (_SO,),
    "UC-03": (_SO, _PD),
    "UC-05": (_SO,),
    "UC-07": (_SO,),
    "UC-09": (_SO,),
    "UC-10": (_SO,),
    "UC-11": (_SO,),
    "UC-12": (_SO,),
    "UC-13": (_SO,),
    "UC-14": CREATORS,
    "UC-15": CREATORS,
    "UC-16": CREATORS,
    "UC-17": CREATORS,
    "UC-18": (_S, _T, _SO),
    "UC-19": CREATORS,
    "UC-20": CREATORS,
    "UC-21": (_T, _D, _SO),
    "UC-22": (_T, _D, _SO),
    "UC-23": CREATORS,
    "UC-24": CREATORS,
    "UC-25": CREATORS,
    "UC-26": (_S, _T, _D, _SO, _PD),
    "UC-36": (_SO,),
    # 2026-11-25 dyeing job order (Screen 8): approve / return reuse UC-21 / UC-22
    "UC-40": CREATORS,
    "UC-41": CREATORS,
    "UC-42": CREATORS,
    "UC-43": CREATORS,
    "UC-45": CREATORS,
    "UC-37": (_SO,),
    # 2026-11-30 recall a costsheet / dyeing job order waiting for approval (owner or SO, BR-104)
    "UC-49": CREATORS,
    "UC-50": CREATORS,
    # 2026-11-30 dyeing process reference of the plant (file by SO; later the TCDN dyeing plant)
    "UC-52": (_SO, _TCDN),  # 2026-12-02: the TCDN dyeing department uploads too
    "UC-53": (_SO, _TCDN),
    "UC-55": CREATORS,
    # 2026-12-02 department review (Screens 9, 10)
    "UC-56": REVIEWERS,
    "UC-57": REVIEWERS,
    "UC-58": REVIEWERS,
    "UC-59": REVIEWERS,
    "UC-60": REVIEWERS,
    "UC-61": REVIEWERS,
    "UC-62": REVIEWERS,
    "UC-63": REVIEWERS,
    "UC-64": REVIEWERS,
    # 2026-12-02 revenue report (Screen 11)
    "UC-65": REPORTERS,
    "UC-66": REPORTERS,
    "UC-67": REPORTERS,
    "UC-68": REPORTERS,
    # 2026-12-02 costsheet from the sales Excel file (BR-127..BR-131): like UC-15
    "UC-69": CREATORS,
    "UC-70": CREATORS,
    # 2026-12-03 phase 2 (BR-145)
    "UC-72": (_SO,),
    "UC-73": (_SO,),
    "UC-74": QUOTE_READERS,
    "UC-75": (_HC, _SO),
    "UC-76": (_HC, _SO),
    "UC-77": (_HC, _QT, _SO),
    "UC-78": (_HEAD, _SO),
    "UC-79": (_HC, _QT, _SO),
    "UC-80": QUOTE_READERS,
    "UC-81": (_HC, _SO),
    "UC-82": (_QT, _SO),
    "UC-83": (_QT, _SO),
    "UC-84": QUOTE_READERS,
    "UC-85": CREATORS,
    "UC-86": CREATORS,
    "UC-87": CREATORS,
    "UC-88": (_HC, _QT, _HEAD, _SO),
    "UC-89": (_S, _T, _D, _SO),
    # 2026-12-03 e-mail (BR-158): every role of the app may set its own address; the rows each one sees are filtered
    "UC-90": (_SO,),
    "UC-91": tuple(r.value for r in RoleCode),
    "UC-94": tuple(r.value for r in RoleCode),  # + the check of the file itself (F-18: UC-81, F-09: see the order)
    "UC-95": tuple(r.value for r in RoleCode),
    "UC-96": tuple(r.value for r in RoleCode),
    # 2026-12-08 dyeing job order from the NGC Excel file (BR-165..BR-168): like UC-40
    "UC-97": CREATORS,
    "UC-98": CREATORS,
    "UC-103": CREATORS,  # 2026-12-10 several costsheet files in one upload
    "UC-104": CREATORS,
    "UC-101": REPORTERS,  # 2026-12-09 Tính lại báo cáo (BR-173)
    "UC-105": REVIEWERS,  # 2026-12-21 duyệt / từ chối trên báo cáo doanh thu (BR-197)
    "UC-106": (_SO,),  # 2026-12-21 tỷ giá báo cáo ngành theo năm (BR-200)
    "UC-107": REPORTERS,  # 2026-12-21 lưu báo cáo kế hoạch (BR-203)
    "UC-111": (_SO,),  # 2026-12-25 hệ số theo khách hàng (BR-224, BR-225)
    "UC-112": (_SO,),  # 2026-12-28 người nhận báo cáo doanh thu theo ngành (BR-226, BR-228)
    "UC-114": CREATORS,  # 2026-12-30 đổi nguồn thông số vải (BR-232)
    "UC-115": CREATORS,  # 2026-12-30 (b) tên sợi: Sales gửi, SO ghép (BR-237)
    "UC-116": (_SO,),
    "UC-118": (_SO, _PD),  # 2026-12-30 (c) chốt nguồn chuẩn (BR-240)
    "UC-119": CREATORS,  # mục cần điều chỉnh (BR-243)
    "UC-113": REPORTERS,  # 2026-12-28 kiểm tra người nhận trước khi gửi (BR-227)
    "UC-108": REPORTERS,  # 2026-12-21 so sánh 2 bản báo cáo (BR-204)
}
USE_CASE_NAMES: Final = {
    "UC-01": "Kiểm tra dữ liệu vải",
    "UC-02": "Lưu dữ liệu vải",
    "UC-03": "Nhập nhanh / sửa mã vải",
    "UC-05": "Cập nhật tỷ giá",
    "UC-07": "Lưu bộ định mức",
    "UC-09": "Lưu bộ tham số",
    "UC-10": "Hệ số theo mã hàng",
    "UC-11": "Ngày lễ",
    "UC-12": "Tải danh sách khách hàng",
    "UC-13": "Sửa khách hàng",
    "UC-14": "Sửa thông số vải",
    "UC-15": "Tạo costsheet",
    "UC-16": "Tính lại costsheet",
    "UC-17": "Lưu nháp",
    "UC-18": "Thêm khách hàng",
    "UC-19": "Sao chép costsheet",
    "UC-20": "Gửi duyệt",
    "UC-21": "Duyệt",
    "UC-22": "Trả lại",
    "UC-23": "Tạo phiên bản mới",
    "UC-24": "Lưu OC / Chốt đơn",
    "UC-25": "Hủy costsheet",
    "UC-26": "In nhãn",
    "UC-36": "Xem trước danh sách khách hàng",
    "UC-37": "Kiểm tra bộ định mức",
    "UC-40": "Tạo phiếu gia công",
    "UC-41": "Tính phiếu gia công",
    "UC-42": "Lưu phiếu gia công",
    "UC-43": "Gửi duyệt phiếu gia công",
    "UC-45": "Sao chép phiếu gia công",
    "UC-49": "Rút lại costsheet",
    "UC-50": "Rút lại phiếu gia công",
    "UC-52": "Kiểm tra file quy trình ngành",
    "UC-53": "Lưu file quy trình ngành",
    "UC-55": "Lấy công đoạn từ Process reference",
    "UC-56": "Danh sách chờ ngành kiểm",
    "UC-57": "Ngành duyệt",
    "UC-58": "Ngành từ chối",
    "UC-59": "Tìm phiếu theo Số OC",
    "UC-60": "Gửi yêu cầu Sales",
    "UC-61": "Kiểm tra file OC ngành",
    "UC-62": "Lưu file OC ngành",
    "UC-63": "Duyệt hàng loạt từ file OC",
    "UC-64": "Danh sách yêu cầu Sales",
    "UC-65": "Tính báo cáo doanh thu ngành",
    "UC-66": "Xem báo cáo doanh thu ngành",
    "UC-67": "Chốt tháng báo cáo doanh thu",
    "UC-68": "Xuất Excel báo cáo doanh thu",
    "UC-69": "Kiểm tra file costsheet Excel",
    "UC-70": "Tạo costsheet nháp từ file Excel",
    "UC-72": "Kiểm tra file đơn giá hóa chất",
    "UC-73": "Lưu bảng đơn giá hóa chất",
    "UC-74": "Xem bảng đơn giá hóa chất",
    "UC-75": "Tải báo giá hóa chất từ file",
    "UC-76": "Lập / sửa báo giá hóa chất",
    "UC-77": "Gửi duyệt báo giá",
    "UC-78": "Duyệt / trả lại / ngưng dùng báo giá",
    "UC-79": "Tính lại theo giá hóa chất mới",
    "UC-80": "Xem báo giá hóa chất",
    "UC-81": "Báo giá cho Sales",
    "UC-82": "Lập / sửa báo giá từng mặt hàng",
    "UC-83": "Tính báo giá từng mặt hàng",
    "UC-84": "Xem báo giá từng mặt hàng",
    "UC-85": "Chọn giá hóa chất",
    "UC-86": "Chọn báo giá từng mặt hàng",
    "UC-87": "Gửi yêu cầu báo giá",
    "UC-88": "Trả lời yêu cầu báo giá",
    "UC-89": "Theo dõi yêu cầu báo giá",
    "UC-90": "Email người nhận",
    "UC-91": "Email của tôi",
    "UC-94": "Gửi email",
    "UC-95": "Lịch sử email",
    "UC-96": "Gửi lại email",
    "UC-97": "Kiểm tra file phiếu gia công nhuộm",
    "UC-98": "Tạo phiếu gia công nhuộm từ file",
    "UC-103": "Kiểm tra nhiều file costsheet",
    "UC-104": "Tạo các costsheet nháp từ nhiều file",
    "UC-101": "Tính lại báo cáo doanh thu",
    "UC-105": "Duyệt / từ chối trên báo cáo doanh thu",
    "UC-106": "Nhập tỷ giá báo cáo ngành theo năm",
    "UC-107": "Lưu báo cáo kế hoạch",
    "UC-111": "Hệ số theo khách hàng",
    "UC-112": "Người nhận báo cáo doanh thu",
    "UC-113": "Kiểm tra người nhận báo cáo doanh thu",
    "UC-114": "Đổi nguồn thông số vải trên phiếu",
    "UC-115": "Gửi SO xác nhận tên sợi",
    "UC-116": "Ghép hoặc bỏ tên sợi",
    "UC-118": "Chốt nguồn chuẩn của mã vải",
    "UC-119": "Xử lý mục cần điều chỉnh",
    "UC-108": "So sánh 2 bản báo cáo doanh thu",
}
