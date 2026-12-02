"""Report -> Excel file ``bao-cao-san-xuat-YYYY-MM-DD.xlsx``, sheet ``Report`` (5.6): subject on row 1, then the
6 sections in the order of the mail (heading, tables, ``*Note:`` and the note)."""

from datetime import date

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.daily_production_report.constants import REPORT_FILE_NAME, REPORT_SHEET
from backend.features.daily_production_report.dto.report_dto import ReportSectionDTO
from backend.shared.file_io import ExcelWriter


class ReportExcelBuilder(BaseBuilder[FileDownloadDTO]):
    def __init__(self, report_date: date, subject: str, sections: list[ReportSectionDTO]) -> None:
        self.report_date = report_date
        self.subject = subject
        self.sections = sections

    def _lines(self) -> list[list[str]]:
        lines: list[list[str]] = []
        for section in self.sections:
            lines.append([section.heading])
            for table in section.tables:
                if table.title:
                    lines.append([table.title])
                lines.append(list(table.columns))
                lines += [list(row) for row in table.rows]
            lines.append(["*Note:"])
            lines += [[line] for line in section.note.splitlines()]
            lines.append([])
        return lines

    def build(self) -> FileDownloadDTO:
        lines = self._lines()
        width = max([1, *(len(line) for line in lines)])
        # ExcelWriter writes the keys as row 1: the subject in column A, blank (distinct) keys elsewhere
        keys = [self.subject, *(" " * index for index in range(1, width))]
        rows = [{key: (line[i] if i < len(line) else None) for i, key in enumerate(keys)} for line in lines]
        content = ExcelWriter().write({REPORT_SHEET: rows})
        return FileDownloadDTO(
            filename=REPORT_FILE_NAME.format(date=self.report_date.isoformat()),
            content=content,
            mime_type=MimeType.XLSX,
        )
