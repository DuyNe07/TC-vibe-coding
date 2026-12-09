"""F-20 (extension 2026-12-08): the sales NGC Excel file -> the cells of sheets ``Input`` (rows 1-25, A..CG) and
``Output`` (rows 10-24, A..Q). No business decision here: DyeingJobImportBusiness reads the cells (BR-165..BR-168)."""

import warnings
from io import BytesIO
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.features.woven_costing.constants import MAX_FILE_MB
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.dyeing_job_import import JobExcelGrid

INPUT, OUTPUT = "Input", "Output"
INPUT_ROWS, INPUT_COLUMNS = 25, 85  # A..CG
OUTPUT_FIRST, OUTPUT_LAST, OUTPUT_COLUMNS = 10, 24, 17  # A..Q
EXTENSIONS = (".xlsx", ".xlsm")


class DyeingJobExcelReaderBuilder(BaseBuilder[JobExcelGrid]):
    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> JobExcelGrid:
        name = self.file.filename
        if not name.lower().endswith(EXTENSIONS):
            raise WovenFileError(f"File {name} không phải file Excel (.xlsx / .xlsm).")
        if len(self.file.content) > MAX_FILE_MB * 1024 * 1024:
            raise WovenFileError(f"File quá lớn (tối đa {MAX_FILE_MB} MB).")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # data validation extensions of the template
                book = load_workbook(BytesIO(self.file.content), read_only=True, data_only=True)
        except Exception as exc:  # noqa: BLE001 - any unreadable file gets the same message
            raise WovenFileError(f"File {name} không đọc được. Hãy kiểm tra đúng file Excel (.xlsx / .xlsm).") from exc
        try:
            if INPUT not in book.sheetnames:
                return JobExcelGrid(file_name=name, has_input=False)
            output = (
                self._cells(book[OUTPUT], OUTPUT_FIRST, OUTPUT_LAST, OUTPUT_COLUMNS)
                if OUTPUT in book.sheetnames
                else {}
            )
            return JobExcelGrid(
                file_name=name, input=self._cells(book[INPUT], 1, INPUT_ROWS, INPUT_COLUMNS), output=output
            )
        finally:
            book.close()

    def _cells(self, sheet: Any, first: int, last: int, columns: int) -> dict[str, Any]:
        cells: dict[str, Any] = {}
        rows = sheet.iter_rows(min_row=first, max_row=last, max_col=columns, values_only=True)
        for row_no, row in enumerate(rows, first):
            for col_no, value in enumerate(row, 1):
                if value is not None and value != "":
                    cells[f"{get_column_letter(col_no)}{row_no}"] = value
        return cells
