"""The 6 parts of the daily report, laid out like the mail (Screen 3 and Screen 4)."""

from collections.abc import Callable, Sequence

import streamlit as st

from backend.features.daily_production_report.dto.report_dto import (
    DailyReportResponse,
    ReportSectionDTO,
    ReportTableDTO,
)
from frontend.core.components import data_table, panel


def _unique_columns(columns: Sequence[str]) -> list[str]:
    """Empty or repeated headers get trailing spaces so every column is kept."""
    seen: set[str] = set()
    result = []
    for column in columns:
        name = column or " "
        while name in seen:
            name += " "
        seen.add(name)
        result.append(name)
    return result


def table_rows(table: ReportTableDTO) -> list[dict[str, str]]:
    columns = _unique_columns(table.columns)
    return [dict(zip(columns, row, strict=False)) for row in table.rows]


def read_only_note(section: ReportSectionDTO) -> None:
    if section.note:
        st.markdown("*Note:*")
        st.text(section.note)


def render_report_sections(
    report: DailyReportResponse,
    *,
    key_prefix: str,
    note_box: Callable[[ReportSectionDTO], None] | None = None,
) -> None:
    """Every part: heading, its tables (read-only), then its note (``note_box`` draws an editable one)."""
    for section in report.sections:
        with panel(section.heading, icon="📑"):
            for index, table in enumerate(section.tables):
                if table.title:
                    title = table.title.replace("*", "\\*")
                    st.markdown(f"**{title}**")
                data_table(table_rows(table), key=f"{key_prefix}.{section.number}.{index}", empty_message="No data")
            if note_box is None:
                read_only_note(section)
            else:
                note_box(section)
