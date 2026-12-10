"""UC-103, UC-104, F-21 (extension 2026-12-10): several costsheet files F-15 in one upload."""

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.woven_costing.dto.costsheet_import_dto import (
    CostsheetBatchResultDTO,
    CostsheetBatchRowDTO,
    CostsheetImportResponse,
)
from backend.features.woven_costing.models.enums import BatchFileStatus, PriceType
from backend.shared.file_io import ExcelWriter

RESULT_SHEET = "Ket qua"
RESULT_COLUMNS = (
    "STT", "Tên file", "Mã vải", "Khách hàng", "Nhà máy", "Loại giá", "Kết quả", "Số costsheet", "Lý do",
)  # fmt: skip
CREATED, NOT_CREATED = "Đã tạo", "Không tạo"


class FailedFileResponseBuilder(BaseBuilder[CostsheetImportResponse]):
    """UC-103: a file the app cannot even open as a costing file (BR-127) still gets its row."""

    def __init__(self, file_name: str, error: str, price_type: PriceType) -> None:
        self.file_name = file_name
        self.error = error
        self.price_type = price_type

    def build(self) -> CostsheetImportResponse:
        return CostsheetImportResponse(
            file_name=self.file_name, errors=[self.error], price_type=self.price_type,
            message="File có 1 lỗi, chưa tạo được phiếu. Sửa file rồi tải lại.",
        )  # fmt: skip


class BatchRowBuilder(BaseBuilder[CostsheetBatchRowDTO]):
    """BR-184 / BR-186: one row of the UC-103 table."""

    def __init__(self, row_no: int, result: CostsheetImportResponse, status: BatchFileStatus, error_text: str,
                 note: str, ticked: bool) -> None:  # fmt: skip
        self.row_no = row_no
        self.result = result
        self.status = status
        self.error_text = error_text
        self.note = note
        self.ticked = ticked

    def build(self) -> CostsheetBatchRowDTO:
        return CostsheetBatchRowDTO(row_no=self.row_no, status=self.status, error_text=self.error_text,
                                    note=self.note, ticked=self.ticked, result=self.result)  # fmt: skip


class BatchExportBuilder(BaseBuilder[FileDownloadDTO]):
    """F-21: one line per file of the upload."""

    def __init__(self, rows: list[CostsheetBatchResultDTO], file_name: str) -> None:
        self.rows = rows
        self.file_name = file_name

    def build(self) -> FileDownloadDTO:
        data = [
            {
                "STT": r.row_no,
                "Tên file": r.file_name,
                "Mã vải": r.tcfno,
                "Khách hàng": r.customer_name,
                "Nhà máy": r.template.value if r.template else "",
                "Loại giá": r.price_type.value if r.price_type else "",
                "Kết quả": CREATED if r.created else NOT_CREATED,
                "Số costsheet": r.costsheet_no,
                "Lý do": r.reason,
            }
            for r in self.rows
        ] or [dict.fromkeys(RESULT_COLUMNS)]
        return FileDownloadDTO(filename=self.file_name, content=ExcelWriter().write({RESULT_SHEET: data}),
                               mime_type=MimeType.XLSX)  # fmt: skip
