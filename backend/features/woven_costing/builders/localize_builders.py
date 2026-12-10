"""BR-179 an exported Excel file in the language of the person who clicked "Xuất Excel": sheet names and every text
cell (titles, column headers, fixed words, list values) go through ``translate``; numbers, dates and formulas stay as
they are. Texts the dictionary does not know (names, notes typed by the users) stay as they are."""

from collections.abc import Callable
from io import BytesIO

from openpyxl import load_workbook

from backend.core.base import FileDownloadDTO

INVALID_SHEET_CHARS = str.maketrans({c: "-" for c in "[]:*?/\\"})


def localize_workbook(file: FileDownloadDTO, translate: Callable[[str], str]) -> FileDownloadDTO:
    if not file.filename.lower().endswith(".xlsx"):
        return file
    book = load_workbook(BytesIO(file.content))
    used: set[str] = set()
    for sheet in book.worksheets:
        title = translate(sheet.title).translate(INVALID_SHEET_CHARS)[:31] or sheet.title
        if title.lower() in used:
            title = sheet.title
        used.add(title.lower())
        sheet.title = title
        for row in sheet.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value and not cell.value.startswith("="):
                    cell.value = translate(cell.value)
    output = BytesIO()
    book.save(output)
    return file.model_copy(update={"content": output.getvalue()})
