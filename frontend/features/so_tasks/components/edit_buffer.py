"""Tables where rows can be added (plan, members, holidays): typing survives a rerun, saving never overwrites others.

Streamlit forgets everything typed in such a table as soon as its data or its lists of choices change, for example when
a colleague saves meanwhile. So while there are unsaved edits the table keeps receiving the rows it started with, and at
save time every untouched cell takes the value stored now.
"""

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import streamlit as st

from backend.core.exceptions import StaleDataError
from frontend.core.base_page import BasePage
from frontend.core.components import editable_table

Row = dict[str, Any]
ID = "id"  # hidden column; None = a row typed by the user
LINE = "Dòng"


@dataclass(frozen=True)
class EditTable:
    """The table of one run: ``given`` = the rows it started with, ``now`` = the rows stored now, ``shown`` = on screen."""

    given: list[Row]
    now: list[Row]
    shown: list[Row]
    dirty: bool


def is_dirty(key: str) -> bool:
    """True while the table with this widget key has edits that were not saved."""
    state = st.session_state.get(key)
    return bool(state) and any(state.get(part) for part in ("edited_rows", "added_rows", "deleted_rows"))


def numbered(rows: Sequence[Row]) -> list[Row]:
    return [{ID: row[ID], LINE: number, **row} for number, row in enumerate(rows, start=1)]


def edit_table(
    page: BasePage,
    name: str,
    rows: list[Row],
    *,
    key: str,
    columns: Sequence[str],
    column_config: Mapping[str, Any],
    dates: Sequence[str] = (),
    disabled: Sequence[str] = (),
) -> EditTable:
    """``columns`` = the visible ones; ``rows`` = the rows stored now, with their ``id``."""
    dirty = is_dirty(key)
    buffer = page.state.get(f"buffer.{name}")
    if not dirty or buffer is None or buffer["key"] != key:
        buffer = {"key": key, "rows": rows, "config": column_config}
        page.state.set(f"buffer.{name}", buffer)
    shown = editable_table(
        buffer["rows"],
        key=key,
        columns=[ID, *columns],
        column_order=list(columns),
        column_config=buffer["config"],
        disabled=disabled,
        allow_add_delete=True,
    )
    for row in shown:
        for column in dates:
            row[column] = _as_date(row.get(column))
    return EditTable(given=buffer["rows"], now=rows, shown=shown, dirty=dirty)


def _as_date(value: Any) -> dt.date | None:
    """A date typed in a column that was completely empty comes back as text."""
    if isinstance(value, str):
        return dt.date.fromisoformat(value[:10]) if value else None
    return value.date() if isinstance(value, dt.datetime) else value


def rows_to_save(table: EditTable, *, keep_removed: bool) -> list[Row]:
    """Stored rows in their order, then the new ones, so that "Dòng 2" of an error is the row the user sees.

    ``keep_removed``: a stored row taken off the table is sent unchanged (it cannot be deleted here); otherwise it is
    left out, and rows a colleague added meanwhile are kept. ``StaleDataError`` when a colleague changed the same cell.
    """
    now = {row[ID]: row for row in table.now}
    shown = {row[ID]: row for row in table.shown if row.get(ID)}
    result: list[Row] = []
    for given in table.given:
        typed, stored = shown.get(given[ID]), now.get(given[ID])
        if typed is None:
            if keep_removed:
                result.append(stored or {})
            continue
        if stored is not None and any(
            typed.get(column) not in (given[column], stored.get(column)) and stored.get(column) != given[column]
            for column in given
            if column != LINE
        ):
            raise StaleDataError()  # the same cell was changed by a colleague meanwhile, to something else
        changed = {column: typed.get(column) for column in given if typed.get(column) != given[column]}
        if stored is None and not changed:
            result.append({})  # gone meanwhile: an empty row is ignored and keeps the numbers right
        else:
            result.append({**(stored or given), **changed})
    result += [row for row in table.shown if not row.get(ID)]
    if not keep_removed:
        known = {row[ID] for row in table.given}
        result += [row for row in table.now if row[ID] not in known]
    return result
