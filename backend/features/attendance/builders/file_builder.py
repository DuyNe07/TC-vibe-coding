"""Any file HR sends -> ParsedFile: the content tells which of the two files it is, not the box it was dropped in."""

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.core.exceptions import FileProcessingError
from backend.features.attendance.builders.punch_file_builder import PunchFileBuilder, find_punch_header
from backend.features.attendance.builders.summary_file_builder import SummaryFileBuilder, find_summary_range
from backend.features.attendance.constants import ALLOWED_EXTENSIONS, MAX_FILE_MB
from backend.features.attendance.exceptions import AttendanceFileError
from backend.features.attendance.models.parsed_file import ParsedFile
from backend.shared.file_io import ExcelReader


class AttendanceFileBuilder(BaseBuilder[ParsedFile]):
    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> ParsedFile:
        if self.file.extension not in ALLOWED_EXTENSIONS:
            raise AttendanceFileError(f"File {self.file.filename} không phải file Excel (.xlsx, .xls).")
        if self.file.size_mb > MAX_FILE_MB:
            raise AttendanceFileError(f"File {self.file.filename} lớn hơn {MAX_FILE_MB} MB.")
        try:
            rows = ExcelReader(header_row=None).read(self.file)
        except FileProcessingError as exc:
            raise AttendanceFileError(
                f"Không đọc được file {self.file.filename}. Hãy mở bằng Excel, lưu lại rồi tải lên."
            ) from exc
        header = find_punch_header(rows)
        if header is not None:
            return PunchFileBuilder(self.file.filename, rows, header).build()
        days = find_summary_range(rows)
        if days is not None:
            return SummaryFileBuilder(self.file.filename, rows, *days).build()
        raise AttendanceFileError(
            f"File {self.file.filename} không phải file chi tiết vào ra (IN_OUT) hay bảng chấm công của HR."
        )
