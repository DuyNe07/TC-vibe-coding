"""2026-12-02 costsheet from the sales Excel file: the tables "So sánh Excel – App" (BR-130) and "Điểm bất thường"
(BR-131), shown on Screen 1 after "Kiểm tra file" and on Screen 2 for a costsheet created from a file."""

from collections.abc import Sequence
from decimal import Decimal

import streamlit as st

from backend.features.woven_costing.dto.costsheet_import_dto import AnomalyDTO, CompareRowDTO
from frontend.core.components import data_table
from frontend.core.formatting import format_number

FLAG = "⚠️ Lệch > 1%"
COMPARE_COLUMNS = {
    "Phần": st.column_config.TextColumn("Phần", pinned=True),
    "Excel": st.column_config.TextColumn("Excel (đ/m)"),
    "App": st.column_config.TextColumn("App (đ/m)"),
    "Chênh lệch": st.column_config.TextColumn("Chênh lệch (App − Excel)"),
    "Chênh lệch %": st.column_config.TextColumn("Chênh lệch %"),
    "Ghi chú": st.column_config.TextColumn("Ghi chú"),
}


def _number(value: Decimal, digits: int) -> str:
    """Fix 2026-12-03: a tiny negative gap that rounds to zero (-0,001) is written "0,00", never "-0,00"."""
    text = format_number(value, digits)
    return text[1:] if text.startswith("-") and not any(c in "123456789" for c in text) else text


def _value(row: CompareRowDTO, value: Decimal | None) -> str:
    """Numbers written like the rest of the app (1.234,56); an empty cell stays empty."""
    if value is None:
        return ""
    if row.is_percent:
        return f"{_number(value * 100, 2)}%"
    return _number(value, 0 if abs(value) >= 1000 else 2)


def compare_table(rows: Sequence[CompareRowDTO], key: str) -> None:
    """4.31a; GP % shown in % (difference in percentage points)."""
    data = [
        {
            "Phần": r.part,
            "Excel": _value(r, r.excel),
            "App": _value(r, r.app),
            "Chênh lệch": _value(r, r.difference),
            "Chênh lệch %": ""
            if r.difference_pct is None
            else f"{_number(r.difference_pct, 2)}{' điểm' if r.is_percent else '%'}",
            "Ghi chú": FLAG if r.flagged else ("Excel không có số" if r.excel is None else ""),
        }  # fmt: skip
        for r in rows
    ]
    data_table(data, column_config=COMPARE_COLUMNS, key=key, empty_message="Không có số để so sánh.")


def anomaly_table(rows: Sequence[AnomalyDTO], key: str) -> None:
    """4.31b."""
    if not rows:
        st.success("Không có điểm bất thường: file khớp với cách app tự xác định.", icon="✅")
        return
    data = [{"Nhóm": a.group, "Nội dung": a.content, "Trong file": a.in_file, "App dùng": a.app_value} for a in rows]
    data_table(data, key=key, empty_message="Không có điểm bất thường.")
