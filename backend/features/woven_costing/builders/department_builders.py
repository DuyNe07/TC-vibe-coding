"""DTOs and the F-12 Excel file of the department review (extension 2026-12-02)."""

from collections.abc import Sequence
from datetime import datetime

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.woven_costing.dto.department_dto import (
    OcUploadDTO,
    PlantProcessDTO,
    ReviewItemDTO,
    SalesRequestDTO,
    UnmatchedOcDTO,
)
from backend.features.woven_costing.models.department_review import (
    DepartmentOcUpload,
    ReviewItem,
    SalesRequest,
    UnmatchedOc,
)
from backend.shared.file_io import ExcelWriter

REVIEW_SHEET = "Kiem nganh"
REQUEST_SHEET = "Yeu cau Sales"


class ReviewItemsBuilder(BaseBuilder[list[ReviewItemDTO]]):
    def __init__(self, items: Sequence[ReviewItem]) -> None:
        self.items = items

    def build(self) -> list[ReviewItemDTO]:
        result = []
        for item in self.items:
            data = item.model_dump(exclude={"plant", "fingerprint", "stage_keys", "feature_keys", "outsourcing_keys"})
            plant = PlantProcessDTO(**item.plant.model_dump()) if item.plant else None
            result.append(ReviewItemDTO(**data, plant=plant))
        return result


class SalesRequestsBuilder(BaseBuilder[list[SalesRequestDTO]]):
    def __init__(self, requests: Sequence[SalesRequest]) -> None:
        self.requests = requests

    def build(self) -> list[SalesRequestDTO]:
        fields = set(SalesRequestDTO.model_fields)
        return [SalesRequestDTO(**{k: v for k, v in r.model_dump().items() if k in fields}) for r in self.requests]


class UnmatchedBuilder(BaseBuilder[list[UnmatchedOcDTO]]):
    def __init__(self, rows: Sequence[UnmatchedOc]) -> None:
        self.rows = rows

    def build(self) -> list[UnmatchedOcDTO]:
        return [UnmatchedOcDTO(**r.model_dump()) for r in self.rows]


class OcUploadsBuilder(BaseBuilder[list[OcUploadDTO]]):
    def __init__(self, uploads: Sequence[DepartmentOcUpload]) -> None:
        self.uploads = uploads

    def build(self) -> list[OcUploadDTO]:
        fields = set(OcUploadDTO.model_fields)
        return [OcUploadDTO(**{k: v for k, v in u.model_dump().items() if k in fields}) for u in self.uploads]


def _naive(value: object) -> object:
    """Fix 2026-12-07: a stored time (world time, UTC) goes into Excel as the local clock, not 7 hours early."""
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone().replace(tzinfo=None)
    return value


class DepartmentExportBuilder(BaseBuilder[FileDownloadDTO]):
    """F-12: the review rows and the requests as shown on Screens 9 / 10."""

    def __init__(self, items: Sequence[ReviewItemDTO], requests: Sequence[SalesRequestDTO], file_name: str) -> None:
        self.items = items
        self.requests = requests
        self.file_name = file_name

    def build(self) -> FileDownloadDTO:
        reviews = [
            {
                "Ngành": i.department.value, "Loại phiếu": i.doc_type.value, "Số phiếu": i.doc_no,
                "Phiên bản / Dòng": i.line_no or i.version, "Số OC": i.oc_no, "Sales": i.sales_name,
                "Khách hàng": i.customer_name, "Mã vải / mã hàng": i.item_code,
                "Số lượng (m)": float(i.order_meters) if i.order_meters is not None else None,
                "Nguyên liệu": i.dye_material, "Cấp màu": i.color_level, "Tỷ trọng màu": i.blend, "Khổ": i.width,
                "Tiêu hao quy trình nhuộm (Sales nhập)": i.process_loss, "Quy trình chuẩn": i.standard_process,
                "Công đoạn ngoài quy trình": ", ".join(i.stages), "Tính năng đặc biệt": ", ".join(i.features),
                "Phẩm nhuộm đặc biệt": i.special_dye, "Hóa chất WR": i.wr_chemical,
                "Chi phí đặc biệt": ", ".join(i.special_costs), "Chi phí phát sinh do ngành báo giá": i.extra_cost,
                "Gia công ngoài": ", ".join(i.outsourcing), "Thông tin Dệt": "\n".join(i.info),
                "Chi phí nhuộm (đ/m)": round(float(i.dye_cost_per_m), 0) if i.dye_cost_per_m is not None else None,
                "Tiêu hao nhuộm (%)": round(float(i.dye_loss_rate) * 100, 2) if i.dye_loss_rate is not None else None,
                "Quy trình thật": i.plant.process if i.plant else "",
                "Nguyên liệu / cấp màu ngành": (f"{i.plant.dye_material} / {i.plant.color_level}".strip(" /")
                                                if i.plant else ""),
                "Chỗ lệch": "; ".join(i.gaps) or i.note, "Ngày gửi duyệt": _naive(i.submitted_at),
                "Trạng thái phiếu": i.doc_status.value, "Trạng thái ngành": i.status.value, "Lý do": i.reason,
                "Người kiểm": i.reviewed_by_name,
            }
            for i in self.items
        ]  # fmt: skip
        requests = [
            {
                "Số yêu cầu": r.request_no, "Loại": r.kind.value, "Số OC": r.oc_no, "Mã hàng": r.item_code,
                "Khách hàng": r.buyer, "Phiếu": f"{r.doc_no} v{r.version}" if r.doc_no else "", "Sales": r.sales_name,
                "Lời nhắn": r.note, "Trạng thái": r.status.value, "Ngày tạo": _naive(r.created_at),
                "Ngày hoàn thiện": _naive(r.done_at), "Phiếu hoàn thiện": r.done_doc_no,
            }
            for r in self.requests
        ]  # fmt: skip
        content = ExcelWriter().write({REVIEW_SHEET: reviews or [dict.fromkeys(REVIEW_COLUMNS)],
                                       REQUEST_SHEET: requests or [dict.fromkeys(REQUEST_COLUMNS)]})  # fmt: skip
        return FileDownloadDTO(filename=self.file_name, content=content, mime_type=MimeType.XLSX)


class OcTemplateBuilder(BaseBuilder[FileDownloadDTO]):
    """F-11 sample file (2026-12-02): sheet "OC" with 3 example rows (full / without colour / OC only) + "Hướng dẫn"."""

    def build(self) -> FileDownloadDTO:
        rows = [
            {"OC": "KDV20-SX-LO-1225-6999.1", "Mã hàng": "EF33290225", "Nguyên liệu": "Poly", "Cấp màu": "Dark",
             "Quy trình": "Pretreatment - CPB - Ageing - Suse - Soaping - Scutchar - Pre-Setting - High Pressure "
                          "Dyeing - Scutchar 2 - Tenter - Inspection, Packing",
             "Ngày": "01/12/2026", "Buyer": "HATENKO"},
            {"OC": "KDV20-GC-EX-0926-8643", "Mã hàng": "DVDP-SAFM001-PA", "Nguyên liệu": "Poly", "Cấp màu": "",
             "Quy trình": "Pretreatment - Coating - Cire - Inspection, Packing", "Ngày": "01/12/2026",
             "Buyer": "S.ONE TEXTILE"},
            {"OC": "KDV10-SX-LO-0726-6564.1", "Mã hàng": "", "Nguyên liệu": "", "Cấp màu": "", "Quy trình": "",
             "Ngày": "", "Buyer": ""},
        ]  # fmt: skip
        guide = [
            {"Cột": "OC", "Bắt buộc": "Có", "Ghi chú": "Số OC đúng như trên costsheet / phiếu gia công (kể cả đuôi .1). "
                                                       "Dòng không có OC bị bỏ qua. Xoá 3 dòng ví dụ trước khi dùng."},
            {"Cột": "Mã hàng", "Bắt buộc": "Không",
             "Ghi chú": "Có cả Mã hàng và Quy trình thì dòng dùng luôn cho Process reference (TCDN)."},
            {"Cột": "Nguyên liệu", "Bắt buộc": "Không", "Ghi chú": "Để trống thì app không so nguyên liệu."},
            {"Cột": "Cấp màu", "Bắt buộc": "Không", "Ghi chú": "Để trống thì app không so cấp màu. Middle = Medium."},
            {"Cột": "Quy trình", "Bắt buộc": "Không",
             "Ghi chú": "Chuỗi công đoạn tiếng Anh ngăn cách bằng ' - ' như file quy trình ngành. Để trống thì không "
                        "so công đoạn."},
            {"Cột": "Ngày", "Bắt buộc": "Không", "Ghi chú": "Ngày của quy trình."},
            {"Cột": "Buyer", "Bắt buộc": "Không", "Ghi chú": "Khách hàng: dùng để gợi ý Sales khi OC chưa có phiếu."},
            {"Cột": "", "Bắt buộc": "",
             "Ghi chú": "App chỉ đọc sheet đầu tiên (OC); tối đa 2.000 dòng; tên cột không phân biệt dấu / hoa thường."},
        ]  # fmt: skip
        content = ExcelWriter().write({"OC": rows, "Hướng dẫn": guide})
        return FileDownloadDTO(filename="mau-file-oc-nganh.xlsx", content=content, mime_type=MimeType.XLSX)


REVIEW_COLUMNS = (
    "Ngành", "Loại phiếu", "Số phiếu", "Phiên bản / Dòng", "Số OC", "Sales", "Khách hàng", "Mã vải / mã hàng",
    "Số lượng (m)", "Nguyên liệu", "Cấp màu", "Tỷ trọng màu", "Khổ", "Tiêu hao quy trình nhuộm (Sales nhập)",
    "Quy trình chuẩn", "Công đoạn ngoài quy trình", "Tính năng đặc biệt", "Phẩm nhuộm đặc biệt", "Hóa chất WR",
    "Chi phí đặc biệt", "Chi phí phát sinh do ngành báo giá", "Gia công ngoài", "Thông tin Dệt", "Chi phí nhuộm (đ/m)",
    "Tiêu hao nhuộm (%)", "Quy trình thật", "Nguyên liệu / cấp màu ngành", "Chỗ lệch", "Ngày gửi duyệt",
    "Trạng thái phiếu", "Trạng thái ngành", "Lý do", "Người kiểm",
)  # fmt: skip
REQUEST_COLUMNS = (
    "Số yêu cầu", "Loại", "Số OC", "Mã hàng", "Khách hàng", "Phiếu", "Sales", "Lời nhắn", "Trạng thái", "Ngày tạo",
    "Ngày hoàn thiện", "Phiếu hoàn thiện",
)  # fmt: skip
