"""Helpers of the entry table of Screen 1 (cells typed like Excel, targets and % recalculated by the backend).

The table is a keyed ``st.data_editor`` whose columns and dtypes never change between reruns, so the edits of the
previous run (``st.session_state[key]["edited_rows"]``) can be read BEFORE the table is drawn and sent to the
read-only preview use case: targets / % / threshold marks follow the typed numbers at once.
"""

import math
from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from typing import Any

import pandas as pd
import streamlit as st

from backend.features.daily_production_report.dto.entry_dto import EntryRowDTO
from frontend.core.formatting import format_number

XM1VL = "SEW_XM1VL"
NEW_LINE_GROUP = "Chuyền mới"
ACTUAL = "Thực tế"
OLD_COL, NEW_COL = "Chuyền cũ", "Chuyền mới"
BREACH = "Vượt ngưỡng"
SIMPLE_PAIRS = ((ACTUAL, "field"),)
XM1VL_PAIRS = ((OLD_COL, "field_old"), (NEW_COL, "field_new"))
Values = dict[str, Decimal | None]


def edit_pairs(unit: str | None) -> tuple[tuple[str, str], ...]:
    """(editable column, hidden column holding the cell name) of the table of ``unit``."""
    return XM1VL_PAIRS if unit == XM1VL else SIMPLE_PAIRS


def to_decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return None


def stored_values(rows: Sequence[EntryRowDTO]) -> Values:
    """Numbers already stored for the cells to fill."""
    return {row.field: row.actual for row in rows if row.editable}


def _number(value: Decimal | None) -> float:
    return float(value) if value is not None else math.nan


def _target(row: EntryRowDTO | None) -> str:
    if row is None or row.target is None:
        return "-"
    return format_number(row.target, row.decimals)


def _percent(row: EntryRowDTO | None) -> str:
    if row is None or row.percent is None:
        return "-"
    return f"{format_number(row.percent, 1)}%"


def _base_field(field: str) -> str:
    return field.removeprefix("old_").removeprefix("new_")


def _base_label(label: str) -> str:
    for suffix in (" chuyền cũ", " chuyền mới"):
        label = label.removesuffix(suffix)
    return label


def grid_frame(unit: str | None, rows: Sequence[EntryRowDTO], values: Mapping[str, Decimal | None]) -> pd.DataFrame:
    """Table of the cells to fill, with fixed columns and dtypes (the editor keeps its edits between reruns)."""
    editable = [row for row in rows if row.editable]
    if unit == XM1VL:
        return _xm1vl_frame(editable, values)
    return pd.DataFrame(
        {
            "field": pd.Series([row.field for row in editable], dtype="object"),
            "Chỉ tiêu": pd.Series([row.label for row in editable], dtype="object"),
            "Đơn vị tính": pd.Series([row.unit for row in editable], dtype="object"),
            ACTUAL: pd.Series([_number(values.get(row.field)) for row in editable], dtype="float64"),
            "Mục tiêu": pd.Series([_target(row) for row in editable], dtype="object"),
            "%": pd.Series([_percent(row) for row in editable], dtype="object"),
            BREACH: pd.Series(["⚠" if row.breach else "" for row in editable], dtype="object"),
        }
    )


def _xm1vl_frame(editable: Sequence[EntryRowDTO], values: Mapping[str, Decimal | None]) -> pd.DataFrame:
    lines: dict[str, dict[str, Any]] = {}
    for row in editable:
        line = lines.setdefault(
            _base_field(row.field),
            {"label": _base_label(row.label), "unit": row.unit, "old": None, "new": None},
        )
        line["new" if row.group == NEW_LINE_GROUP else "old"] = row
    items = list(lines.values())

    def field(item: dict[str, Any], side: str) -> str:
        return item[side].field if item[side] is not None else ""

    def number(item: dict[str, Any], side: str) -> float:
        return _number(values.get(item[side].field)) if item[side] is not None else math.nan

    def breach(item: dict[str, Any]) -> str:
        return "⚠" if any(row is not None and row.breach for row in (item["old"], item["new"])) else ""

    return pd.DataFrame(
        {
            "field_old": pd.Series([field(i, "old") for i in items], dtype="object"),
            "field_new": pd.Series([field(i, "new") for i in items], dtype="object"),
            "Chỉ tiêu": pd.Series([i["label"] for i in items], dtype="object"),
            "Đơn vị tính": pd.Series([i["unit"] for i in items], dtype="object"),
            OLD_COL: pd.Series([number(i, "old") for i in items], dtype="float64"),
            "Mục tiêu cũ": pd.Series([_target(i["old"]) for i in items], dtype="object"),
            "% cũ": pd.Series([_percent(i["old"]) for i in items], dtype="object"),
            NEW_COL: pd.Series([number(i, "new") for i in items], dtype="float64"),
            "Mục tiêu mới": pd.Series([_target(i["new"]) for i in items], dtype="object"),
            "% mới": pd.Series([_percent(i["new"]) for i in items], dtype="object"),
            BREACH: pd.Series([breach(i) for i in items], dtype="object"),
        }
    )


def pending_edits(editor_key: str) -> dict[int, dict[str, Any]]:
    """Cell edits typed in the table during the previous runs (read before the table is drawn again)."""
    editor_state = st.session_state.get(editor_key)
    if not isinstance(editor_state, Mapping):
        return {}
    edited = editor_state.get("edited_rows") or {}
    return {int(index): dict(changes) for index, changes in edited.items()}


def values_with_edits(
    frame: pd.DataFrame, base: Mapping[str, Decimal | None], edits: Mapping[int, Mapping[str, Any]], unit: str | None
) -> Values:
    """Stored / file numbers + the cells typed in the table."""
    values = dict(base)
    for index, changes in edits.items():
        if not 0 <= index < len(frame):
            continue
        for column, field_column in edit_pairs(unit):
            field = frame.iloc[index][field_column]
            if column in changes and field:
                values[field] = to_decimal(changes[column])
    return values


def values_from_records(
    records: Sequence[Mapping[str, Any]], base: Mapping[str, Decimal | None], unit: str | None
) -> Values:
    """Rows returned by the table -> {cell name: number}."""
    values = dict(base)
    for record in records:
        for column, field_column in edit_pairs(unit):
            field = record.get(field_column)
            if field:
                values[field] = to_decimal(record.get(column))
    return values


def grid_columns(unit: str | None) -> tuple[list[str], list[str], dict[str, Any]]:
    """(column_order, disabled columns, column_config) of the table of ``unit``."""
    text = st.column_config.TextColumn
    number = st.column_config.NumberColumn
    if unit == XM1VL:
        order = ["Chỉ tiêu", "Đơn vị tính", OLD_COL, "Mục tiêu cũ", "% cũ", NEW_COL, "Mục tiêu mới", "% mới", BREACH]
        config: dict[str, Any] = {
            "Chỉ tiêu": text("Chỉ tiêu", width="medium", pinned=True),
            OLD_COL: number(OLD_COL, min_value=0, format="localized", help="Điền số của chuyền cũ (và các ô chung)"),
            NEW_COL: number(NEW_COL, min_value=0, format="localized", help="Điền số của chuyền mới"),
            "Mục tiêu cũ": text("Mục tiêu cũ", alignment="right"),
            "% cũ": text("% cũ", alignment="right"),
            "Mục tiêu mới": text("Mục tiêu mới", alignment="right"),
            "% mới": text("% mới", alignment="right"),
            BREACH: text(BREACH, width="small"),
        }
        disabled = ["field_old", "field_new", "Chỉ tiêu", "Đơn vị tính", "Mục tiêu cũ", "% cũ", "Mục tiêu mới", "% mới"]
        return order, [*disabled, BREACH], config
    order = ["Chỉ tiêu", "Đơn vị tính", ACTUAL, "Mục tiêu", "%", BREACH]
    config = {
        "Chỉ tiêu": text("Chỉ tiêu", width="large", pinned=True),
        ACTUAL: number(ACTUAL, min_value=0, format="localized", help="Điền số thực tế của ngày"),
        "Mục tiêu": text("Mục tiêu", alignment="right"),
        "%": text("%", alignment="right"),
        BREACH: text(BREACH, width="small"),
    }
    return order, ["field", "Chỉ tiêu", "Đơn vị tính", "Mục tiêu", "%", BREACH], config


def calculated_rows(rows: Sequence[EntryRowDTO]) -> list[dict[str, str]]:
    """Rows computed by the app (read-only)."""
    return [
        {
            "Chỉ tiêu": row.label,
            "Giá trị": format_number(row.actual, row.decimals) if row.actual is not None else "-",
            "Đơn vị tính": row.unit,
            "Mục tiêu": _target(row),
            "%": _percent(row),
            BREACH: "⚠" if row.breach else "",
        }
        for row in rows
        if not row.editable
    ]
