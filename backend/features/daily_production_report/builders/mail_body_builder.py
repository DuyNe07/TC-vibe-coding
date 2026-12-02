"""Report sections -> plain-text mail body (5.7, BR-56): greeting, intro, 6 sections, closing, signature.

Tables are written as aligned text columns separated by " | " so they stay readable when pasted into Outlook.
"""

from backend.core.base import BaseBuilder
from backend.features.daily_production_report.dto.report_dto import ReportSectionDTO, ReportTableDTO
from backend.features.daily_production_report.models.mail_settings import MailSettings


def table_lines(table: ReportTableDTO) -> list[str]:
    """One text line per table row, columns padded to the same width."""
    grid = [table.columns, *table.rows]
    widths = [max(len(row[i]) if i < len(row) else 0 for row in grid) for i in range(len(table.columns))]
    lines = [table.title] if table.title else []
    for row in grid:
        cells = [(row[i] if i < len(row) else "").ljust(widths[i]) for i in range(len(widths))]
        lines.append(" | ".join(cells).rstrip())
    return lines


def section_lines(section: ReportSectionDTO) -> list[str]:
    lines = [section.heading]
    for table in section.tables:
        lines += table_lines(table)
    lines += ["*Note:", *section.note.splitlines()]
    return lines


class MailBodyBuilder(BaseBuilder[str]):
    def __init__(self, settings: MailSettings, intro: str, sections: list[ReportSectionDTO]) -> None:
        self.settings = settings
        self.intro = intro
        self.sections = sections

    def build(self) -> str:
        lines = [self.settings.greeting, "", self.intro, ""]
        for section in self.sections:
            lines += [*section_lines(section), ""]
        lines += [self.settings.closing, self.settings.signature]
        return "\n".join(lines)
