"""F-15 (extension 2026-12-02): the sales Excel costing file -> the cells of its costing sheet (no business decision
here: CostsheetImportBusiness reads the cells, BR-127..BR-129).

Fix 2026-12-03 (user choice 4a): the costing sheet is the sheet whose title (row 1) is "BẢNG TÍNH GIÁ ĐƠN HÀNG VẢI DỆT",
whatever its name; with several such sheets sales choose one (``sheet_name``)."""

import warnings
from io import BytesIO
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from backend.core.base import BaseBuilder, UploadedFileDTO
from backend.features.woven_costing.constants import MAX_FILE_MB
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.costsheet_import import ExcelGrid
from backend.shared.utils import strip_accents

SHEET_NAME = "CostSheet"
SHEET_TITLE = "BANGTINHGIADONHANGVAIDET"  # "BẢNG TÍNH GIÁ ĐƠN HÀNG VẢI DỆT" without accents and spaces
TITLE_ROWS, TITLE_COLUMNS = 2, 16
LAST_ROW = 135
LAST_COLUMN = 30  # A..AD
EXTENSIONS = (".xlsx", ".xlsm")


def is_costing_title(title: str) -> bool:
    return SHEET_TITLE in strip_accents(title).upper().replace(" ", "")


class CostsheetExcelReaderBuilder(BaseBuilder[ExcelGrid]):
    def __init__(self, file: UploadedFileDTO, sheet_name: str = "") -> None:
        self.file = file
        self.sheet_name = sheet_name

    def build(self) -> ExcelGrid:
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
            titles = {ws.title: self._title(ws) for ws in book.worksheets}
            options = [sheet for sheet, title in titles.items() if is_costing_title(title)]
            grid = ExcelGrid(file_name=name, sheet_options=options, titles=titles)
            if self.sheet_name in book.sheetnames:
                chosen = self.sheet_name
            elif len(options) == 1:
                chosen = options[0]
            elif len(options) > 1:
                return grid  # sales choose the sheet (BR-127)
            elif SHEET_NAME in book.sheetnames:
                chosen = SHEET_NAME
            else:
                return grid.model_copy(update={"has_sheet": False})
            cells: dict[str, Any] = {}
            rows = book[chosen].iter_rows(min_row=1, max_row=LAST_ROW, max_col=LAST_COLUMN, values_only=True)
            for row_no, row in enumerate(rows, 1):
                for col_no, value in enumerate(row, 1):
                    if value is not None and value != "":
                        cells[f"{get_column_letter(col_no)}{row_no}"] = value
            return grid.model_copy(update={"sheet_name": chosen, "cells": cells})
        finally:
            book.close()

    def _title(self, sheet: Any) -> str:
        texts = []
        for row in sheet.iter_rows(min_row=1, max_row=TITLE_ROWS, max_col=TITLE_COLUMNS, values_only=True):
            texts += [str(v).strip() for v in row if isinstance(v, str) and v.strip()]
        return " ".join(texts)
